"""The detail benchmark: what a LONG description builds, detail by detail.

    python tools/bench/detail_bench.py [--ids a,b] [--out DIR] [--shots DIR] [--reprobe] [--rescore]
                                                         (from backend/, the studio running on 8789)

bench.py measures one-line sentences. This one gives the studio a dozen descriptions of three to six lines
(a hero with stated looks, a place, a time of day or weather, four to eight named things, other characters
and what they do, a goal with a count), each with every checkable detail written beside it, builds the game
once, and counts how many of those details are in the built game.

Each detail is checked twice where it can be:
  spec   in the built game's spec (dist/spec.json): the hero, the cast, the placed things, the dressing,
         the level's points of interest, the objectives, the sky and the weather
  live   in the RUNNING game (tools/shotgate/_evalj.mjs): window.__game.facts(), window.__game.npcs(),
         the objects' userData.fsTag. Only what the running game names can be confirmed this way: the hero,
         the cast and what each does, how many there are, placed things, pickups, night.
A detail is KEPT when the spec carries it or the running game shows it. A cast detail the spec carries but
the running game contradicts (the body is not there, or does something else) is DROPPED. The report says
how many of the kept details were confirmed live and how many rest on the spec alone.
  --shots DIR   also save one frame per game there (a hero's stated looks can only be judged by eye)
  --reprobe     probe the games of an earlier run again without building;  --rescore: only score again
Results: detail.json (everything) and detail.md (the table) in --out.
"""
import argparse, hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402  the same build-and-wait as the sentence benchmark

SHOTGATE = os.path.join(HERE, "..", "shotgate")

# what the running game can say about itself, in one expression
PROBE_JS = r"""
(() => { const G = window.__game, tags = {}, names = {}; let n = 0;
  window.__scene.traverse(o => { n++; const t = o.userData && o.userData.fsTag;
    if (t) { const k = t.type + ':' + String(t.name).toLowerCase(); tags[k] = (tags[k] || 0) + 1; }
    if (o.name && !o.isBone) { const k = o.name.toLowerCase().slice(0, 40); if (Object.keys(names).length < 400 || names[k]) names[k] = (names[k] || 0) + 1; } });
  const f = G.facts(); let tintLeft = false; window.__scene.traverse(o => { if (o.userData && o.userData.fsTag && o.userData.fsTag.type === 'player' && o.userData.tintLeft) tintLeft = true; });
  return JSON.stringify({ objects: n, tags, names, tintLeft,
    npcs: G.npcs().map(x => ({ name: x.name, behavior: x.behavior, afraid: !!x.afraid, role: x.role, dead: x.dead, dormant: x.dormant, x: +x.pos[0].toFixed(1), z: +x.pos[2].toFixed(1) })),
    placed: G.placed(), quest: G.quest(), gear: window.__gear || [], pos: G.pos().map(v => +v.toFixed(1)),
    facts: { hero: f.hero, mode: f.mode, style: f.style, archetype: f.archetype, light: f.light, water_kind: f.water_kind,
             water_level: f.water_level, mist: f.mist, car: f.car, ground_tex: f.ground_tex, ground_color: f.ground_color,
             crowd: f.crowd, cave: !!f.cave, waterfall: !!f.waterfall } }); })()
"""


def probe(jid, js=PROBE_JS, shot=None, wait=None):
    """Run an expression in a built game; the expression returns a JSON string."""
    env = dict(os.environ, J=str(jid), JS=" ".join(js.split()))
    if shot:
        env["OUT"] = shot
    if wait:
        env["WAIT"] = str(wait)
    try:
        out = subprocess.run(["node", "_evalj.mjs"], env=env, capture_output=True, text=True, timeout=150, cwd=SHOTGATE,
                             encoding="utf-8", errors="replace")
        line = (out.stdout or "").splitlines()
        if not line:
            return {"error": (out.stderr or "no output")[-300:]}
        v = json.loads(line[0])
        if isinstance(v, str) and v.startswith("ERR"):
            return {"error": v[:300]}
        return json.loads(v) if isinstance(v, str) else (v or {"error": "empty"})
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:300]}


# ── the descriptions. t: hero | look | place | sky | weather | fog | thing | cast | cast_beh | cast_n | goal | goal_n
def H(re_, d): return {"t": "hero", "re": re_, "d": d}
def L(re_, d): return {"t": "look", "re": re_, "d": d}
def P(re_, d): return {"t": "place", "re": re_, "d": d}
def S(re_, d): return {"t": "sky", "re": re_, "d": d}
def W(re_, d): return {"t": "weather", "re": re_, "d": d}
def F(d): return {"t": "fog", "d": d}
def T(re_, d): return {"t": "thing", "re": re_, "d": d}
def C(re_, d): return {"t": "cast", "re": re_, "d": d}
def CB(re_, beh, d): return {"t": "cast_beh", "re": re_, "beh": beh, "d": d}
def CN(re_, n, d): return {"t": "cast_n", "re": re_, "n": n, "d": d}
def G(kind, d, label=None): return {"t": "goal", "kind": kind, "label": label, "d": d}
def GN(kind, n, d, label=None): return {"t": "goal_n", "kind": kind, "n": n, "label": label, "d": d}


FOE = "hostile|guard"
VILL = r"villager|peasant|townsfolk|\bman\b|\bmen\b|woman|person|people"      # a villager is played by a plain body
DESCRIPTIONS = [
    {"id": "graveyard_knight", "genre": "dark fantasy", "text":
        "Sir Aldric, a knight in a red cloak carrying a silver shield, walks through an old graveyard at night in thick fog.\n"
        "Among the graves there are crooked tombstones, an iron fence, a stone crypt, two lanterns and a dead oak tree.\n"
        "Four skeletons patrol between the graves and attack him on sight, and a black cat follows the knight wherever he goes.\n"
        "He must collect three silver keys and then reach the crypt.",
     "details": [H("knight", "the hero is a knight"), L(r"\bred\b|crimson", "the knight's cloak is red"), L("shield", "he carries a silver shield"),
                 P("grave|cemet", "the place is a graveyard"), S("night", "it is night"), F("the fog is thick"),
                 T("tomb|grave ?stone|headstone", "tombstones"), T("fence", "an iron fence"), T("crypt|mausoleum", "a stone crypt"),
                 T("lantern", "lanterns"), T(r"\boak|dead[_ ]?tree", "a dead oak tree"),
                 C("skeleton", "skeletons"), CB("skeleton", FOE, "the skeletons attack"), CN("skeleton", 4, "four skeletons"),
                 C(r"\bcat\b", "a cat"), CB(r"\bcat\b", "follow", "the cat follows him"),
                 G("collect", "a collect step for keys", "key"), GN("collect", 3, "three keys", "key"), G("reach", "then reach the crypt")]},
    {"id": "western_sheriff", "genre": "western", "text":
        "A sheriff in a white hat and a brown leather coat walks into a dusty desert town at high noon.\n"
        "On the main street there is a saloon, a water tower, a wooden wagon, three barrels, a tall cactus and a hitching post.\n"
        "Five bandits dressed in black guard the bank and shoot when they see him, two horses stand tied outside the saloon, and a deputy follows the sheriff.\n"
        "Defeat all five bandits to free the town.",
     "details": [H("sheriff", "the hero is a sheriff"), L("white", "his hat is white"), L("brown|leather", "his coat is brown leather"),
                 P("desert|western|town|frontier", "a desert town"), S("day", "it is noon"),
                 T("saloon", "a saloon"), T("water[_ ]?tower", "a water tower"), T("wagon|cart", "a wooden wagon"), T("barrel", "barrels"),
                 T("cact", "a cactus"), T("hitch", "a hitching post"), T("bank", "the bank"),
                 C("bandit|outlaw", "bandits"), CB("bandit|outlaw", FOE, "the bandits guard and shoot"), CN("bandit|outlaw", 5, "five bandits"),
                 C("horse", "horses"), CB("horse", "static", "the horses stand tied"), CN("horse", 2, "two horses"),
                 C("deputy", "a deputy"), CB("deputy", "follow", "the deputy follows him"),
                 G("defeat", "a defeat step"), GN("defeat", 5, "five to defeat")]},
    {"id": "mars_astronaut", "genre": "science fiction", "text":
        "An astronaut in an orange spacesuit explores the surface of Mars under a dusty red sky.\n"
        "Around the landing site there are a crashed rover, a satellite dish, a habitat dome, a row of solar panels, a flag and large red boulders.\n"
        "Two hostile alien drones hover near the dome and attack, while a small robot follows the astronaut.\n"
        "Repair four broken solar panels, then reach the habitat dome.",
     "details": [H("astronaut", "the hero is an astronaut"), L("orange", "the spacesuit is orange"),
                 P("mars|crater|canyon|dunes|desert", "the place is Mars"), S("mars", "a Mars sky"),
                 T("rover", "a crashed rover"), T("dish|antenna", "a satellite dish"), T("dome|habitat", "a habitat dome"),
                 T("solar|panel", "solar panels"), T("flag", "a flag"), T("boulder|rock", "boulders"),
                 C("drone|alien", "alien drones"), CB("drone|alien", FOE, "the drones attack"), CN("drone|alien", 2, "two drones"),
                 C("robot", "a robot"), CB("robot", "follow", "the robot follows"),
                 G("repair", "a repair step"), GN("repair", 4, "four panels to repair"), G("reach", "then reach the dome")]},
    {"id": "pirate_island", "genre": "pirate adventure", "text":
        "A pirate captain in a red coat and a black tricorn hat lands on a tropical island at sunset.\n"
        "On the beach there are palm trees, a wrecked rowboat, a treasure chest, a campfire, a cannon and a stack of wooden crates.\n"
        "Six crabs scuttle along the shore, three rival pirates guard the chest and fight, and a green parrot follows the captain.\n"
        "Collect eight gold coins, then defeat the three rival pirates.",
     "details": [H("pirate|captain", "the hero is a pirate captain"), L(r"\bred\b", "the coat is red"), L("tricorn|hat", "a black tricorn hat"),
                 P("island|beach|tropic|archipel", "a tropical island"), S("sunset", "it is sunset"),
                 T("palm", "palm trees"), T("rowboat|boat|wreck", "a wrecked rowboat"), T("chest", "a treasure chest"),
                 T("campfire|camp|fire", "a campfire"), T("cannon", "a cannon"), T("crate", "wooden crates"),
                 C("crab", "crabs"), CB("crab", "wander|flee", "the crabs scuttle about"), CN("crab", 6, "six crabs"),
                 C("pirate", "rival pirates"), CB("pirate", FOE, "the pirates guard and fight"), CN("pirate", 3, "three rival pirates"),
                 C("parrot", "a parrot"), CB("parrot", "follow", "the parrot follows"),
                 G("collect", "a collect step for coins", "coin"), GN("collect", 8, "eight coins", "coin"),
                 G("defeat", "then a defeat step"), GN("defeat", 3, "three to defeat")]},
    {"id": "rainy_farm", "genre": "cozy farm", "text":
        "A farmer girl in blue overalls and a straw hat tends a small farm on a rainy morning.\n"
        "The farm has a red barn, a windmill, a scarecrow, a stone well, hay bales and a wooden fence around the pumpkin patch.\n"
        "Four chickens wander the yard, two cows stand by the barn, and a sheepdog follows her everywhere.\n"
        "Collect six pumpkins before the storm arrives.",
     "details": [H("farmer|girl", "the hero is a farmer"), L("blue|overall", "blue overalls"), L("straw|hat", "a straw hat"),
                 P("farm", "a farm"), S("day|overcast", "it is morning"), W("rain", "it is raining"),
                 T("barn", "a red barn"), T("windmill|mill", "a windmill"), T("scarecrow", "a scarecrow"), T(r"\bwell\b", "a stone well"),
                 T("hay|bale", "hay bales"), T("fence", "a wooden fence"),
                 C("chicken|hen", "chickens"), CB("chicken|hen", "wander|flee|herd", "the chickens wander"), CN("chicken|hen", 4, "four chickens"),
                 C("cow|cattle", "cows"), CB("cow|cattle", "static|wander", "the cows stand by the barn"), CN("cow|cattle", 2, "two cows"),
                 C("dog", "a sheepdog"), CB("dog", "follow", "the dog follows her"),
                 G("collect", "a collect step for pumpkins", "pumpkin"), GN("collect", 6, "six pumpkins", "pumpkin")]},
    {"id": "snow_samurai", "genre": "samurai", "text":
        "A samurai in black armour with a red sash walks through a bamboo forest at dusk while snow falls.\n"
        "Along the path stand a red torii gate, stone lanterns, a wooden bridge, a small shrine, a cherry tree and a bronze bell.\n"
        "Five ninjas drop from the bamboo and attack, an old monk stands at the shrine, and two deer wander between the trees.\n"
        "Defeat the five ninjas and then reach the bell.",
     "details": [H("samurai", "the hero is a samurai"), L("black", "black armour"), L(r"\bred\b|sash", "a red sash"),
                 P("bamboo|forest", "a bamboo forest"), S("dusk|sunset", "it is dusk"), W("snow", "snow is falling"),
                 T("torii|gate", "a torii gate"), T("lantern", "stone lanterns"), T("bridge", "a wooden bridge"), T("shrine|temple", "a shrine"),
                 T("cherry|sakura|blossom", "a cherry tree"), T(r"\bbell\b", "a bronze bell"),
                 C("ninja", "ninjas"), CB("ninja", FOE, "the ninjas attack"), CN("ninja", 5, "five ninjas"),
                 C("monk", "a monk"), CB("monk", "static|guide", "the monk stands at the shrine"),
                 C("deer", "deer"), CB("deer", "wander|flee", "the deer wander"), CN("deer", 2, "two deer"),
                 G("defeat", "a defeat step"), GN("defeat", 5, "five to defeat"), G("reach", "then reach the bell")]},
    {"id": "night_taxi", "genre": "driving", "text":
        "A yellow taxi drives through a rainy downtown at night.\n"
        "The streets are lined with skyscrapers, traffic lights, a bus stop, parked cars, a fountain in the square and neon signs.\n"
        "Pedestrians walk the pavements and two police cars chase the taxi through the traffic.\n"
        "Pick up five passengers before the shift ends.",
     "details": [H("taxi|cab", "the hero is a taxi"), L("yellow", "the taxi is yellow"), {"t": "mode", "re": "drive", "d": "it is driven"},
                 P("city|downtown|street|urban|town", "a downtown"), S("night", "it is night"), W("rain", "it is raining"),
                 T("skyscraper|tower|building|highrise|high-rise|block", "skyscrapers"), T("traffic[_ ]?light|signal", "traffic lights"),
                 T("bus[_ ]?stop|shelter", "a bus stop"), T(r"parked|\bcars?\b|sedan", "parked cars"), T("fountain", "a fountain"), T("neon|sign", "neon signs"),
                 C("pedestrian|crowd|citizen|people|person|passenger", "pedestrians"),
                 C("police|cop", "police cars"), CB("police|cop", FOE + "|vehicle|follow", "the police chase"), CN("police|cop", 2, "two police cars"),
                 G(".*", "a step about passengers", "passenger|fare"), GN(".*", 5, "five passengers", "passenger|fare")]},
    {"id": "reef_diver", "genre": "underwater", "text":
        "A diver in a yellow wetsuit swims through a coral reef in clear daylight.\n"
        "On the seabed lie a sunken ship, a rusty anchor, a treasure chest, giant clams, tall kelp and bright coral.\n"
        "Three sharks circle and attack, a sea turtle follows the diver, and ten small fish drift in a school.\n"
        "Collect seven pearls from the reef.",
     "details": [H("diver", "the hero is a diver"), L("yellow", "the wetsuit is yellow"), {"t": "mode", "re": "swim", "d": "the hero swims"},
                 P("reef|ocean|sea|underwater|coral", "a coral reef"), S("day", "it is daylight"),
                 T("ship|wreck|galleon", "a sunken ship"), T("anchor", "an anchor"), T("chest", "a treasure chest"), T("clam|shell", "giant clams"),
                 T("kelp|seaweed", "kelp"), T("coral", "coral"),
                 C("shark", "sharks"), CB("shark", FOE, "the sharks attack"), CN("shark", 3, "three sharks"),
                 C("turtle", "a sea turtle"), CB("turtle", "follow", "the turtle follows"),
                 C("fish", "fish"), CN(r"\bfish", 10, "ten fish"),
                 G("collect", "a collect step for pearls", "pearl"), GN("collect", 7, "seven pearls", "pearl")]},
    {"id": "manor_detective", "genre": "mystery", "text":
        "A detective in a grey trench coat and a fedora investigates a Victorian manor on a foggy, overcast evening.\n"
        "Inside there is a grandfather clock, a fireplace, a grand piano, a tall bookshelf, a candle and a portrait on the wall.\n"
        "Three suspects wait to be questioned: the butler, the maid and the gardener. A black dog wanders the hall.\n"
        "Find four clues and then name the killer.",
     "details": [H("detective", "the hero is a detective"), L("grey|gray|trench", "a grey trench coat"), L("fedora|hat", "a fedora"),
                 P("manor|mansion|house|estate", "a manor"), S("overcast|dusk|night", "an overcast evening"), F("it is foggy"),
                 T("clock", "a grandfather clock"), T("fireplace|hearth", "a fireplace"), T("piano", "a piano"), T("bookshel|bookcase", "a bookshelf"),
                 T("candle", "a candle"), T("portrait|painting", "a portrait"),
                 C("butler", "the butler"), C("maid", "the maid"), C("gardener", "the gardener"),
                 CB("butler|maid|gardener", "suspect", "they are suspects to question"), CN("butler|maid|gardener", 3, "three suspects"),
                 C("dog", "a dog"), CB("dog", "wander", "the dog wanders"),
                 G("collect", "a step to find clues", "clue|evidence"), GN("collect", 4, "four clues", "clue|evidence"), G("accuse", "then name the killer")]},
    {"id": "arctic_explorer", "genre": "arctic survival", "text":
        "A polar explorer in a blue parka crosses a frozen tundra in a blizzard.\n"
        "On the ice there are an igloo, a research tent, a snowmobile, a radio tower, a frozen lake and blocks of ice.\n"
        "Two polar bears hunt the explorer, four penguins wander near the igloo, and a husky follows close behind.\n"
        "Collect five supply crates and then reach the radio tower.",
     "details": [H("explorer", "the hero is an explorer"), L("blue|parka", "a blue parka"),
                 P("tundra|arctic|snow|ice|frozen|polar", "a frozen tundra"), W("snow", "a blizzard"),
                 T("igloo", "an igloo"), T("tent", "a research tent"), T("snowmobile|sled", "a snowmobile"), T("tower|antenna|mast", "a radio tower"),
                 T("lake|pond|water", "a frozen lake"), T(r"\bice|iceberg|glacier", "blocks of ice"),
                 C("bear", "polar bears"), CB("bear", FOE, "the bears hunt him"), CN("bear", 2, "two polar bears"),
                 C("penguin", "penguins"), CB("penguin", "wander|flee", "the penguins wander"), CN("penguin", 4, "four penguins"),
                 C("husky|dog", "a husky"), CB("husky|dog", "follow", "the husky follows"),
                 G("collect", "a collect step for crates", "crate|suppl"), GN("collect", 5, "five crates", "crate|suppl"), G("reach", "then reach the tower")]},
    {"id": "village_wizard", "genre": "medieval fantasy", "text":
        "A young wizard in a purple robe holding a wooden staff stands in a village market on a sunny day.\n"
        "The square has market stalls, a stone fountain, a blacksmith's anvil, a well, a hay cart and a tavern with a hanging sign.\n"
        "Six goblins raid the market and attack, three villagers run away from them, a merchant stands at his stall, and an owl follows the wizard.\n"
        "Defeat all six goblins.",
     "details": [H("wizard|mage", "the hero is a wizard"), L("purple|violet", "a purple robe"), L("staff", "a wooden staff"),
                 P("village|market|town|medieval", "a village market"), S("day", "a sunny day"),
                 T("stall", "market stalls"), T("fountain", "a stone fountain"), T("anvil|forge|smith", "an anvil"), T(r"\bwell\b", "a well"),
                 T("cart|wagon", "a hay cart"), T("tavern|inn", "a tavern"),
                 C("goblin", "goblins"), CB("goblin", FOE, "the goblins attack"), CN("goblin", 6, "six goblins"),
                 C(VILL, "villagers"), CB(VILL, "flee", "the villagers run away"), CN(VILL, 3, "three villagers"),
                 C("merchant|vendor|trader", "a merchant"), CB("merchant|vendor|trader", "static|guide", "the merchant stands at his stall"),
                 C("owl", "an owl"), CB("owl", "follow", "the owl follows"),
                 G("defeat", "a defeat step"), GN("defeat", 6, "six to defeat")]},
    {"id": "jungle_temple", "genre": "jungle adventure", "text":
        "An archaeologist in a brown hat and a green jacket explores the ruins of a jungle temple at dawn in light rain.\n"
        "Around the ruins there are stone statues, a rope bridge, a waterfall, burning torches, hanging vines and a stone altar.\n"
        "Four snakes strike at anyone who comes near, two monkeys wander the ruins, and a local guide stands at the entrance.\n"
        "Collect three golden idols and then reach the altar.",
     "details": [H("archaeolog|archeolog|explorer|adventurer", "the hero is an archaeologist"), L("brown|hat", "a brown hat"), L("green|jacket", "a green jacket"),
                 P("jungle|temple|ruin|rainforest", "a jungle temple"), S("sunset|dusk", "it is dawn"), W("rain", "light rain"),
                 T("statue", "stone statues"), T("bridge", "a rope bridge"), T("waterfall|falls", "a waterfall"), T("torch|brazier", "torches"),
                 T("vine|liana", "vines"), T("altar", "an altar"),
                 C("snake|serpent|cobra", "snakes"), CB("snake|serpent|cobra", FOE, "the snakes strike"), CN("snake|serpent|cobra", 4, "four snakes"),
                 C("monkey|ape", "monkeys"), CB("monkey|ape", "wander|flee", "the monkeys wander"), CN("monkey|ape", 2, "two monkeys"),
                 C(r"guide|\bman\b", "a guide"), CB(r"guide|\bman\b", "static|guide", "the guide stands at the entrance"),
                 G("collect", "a collect step for idols", "idol"), GN("collect", 3, "three idols", "idol"), G("reach", "then reach the altar")]},
]


def _base(p):
    return os.path.basename(str(p or "").replace("\\", "/")).lower()


_PAINTS = (("red", 0, 16), ("orange", 16, 40), ("yellow", 40, 70), ("green", 70, 165), ("blue", 165, 260), ("purple", 260, 320), ("red", 320, 361))


def _paint_name(v):
    try:
        v = int(v)
    except Exception:  # noqa: BLE001
        return ""
    r, g, b = (v >> 16) & 255, (v >> 8) & 255, v & 255
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 30:
        return "white" if mx > 190 else ("black" if mx < 60 else "grey")
    h = (60 * ((g - b) / (mx - mn)) % 360) if mx == r else (60 * ((b - r) / (mx - mn)) + 120) if mx == g else (60 * ((r - g) / (mx - mn)) + 240)
    return next((n for n, a, z in _PAINTS if a <= h < z), "")


def _level_words(v, out, key=""):
    if len(out) > 4000:
        return
    if isinstance(v, dict):
        for k, x in v.items():
            _level_words(x, out, k)
    elif isinstance(v, list):
        for x in v:
            _level_words(x, out, key)
    elif isinstance(v, str) and key in ("kind", "type", "name", "label", "theme", "layout", "biome", "set", "structure", "landmark", "style"):
        out.append(v.lower())


def spec_texts(spec):
    p, w = spec.get("player") or {}, spec.get("world") or {}
    cp = p.get("car_params") if isinstance(p.get("car_params"), dict) else {}
    hero = " ".join(str(x or "") for x in (p.get("name"), p.get("called"), _base(p.get("asset")), cp.get("kind"), cp.get("type"), cp.get("cls"), p.get("ride"), p.get("rider"))).lower()
    look = hero + " " + _paint_name(cp.get("paint")) + " " + str(p.get("vfx") or "") + " " + str(p.get("tint_name") or "").lower()
    lv = []
    _level_words(w.get("level") or {}, lv)
    place = " ".join([str(w.get("name") or ""), str(w.get("archetype") or ""), str(w.get("flora") or ""),
                      "water ocean sea" if w.get("water_level") is not None else ""] + sorted(set(lv))).lower()
    ents = spec.get("entities") or []
    objs = spec.get("objectives") or []
    things = [f"{i.get('kind')} {i.get('name')} {_base(i.get('asset'))}".lower() for i in (w.get("placed_items") or [])]
    things += [_base(s.get("asset")) for s in (w.get("scatter") or [])]
    things += sorted(set(lv))
    things += [f"{e.get('name')} {_base(e.get('asset'))}".lower() for e in ents]
    things += [f"{o.get('label')} {_base(o.get('asset'))}".lower() for o in objs]
    things += [str(w.get("flora") or "").lower()]
    if w.get("water_level") is not None:
        things.append("water")
    # the build's own account of what it raised ("the saloon stands at its door", "103 buildings"), failures left out
    things += [n.lower() for n in (spec.get("_notes") or []) if not re.search(r"fail|skipped|isn't in|not in |left out|->", n.lower())]
    return {"hero": hero, "look": look, "place": place, "things": things}


def _ent_text(e):
    return " ".join(str(e.get(k) or "").lower() for k in ("name", "role")) + " " + _base(e.get("asset"))


def check(d, spec, live):
    """One detail -> (in the spec, in the running game or None when the running game cannot say)."""
    tx = spec_texts(spec)
    p, w = spec.get("player") or {}, spec.get("world") or {}
    ents, objs = spec.get("entities") or [], spec.get("objectives") or []
    ok_live = bool(live) and not live.get("error")
    npcs = (live or {}).get("npcs") or []
    facts = (live or {}).get("facts") or {}
    t = d["t"]
    rx = re.compile(d["re"]) if d.get("re") else None

    def ln(n):
        return f"{n.get('name') or ''} {n.get('role') or ''}".lower()
    notes = [str(n).lower() for n in (spec.get("_notes") or [])]
    alias = None                     # "'deputy' isn't in your library: played by its 'sheriff'": the stand-in is the character
    if t.startswith("cast"):
        for n in notes:
            m = re.search(r"played by (?:its |the )?'?([a-z ]+?)'?(?:\s+in this build|,|:|\.|$)", n)
            if m and rx.search(n[:m.start()]):
                alias = re.compile(r"\b" + re.escape(m.group(1).strip()) + r"\b"); d["_stand_in"] = m.group(1).strip()
    want_guide = "guide" in str(d.get("beh") or "") or "guide" in str(d.get("re") or "")

    def em(e):
        if e.get("behavior") == "guide" and not want_guide and t != "cast":
            return False             # the guide the build adds on its own is not one of the description's cast
        return bool(rx.search(_ent_text(e)) or (alias and alias.search(str(e.get("name") or "").lower())))

    def nm(n):
        if n.get("behavior") == "guide" and not want_guide and t != "cast":
            return False
        return bool(rx.search(ln(n)) or (alias and alias.search(str(n.get("name") or "").lower())))
    if t == "hero":
        return bool(rx.search(tx["hero"])), (bool(rx.search(str(facts.get("hero") or "").lower())) if ok_live else None)
    if t == "look":
        if rx.search(tx["look"]):
            # (2027-01-01) a colour the spec asked for and the running game did not put on (the garment could not be
            # recoloured cleanly, so the figure kept its own clothes) is not kept
            if ok_live and live.get("tintLeft") and (spec.get("player") or {}).get("tint"):
                d["_got"] = "the hero kept their own clothes: no clean recolour"
                return False, False
            return True, None
        # (2027-01-01) what the hero wears or carries: the model's own (the spec says so) or built on the hero's
        # bones, which only the running game can confirm
        for g in (spec.get("player") or {}).get("gear") or []:
            nm = str(g.get("name") or "").lower()
            if rx.search(nm):
                if g.get("worn"):
                    return True, None
                if ok_live:
                    got = nm in [str(x).lower() for x in (live.get("gear") or [])]
                    return got, got
        return False, None
    if t == "mode":
        return bool(rx.fullmatch(str(p.get("mode") or ""))), (bool(rx.fullmatch(str(facts.get("mode") or ""))) if ok_live else None)
    if t == "place":
        s = bool(rx.search(tx["place"]))
        for n in notes:                # what was really raised, in the build's own words
            m = re.search(r"interior level: (\w+)", n)
            if m and not rx.search(m.group(1)):
                s = False; d["_got"] = f"an interior was built instead: {m.group(1)}"
            if re.search(r"procedural district|real-city map", n) and not rx.search("city town street downtown urban"):
                s = False; d["_got"] = "a city district was built on it"
        return s, None
    if t == "sky":
        s = bool(rx.fullmatch(str(w.get("sky") or "")))
        lv = None
        if ok_live and facts.get("light") and d["re"] == "night":
            lv = bool(facts["light"].get("night"))
        return s, lv
    if t == "weather":
        return bool(rx.fullmatch(str(w.get("weather") or ""))), None
    if t == "fog":
        return (w.get("fog_density") or 0) >= 0.6, None
    if t == "thing":
        s = any(rx.search(x) for x in tx["things"])
        lv = None
        if ok_live:
            seen = [k.split(":", 1)[1] for k in (live.get("tags") or {})] + [str(i.get("kind") or "").lower() for i in (live.get("placed") or [])] \
                + [ln(n) for n in npcs] + list((live.get("names") or {}).keys())
            lv = True if any(rx.search(x) for x in seen) else None      # an untagged thing cannot be told absent
        return s, lv
    if t == "cast":
        s = any(em(e) for e in ents) or any(o.get("asset") and rx.search(str(o.get("label") or "").lower()) for o in objs) \
            or bool(rx.search(tx["hero"]))
        lv = None
        if ok_live:
            lv = any(nm(n) for n in npcs) or any(rx.search(k.split(":", 1)[1]) for k in (live.get("tags") or {}) if not k.startswith("player:")) \
                or (True if (facts.get("crowd") or {}).get("total") and rx.search("pedestrian crowd") else False)
            if not lv and s and not any(em(e) for e in ents):
                lv = None
        return s, lv
    if t == "cast_beh":
        b = re.compile(d["beh"])
        m = [e for e in ents if em(e)]
        # one who is afraid runs from a foe that comes near: that is running away, though nobody hunts them
        bh = lambda x: "flee" if (x.get("afraid") and x.get("behavior") == "wander") else str(x.get("behavior") or "")
        s = bool(m) and all(b.fullmatch(bh(e)) for e in m)
        d["_got"] = sorted({str(e.get("behavior")) for e in m}) or None
        lm = [n for n in npcs if nm(n)]
        lv = (bool(lm) and all(b.fullmatch(bh(n)) for n in lm)) if ok_live and (lm or m) else None
        return s, lv
    if t == "cast_n":
        m = [e for e in ents if em(e)]
        got = sum(int(e.get("count") or 1) for e in m)
        d["_got"] = got
        lm = [n for n in npcs if nm(n)]
        lv = (len(lm) == d["n"]) if ok_live and (lm or m) else None
        if ok_live:
            d["_got_live"] = len(lm)
        return got == d["n"], lv
    if t in ("goal", "goal_n"):
        k = re.compile(d["kind"])
        lab = re.compile(d["label"]) if d.get("label") else None
        m = [o for o in objs if k.fullmatch(str(o.get("kind") or "")) and (lab is None or lab.search(str(o.get("label") or "").lower()))]
        d["_got"] = [(o.get("kind"), o.get("label"), o.get("count")) for o in objs]
        if t == "goal":
            return bool(m), None
        s = any(int(o.get("count") or 0) == d["n"] for o in m)
        lv = None
        q = ((live or {}).get("quest") or {}).get("active") if ok_live else None
        if q and m and objs and objs[0] is m[0]:
            lv = bool(re.search(rf"\b{d['n']}\b", q))
        return s, lv
    raise ValueError(t)


def score(row, spec, eye=None):
    live = row.get("live") or {}
    spec = dict(spec, _notes=row.get("notes") or [])
    factory = spec.get("genre") == "factory"      # the builder's game: no hero, no cast, no quest, whatever the spec lists
    row["built_as"] = spec.get("genre")
    eye = (eye or {}).get(row["id"]) or {}
    out = []
    for d in row["details"]:
        d = dict(d)
        s, lv = check(d, spec, live)
        cast = d["t"] in ("hero", "mode", "cast", "cast_beh", "cast_n")
        kept = (s or lv is True) and not (cast and s and lv is False)
        if factory:
            kept = lv is True; d["_got"] = "built as a factory game"
        ev = eye.get(d["d"])                      # what a person saw in the game's first frame, where it was looked at
        if ev is not None and not factory:
            kept = bool(ev)
        out.append({"d": d["d"], "t": d["t"], "spec": s, "live": lv, "eye": ev, "kept": bool(kept),
                    "got": d.get("_got"), "got_live": d.get("_got_live"), "stand_in": d.get("_stand_in")})
    row["checks"] = out
    row["asked"] = len(out)
    row["kept"] = sum(1 for c in out if c["kept"])
    row["confirmed_live"] = sum(1 for c in out if c["kept"] and c["live"] is True)
    row["confirmed_eye"] = sum(1 for c in out if c["kept"] and c["live"] is not True and c.get("eye") is True)
    row["spec_only"] = sum(1 for c in out if c["kept"] and c["live"] is not True and c.get("eye") is not True)


def _why(c):
    bits = []
    if c.get("got") is not None and c["t"] not in ("goal",):
        bits.append(f"spec has {c['got']}" if not isinstance(c["got"], str) else c["got"])
    if c.get("got_live") is not None:
        bits.append(f"running game has {c['got_live']}")
    if c["spec"] and c["live"] is False:
        bits.append("in the spec, not in the running game")
    if c.get("eye") is False:
        bits.append("looked at: not so")
    return f" ({'; '.join(bits)})" if bits else ""


def write_md(rows, out):
    built = [r for r in rows if r.get("built")]
    asked = sum(r["asked"] for r in built); kept = sum(r["kept"] for r in built)
    conf = sum(r["confirmed_live"] for r in built); eyed = sum(r.get("confirmed_eye", 0) for r in built)
    lost_builds = sum(len(r["details"]) for r in rows if not r.get("built"))
    L = ["# The detail benchmark", "",
         f"{len(rows)} descriptions of three to six lines, each built once. Built: {len(built)} of {len(rows)}. "
         f"**Details kept: {kept} of {asked}** ({100 * kept / max(asked, 1):.0f}%). "
         f"Of the kept, {conf} were confirmed by the running game itself, {eyed} by looking at the game's first frame, and {kept - conf - eyed} rest on the spec alone "
         f"(the running game does not name them: the place, weather, dressing out of the first frame, later goals). "
         f"A hero's looks and unnamed dressing can only be judged by eye; where the first frame was looked at, what was seen overrides the spec, both ways."
         + (f" {lost_builds} details belong to descriptions that did not build and are not counted above." if lost_builds else ""), ""]
    kinds = {}
    for r in built:
        for c in r["checks"]:
            k = kinds.setdefault(c["t"], [0, 0, 0, 0]); k[1] += 1; k[0] += c["kept"]; k[2] += bool(c["kept"] and c["live"] is True)
            k[3] += bool(c["kept"] and c["live"] is not True and c.get("eye") is True)
    names = {"hero": "who the hero is", "look": "the hero's stated looks", "mode": "how the hero moves", "place": "the place", "sky": "time of day",
             "weather": "weather", "fog": "fog", "thing": "named things in the world", "cast": "other characters present",
             "cast_beh": "what a character does", "cast_n": "how many of a character", "goal": "the goal", "goal_n": "the goal's count"}
    L += ["| kind of detail | kept | asked | confirmed live | confirmed by eye |", "|---|---|---|---|---|"]
    for k, (a, b, c, e) in sorted(kinds.items(), key=lambda kv: kv[1][0] / max(kv[1][1], 1)):
        L.append(f"| {names.get(k, k)} | {a} | {b} | {c} | {e} |")
    L += ["", "| description | job | s | kept / asked | confirmed live | dropped |", "|---|---|---|---|---|---|"]
    for r in rows:
        if not r.get("built"):
            L.append(f"| {r['id']} ({r['genre']}) | {r.get('job')} | {r.get('seconds', 0):.0f} | did not build: {str(r.get('error') or r.get('status'))[:120]} | | |")
            continue
        drop = "; ".join(c["d"] + _why(c) for c in r["checks"] if not c["kept"])
        if r.get("built_as") == "factory":
            drop = "everything: it was built as a factory game (a builder's world of machines and belts), with none of the description's hero, cast, things or goal in it"
        pe = (r.get("live") or {}).get("error")
        L.append(f"| {r['id']} ({r['genre']}) | {r['job']} | {r['seconds']:.0f} | {r['kept']} / {r['asked']} | {r['confirmed_live']} | {drop}"
                 + (f" [live probe failed: {str(pe)[:80]}]" if pe else "") + " |")
    L += ["", "## The descriptions", ""]
    for r in rows:
        L += [f"**{r['id']}** (job {r.get('job')}, built as \"{r.get('title')}\")", "", "> " + r["text"].replace("\n", "\n> "), ""]
    open(os.path.join(out, "detail.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids"); ap.add_argument("--out", default=os.path.join(HERE, "results")); ap.add_argument("--shots")
    ap.add_argument("--reprobe", action="store_true"); ap.add_argument("--rescore", action="store_true")
    ap.add_argument("--eye", help="a JSON file {description id: {detail text: true|false}}: what a person saw in each game's first frame")
    a = ap.parse_args()
    eye = json.load(open(a.eye, encoding="utf-8")) if a.eye else None
    os.makedirs(a.out, exist_ok=True)
    jpath = os.path.join(a.out, "detail.json")
    descs = [d for d in DESCRIPTIONS if not a.ids or d["id"] in a.ids.split(",")]
    by_id = {d["id"]: d for d in DESCRIPTIONS}
    if a.reprobe or a.rescore:
        rows = json.load(open(jpath, encoding="utf-8"))
        for r in rows:
            r["details"] = by_id[r["id"]]["details"]
            if not r.get("built"):
                continue
            spec = bench.get(f"/games/job_{r['job']}/dist/spec.json")
            if a.reprobe:
                r["live"] = probe(r["job"], shot=os.path.join(a.shots, r["id"] + ".jpg") if a.shots else None)
            score(r, spec, eye)
            print(r["id"], r["kept"], "/", r["asked"], flush=True)
        json.dump(rows, open(jpath, "w", encoding="utf-8"), indent=1)
        return write_md(rows, a.out)
    rows = []
    if a.ids and os.path.exists(jpath):          # a partial run keeps the other rows, scored again with today's rules
        rows = [r for r in json.load(open(jpath, encoding="utf-8")) if r["id"] not in a.ids.split(",")]
        for r in rows:
            if r.get("built"):
                r["details"] = by_id[r["id"]]["details"]; score(r, bench.get(f"/games/job_{r['job']}/dist/spec.json"), eye)
    for D in descs:
        seed = int(hashlib.sha1(D["id"].encode()).hexdigest()[:6], 16) % 900000 + 1000
        jid, job, spec, secs = bench.build(D["text"], seed)
        row = {"id": D["id"], "genre": D["genre"], "text": D["text"], "details": D["details"], "job": jid, "seed": seed,
               "built": bool(spec), "seconds": secs, "status": job.get("status"), "error": job.get("error"), "notes": job.get("notes")}
        if spec:
            row["title"] = spec.get("title")
            row["spec_summary"] = {
                "hero": (spec.get("player") or {}).get("name"), "hero_asset": _base((spec.get("player") or {}).get("asset")),
                "mode": (spec.get("player") or {}).get("mode"),
                "world": {k: (spec.get("world") or {}).get(k) for k in ("name", "sky", "weather", "fog_density", "archetype", "flora", "water_level")},
                "entities": [{k: e.get(k) for k in ("name", "behavior", "role", "count")} | {"asset": _base(e.get("asset"))} for e in spec.get("entities") or []],
                "objectives": [{k: o.get(k) for k in ("kind", "label", "count")} for o in spec.get("objectives") or []],
                "placed_items": [{k: i.get(k) for k in ("kind", "name", "x", "z")} for i in (spec.get("world") or {}).get("placed_items") or []],
                "scatter": sorted({_base(s.get("asset")) for s in (spec.get("world") or {}).get("scatter") or []}),
                "level_words": sorted(set(spec_texts(spec)["place"].split()))[:80]}
            row["live"] = probe(jid, shot=os.path.join(a.shots, D["id"] + ".jpg") if a.shots else None)
            score(row, spec, eye)
            print(f"{D['id']:18} job {jid} {secs:5.0f}s kept {row['kept']}/{row['asked']} live {row['confirmed_live']} "
                  f"dropped: {[c['d'] for c in row['checks'] if not c['kept']]}", flush=True)
        else:
            print(f"{D['id']:18} job {jid} DID NOT BUILD {job.get('status')} {str(job.get('error'))[:200]}", flush=True)
        rows.append(row)
        json.dump(rows, open(jpath, "w", encoding="utf-8"), indent=1)
    order = {d["id"]: i for i, d in enumerate(DESCRIPTIONS)}
    rows.sort(key=lambda r: order.get(r["id"], 99))
    json.dump(rows, open(jpath, "w", encoding="utf-8"), indent=1)
    write_md(rows, a.out)


if __name__ == "__main__":
    main()
