"""Asset library resolver: entity/prop NAME → best .glb on this machine.

assets/library.json maps kinds to backend-relative GLB paths (a manifest, not
binaries — generated assets stay out of git). Until Phase 27 generates assets
on demand, this is how "a dog in the park" finds a dog. Synonyms fold common
phrasings onto library kinds.
"""
from __future__ import annotations

import json
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
LIBRARY_JSON = BACKEND_ROOT / "assets" / "library.json"

_SYNONYMS = {
    "puppy": "dog", "hound": "dog", "doggo": "dog",
    "kitten": "cat", "kitty": "cat",
    "pony": "horse",
    "automobile": "car", "sportscar": "car", "sports car": "car",
}


def _load() -> dict:
    try:
        return json.loads(LIBRARY_JSON.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _save(lib: dict) -> None:
    import json as _json
    LIBRARY_JSON.write_text(_json.dumps(lib, indent=2) + "\n", encoding="utf-8")


def register(kind: str, glb_path: str | Path, ready: bool = False) -> None:
    """Record a GENERATED asset in the library — the user's own creations ARE
    the marketplace; curated packs demote to fallback. `ready=False` stores it
    as a raw entry that gets decimated to game budget lazily on first use."""
    k = (kind or "").strip().lower()
    if not k:
        return
    p = Path(glb_path)
    try:
        rel = str(p.relative_to(BACKEND_ROOT)).replace("\\", "/")
    except ValueError:
        rel = str(p).replace("\\", "/")
    lib = _load()
    cur = lib.get(k)
    if ready:
        lib[k] = rel
    elif isinstance(cur, str) and (BACKEND_ROOT / cur).exists():
        return                      # a ready optimized asset already wins
    # ...but an entry whose file is gone (retired as a bust, a car under a
    # person's name, or undressed) wins nothing: it silently blocked the
    # regenerated ranger from ever registering (2026-10-02)
    else:
        lib[k] = {"raw": rel}
    _save(lib)


# PROC MODULES (2026-08-30): sculpted code-only assets from the img2threejs
# lane. A proc: URI is not a file — the runtime imports runtime/proc/<n>.js
# and gets articulated pivots (steering, spinning wheels) no GLB carries.
_PROC_MODULES = {
    "roadster": "proc:roadster",
    "classic roadster": "proc:roadster",
    "classic car": "proc:roadster",
    "vintage car": "proc:roadster",
    "white roadster": "proc:roadster",
    # (2026-10-22) a train is built in code by the runtime (buildLoco), never generated
    "locomotive": "proc:locomotive",
    "steam locomotive": "proc:locomotive",
    "steam train": "proc:locomotive",
    "train": "proc:locomotive",
    "steam engine": "proc:locomotive",
    "express train": "proc:locomotive",
}


# VEHICLES BUILT IN CODE (2026-12-15): runtime/proc/vehicles.js builds these in metres, nose first, with the
# parts that turn on their own pivots. A name that means one resolves to proc:<kind>, never to a file and
# never to the image-to-3D engine. (The same words are read in the runtime by vehicleKind().)
PROC_VEHICLE_SIZE = {   # kind: (height, length, pattern, cruise, boost)
    "bicycle": (1.84, 1.77, "vehicle", 6.5, 11.0),
    "bus": (3.38, 10.84, "vehicle", 9.0, 15.0),
    "tank": (3.0, 9.4, "vehicle", 7.0, 12.0),
    "helicopter": (4.03, 13.06, "flying", 14.0, 26.0),
    "rocket": (13.2, 13.2, "flying", 18.0, 34.0),
    "ufo": (2.6, 7.2, "flying", 14.0, 28.0),
    "submarine": (5.04, 8.46, "aquatic", 6.0, 11.0),
    "tractor": (2.8, 4.2, "vehicle", 5.5, 9.0),
}
_PROC_VEHICLE_RX = (
    ("helicopter", r"\b(helicopters?|gunships?|air ambulances?)$"),
    ("bicycle", r"\b(bicycles?|bikes?|bmx|pushbikes?)$"),
    ("bus", r"\b(bus|buses|minibus|minibuses|double[- ]deckers?)$"),
    ("tank", r"\b(tanks?|panzers?)$"),
    ("rocket", r"\b(rockets?|rocket ?ships?)$"),
    ("ufo", r"\b(ufos?|flying saucers?)$"),
    ("submarine", r"\b(submarines?|submersibles?|u-?boats?|bathyscaphes?|mini-?subs?)$"),
    ("tractor", r"\btractors?$"),
)
_PROC_VEHICLE_NOT = (r"\b(motor ?bikes?|motor ?cycles?|dirt ?bikes?|sports? ?bikes?|exercise bikes?|quad bikes?"
                     r"|(?:fish|water|fuel|gas|oil|propane|oxygen|air|septic|storage|think|scuba|diving|shark|turtle) tanks?"
                     r"|(?:bottle|toy|model|firework|pocket|water) rockets?)$")


def proc_vehicle(kind: str) -> str | None:
    """'helicopter', 'bus', ... when the name means a vehicle the runtime builds in code, else None."""
    import re
    k = (kind or "").strip().lower().replace("_", " ")
    if not k or re.search(_PROC_VEHICLE_NOT, k):
        return None
    for name, rx in _PROC_VEHICLE_RX:
        if re.search(rx, k):
            return name
    return None


_MANIFEST: dict | None = None


def _manifest() -> dict:
    """assetmeta.py's measurements, by file name; empty when it has not run."""
    global _MANIFEST
    if _MANIFEST is None:
        _MANIFEST = {}
        try:
            import json as _json
            d = _json.loads((BACKEND_ROOT / "assets" / "library_manifest.json").read_text(encoding="utf-8"))
            for r in d.get("assets", []):
                if r.get("file"):
                    _MANIFEST[r["file"].lower()] = r
        except Exception:
            _MANIFEST = {}
    return _MANIFEST


def verdict(kind_or_path) -> str:
    """good, fair, poor, or unknown: what assetmeta.py made of the model."""
    p = kind_or_path if isinstance(kind_or_path, str) and kind_or_path.lower().endswith(".glb") else resolve(str(kind_or_path), any_quality=True)
    if not p:
        return "unknown"
    rec = _manifest().get(Path(p).name.lower())
    return (rec or {}).get("verdict", "unknown")


def resolve(kind: str, any_quality: bool = False) -> str | None:
    """THE QUALITY GATE (2026-09-23): a model assetmeta.py measured as poor
    (a mangled generation) is treated as missing, so the kin fallback or the
    parametric build takes its place; any_quality=True hands it out anyway."""
    p = _resolve(kind)
    if p and not any_quality:
        rec = _manifest().get(Path(p).name.lower())
        if rec and rec.get("verdict") == "poor":
            # (2026-12-14) a mangled model under the word's own name does not hide a sound one under another:
            # the poor "mushroom" stood in front of "mushrooms", the poor "log" in front of "logs"
            from .thesaurus import same as _same
            for alt in _same(kind):
                if alt != (kind or "").strip().lower():
                    q = _resolve(alt)
                    if q and (_manifest().get(Path(q).name.lower()) or {}).get("verdict") != "poor":
                        return q
            return None
    return p


# compounds that have their own wardrobe in asset_gen/reference.py and must be
# generated as themselves rather than played by their head noun's model
_OWN_LOOK = {"ghost hunter"}


# JUDGED BY EYE (2026-12-31). Brandon, of a farm girl whose shirt ran into her arm: "some of these characters look to
# be blotchy ... this cannot happen". Every person in the library was drawn on one sheet and looked at. These came
# out of the generator smeared, fused or missing a limb, and the measurements had passed them; each is played by the
# sound model nearest to it until it is made again. FS_SEEN_POOR=0 hands the old models out.
_SEEN_POOR = {
    "girl": "woman", "farmer": "gardener", "cowboy": "sheriff", "cat burglar": "burglar", "chaser": "thug",
    "hot dog vendor": "chef", "lifeguard": "surfer", "swimmer": "surfer", "snowboarder": "mountaineer",
    "tightrope walker": "woman", "caravan leader": "pilgrim", "child": "toon kid", "kid": "toon kid",
     "diver": "surfer", "prince": "knight", "paranormal investigator": "detective", "shepherd": "pilgrim", "shepherdess": "woman", "cowgirl": "woman", "ghost hunter": "detective", "ghost huntress": "woman",
    # (2027-01-01) the postman is a blue uniform in front and an orange one behind
    "postman": "man",
}


def cast(kind: str) -> str:
    """The model that plays a kind: itself, or the sound one standing in for a model judged poor by eye."""
    import os as _os
    k = (kind or "").strip().lower().replace("_", " ")
    if _os.environ.get("FS_SEEN_POOR", "") == "0":
        return (kind or "").strip().lower()
    return _SEEN_POOR.get(k, (kind or "").strip().lower())


def _resolve(kind: str) -> str | None:
    """Return an absolute path to a game-ready GLB for `kind`, or None.
    Raw (unoptimized) generated entries are decimated to game budget on first
    use via the CPU-Blender optimizer, then cached as ready."""
    k = (kind or "").strip().lower()
    import os as _os
    if _os.environ.get("FS_SEEN_POOR", "") != "0":
        k = _SEEN_POOR.get(k, k)
    if k in _PROC_MODULES:
        return _PROC_MODULES[k]
    _pv = proc_vehicle(k)
    if _pv:
        return "proc:" + _pv
    lib = _load()
    # THE HEAD NOUN, NOT ANY WORD (2026-10-07): a kind the library lacks fell
    # back to whichever of its words it had, first word first, so "ghost
    # hunter" was played by the library's GHOST, rigged as a hero and walking
    # upside down in its frame. A compound falls back to its head noun only
    # (a ghost hunter is a hunter, a dragon egg an egg, a pirate ship a ship),
    # and a compound with a look of its own is made, not stood in for.
    _words = k.split()
    _head = (_words[-1],) if len(_words) > 1 and _words[-1] in lib and k not in _OWN_LOOK else ()
    # (2026-12-14) and by any other name the thesaurus knows it under: a hare is the rabbit, a tome the spell book
    from .thesaurus import same as _same
    from .thesaurus import _forms
    _sing = tuple(f for f in _forms(k) if f != k and f in lib)        # 'wolves' is the wolf, 'berries' the berry
    for key in (k, _SYNONYMS.get(k, ""), *_sing, *_same(k), *_head):
        entry = lib.get(key)
        if not entry:
            continue
        if isinstance(entry, str):
            p = BACKEND_ROOT / entry
            if p.exists():
                return str(p)
            continue
        raw = BACKEND_ROOT / entry.get("raw", "")
        if not raw.exists():
            continue
        out = BACKEND_ROOT / "assets" / "library" / f"{key.replace(' ', '_')}.glb"
        try:
            from .bake import optimize_asset
            from .generate import guess_pattern
            optimize_asset(raw, out, target_tris=(80000 if guess_pattern(key) in ('biped', 'quadruped') else 45000),
                           height_m=default_height(key), verbose=False)
            lib[key] = str(out.relative_to(BACKEND_ROOT)).replace("\\", "/")
            _save(lib)
            return str(out)
        except Exception:
            return str(raw)          # bridge down etc. — raw beats nothing
    return None


_SHELF: dict | None = None


def shelf() -> dict:
    """WHAT STANDS ON THE SHELF (2026-12-14): the library's sound models by kind, for the planner to read
    before it names anyone. People and animals are the ones already rigged to walk; a model measured poor,
    a one-off made for a single game ("clue 2", "the three relic") or a file that is gone is left out."""
    global _SHELF
    if _SHELF is not None:
        return _SHELF
    import re as _re
    from .generate import guess_pattern
    out = {"people": [], "animals": [], "vehicles": [], "flyers": [], "swimmers": [], "things": []}
    slot = {"biped": "people", "quadruped": "animals", "vehicle": "vehicles", "flying": "flyers", "aquatic": "swimmers", "static": "things"}
    odd = _re.compile(r"\d|^(the|a|an) |'|_|^(then|len|peace|trick|resonance|path|water|wave|sand|food|honey|driver|passenger|runner|picker|scavenger|"
                      r"people|opponent|rival|guide|customer|guest|keeper|chaser|striker|panel|sample|cure|lense|plant|city \w+|hidden \w+)$")
    lib_dir = BACKEND_ROOT / "assets" / "library"
    _lib0 = _load()
    for k in sorted(_lib0):
        if not isinstance(_lib0[k], str):
            continue                      # a raw entry is tidied on first use, not by being read out
        if odd.search(k) or k.startswith(("blocky ", "toon ", "anime ", "clay ")) or len(k) > 22:
            continue
        pat = guess_pattern(k)
        if pat in ("biped", "quadruped") and not (lib_dir / f"{k.replace(' ', '_')}_anim.glb").exists():
            continue
        try:
            if not resolve(k):
                continue
        except Exception:
            continue
        out[slot.get(pat, "things")].append(k)
    _SHELF = out
    return out


def canonical(kind: str) -> str:
    """The library's own name for a word (2026-12-14): 'hares' and 'hare' are 'rabbit', a 'sorcerer' the
    'wizard'. Whoever rigs, sizes or caches by name must do it under this one: the first build with the
    thesaurus spent a quarter of an hour rigging a second rabbit called hare."""
    k = (kind or "").strip().lower()
    lib = _load()
    if not k or k in lib or k in _PROC_MODULES:
        return k
    from .thesaurus import _forms, same as _same
    for f in _forms(k):
        if f in lib:
            return f
    if _SYNONYMS.get(k) in lib:
        return _SYNONYMS[k]
    for c in _same(k):
        if c in lib and resolve(c):
            return c
    return k


def main_engine_ready() -> bool:
    """Can the detailed mesh engine (TRELLIS.2) make a new model on this machine? It needs Meta's DINOv3
    encoder, a gated download: until that is in the Hugging Face cache every new mesh comes from the quick
    fallback engine. FS_MAIN_ENGINE=1/0 overrides the look."""
    import os
    v = os.environ.get("FS_MAIN_ENGINE", "").strip()
    if v in ("0", "1"):
        return v == "1"
    try:
        hub = Path(os.environ.get("HF_HOME") or (Path.home() / ".cache" / "huggingface")) / "hub"
        return any(d.name.lower().startswith("models--facebook--dinov3") for d in hub.iterdir())
    except Exception:
        return False


def stand_in(kind: str) -> str | None:
    """THE NEAREST THING ON THE SHELF (2026-12-14). A word the library lacks, with a model close to it standing
    there (thesaurus.KIN: a miner by the engineer in the hard hat, a lion by the tiger, a lantern by the lamp),
    is played by that model instead of being made on the spot by the fallback engine. Returns the kind to
    cast, or None: when the word is in the library already, when nothing close is, or when the main engine
    is ready to make the real thing (FS_STANDINS=1 keeps stand-ins on regardless, =0 turns them off)."""
    import os
    k = (kind or "").strip().lower()
    if not k or resolve(k):
        return None
    sw = os.environ.get("FS_STANDINS", "").strip()
    if sw == "0" or (sw != "1" and main_engine_ready()):
        return None
    from .thesaurus import kin as _kin
    cands = _kin(k)
    if not cands and " " in k:
        cands = _kin(k.split()[-1])          # "an old sailor", "a desert bandit chief": the head noun's kin
    for c in cands:
        if c != k and resolve(c):
            return c
    return None


# Category stand-ins (2026-07-08): when a hero/prop can't be resolved AND can't
# be generated (e.g. a brand-new species on a GPU-less machine), we degrade to
# the CLOSEST asset of the SAME kind — a polar bear becomes a wolf, NEVER a
# man-with-a-sword. Ordered by visual similarity; the first that resolves wins.
_NEAREST = {
    "quadruped": ("wolf", "dog", "fox", "horse", "cat", "monkey", "penguin", "dragon"),
    "biped":     ("man", "knight", "samurai", "wizard"),
    "vehicle":   ("car", "truck"),
    "aquatic":   ("whale",),
    "flying":    ("dragon", "firefly"),
    "static":    ("man",),
}


def nearest(kind: str, pattern: str = "biped") -> str:
    """Closest available library asset of the SAME category as `kind`.

    Used as an honest stand-in when the real asset can't be built yet (a new
    species that needs a GPU to generate). Never crosses categories, so an
    animal hero never degrades to a human. Returns a kind name that `resolve`
    is guaranteed to satisfy (falls back to the first playable asset)."""
    if resolve(kind):
        return (kind or "").strip().lower()
    # (2026-12-17) the thesaurus first, then the animal nearest in size: a squirrel was played by a wolf,
    # the first name on the four-legged list, four times its height
    from .thesaurus import kin as _kin
    for cand in _kin(kind):
        if resolve(cand):
            return cand
    if pattern == "quadruped":
        import math as _m
        th = _true_height(kind)
        if th:
            shelf = [(abs(_m.log(_true_height(c) / th)), c) for c in
                     ("mouse", "hedgehog", "rabbit", "cat", "fox", "dog", "wolf", "sheep", "deer", "bear", "tiger", "horse", "cattle", "moose", "elk", "elephant")
                     if _true_height(c) and resolve(c)]
            if shelf:
                return min(shelf)[1]
    for cand in _NEAREST.get(pattern, _NEAREST["biped"]):
        if resolve(cand):
            return cand
    for cand in ("man", "fox", "car"):          # last resort: anything playable
        if resolve(cand):
            return cand
    return "man"


# TRUE SIZES (2026-10-04). A wolf, a bear, a gazelle and a cheetah all came
# out one metre tall because nothing in the old table named them, and a cat
# stood as tall as a dog. Heights here are the model's standing height as the
# runtime scales it (head included; a flyer's or swimmer's longest span, since
# those are normalised by their longest dimension). Whole words, so a cat
# burglar is a person; people are checked first for the same reason.
_TRUE_HEIGHT = (
    (("man", "woman", "person", "human", "knight", "wizard", "witch", "burglar", "thief", "girl", "boy",
      "hunter", "ranger", "explorer", "detective", "soldier", "guard", "farmer", "shepherd", "pirate",
      "astronaut", "scientist", "engineer", "keeper", "courier", "samurai", "ninja", "princess", "prince",
      "king", "queen", "villager", "zombie", "skeleton", "vampire", "elf", "orc", "goblin",
      "monk", "nun", "priest", "chef", "cook", "nurse", "doctor", "carpenter", "catcher", "sheriff", "bandit",
      "cowboy", "diver", "miner", "pilot", "sailor", "captain", "barista", "gardener", "firefighter"), 1.75),
    (("child", "kid"), 1.2), (("dwarf",), 1.3), (("giant", "troll", "ogre"), 3.2),
    (("mouse", "rat", "hamster", "frog", "toad"), 0.12), (("squirrel", "weasel", "ferret", "chipmunk", "lizard"), 0.2),
    (("cat", "kitten", "rabbit", "bunny", "hare", "skunk"), 0.32), (("raccoon", "badger", "fox", "otter", "beaver"), 0.45),
    (("dog", "puppy", "coyote", "jackal"), 0.62), (("wolf", "hyena", "husky"), 0.85),
    (("sheep", "goat", "lamb", "boar", "pig"), 0.95), (("gazelle", "antelope", "impala"), 1.05),
    (("cheetah", "leopard", "panther", "cougar", "puma", "jaguar", "lynx"), 0.9),
    (("lion", "lioness", "tiger"), 1.2), (("bear", "panda"), 1.4), (("grizzly",), 1.5), (("gorilla",), 1.55),
    (("deer", "reindeer", "caribou", "zebra", "donkey"), 1.45), (("horse", "pony", "stallion", "mare", "cow", "cattle", "bull", "ox", "bison", "buffalo"), 1.7), (("cub",), 0.7), (("wendigo",), 2.4),
    (("elk", "moose", "camel", "llama"), 2.2), (("rhino", "rhinoceros", "hippo", "hippopotamus"), 1.8),
    (("elephant", "mammoth"), 3.2), (("giraffe",), 5.0), (("kangaroo",), 1.5), (("monkey", "chimp", "chimpanzee", "ape", "lemur"), 0.8),
    (("crocodile", "alligator", "caiman"), 3.5), (("snake", "serpent", "cobra", "python", "viper"), 1.8),
    (("chicken", "hen", "rooster", "duck"), 0.45), (("goose", "swan", "turkey"), 0.8), (("penguin",), 0.8),
    (("firefly", "fireflie", "bee", "wasp", "fly", "moth"), 0.12), (("butterfly", "dragonfly"), 0.18),
    # (2026-10-22) the small walkers a "tiny hero in a giant room" sentence names: an ant
    # was sized as a 1 m nothing-in-particular
    (("ant", "beetle", "ladybug", "ladybird", "cricket", "grasshopper", "cockroach", "roach", "pillbug", "woodlouse",
      "spider", "snail", "slug", "caterpillar", "worm"), 0.14),
    (("hedgehog", "crab", "tortoise", "seahorse"), 0.25), (("jellyfish",), 0.6), (("octopus", "squid"), 0.9),
    (("train", "locomotive"), 4.4), (("rover", "buggy"), 2.0),
    (("sparrow", "songbird", "swallow", "finch", "robin"), 0.3), (("bat", "parrot", "pigeon", "dove"), 0.5),
    (("crow", "raven", "owl", "gull", "seagull"), 1.0), (("eagle", "hawk", "falcon", "vulture", "condor"), 2.0),
    (("pegasus", "alicorn"), 2.0),   # (2026-12-19) a winged horse is a big horse, not a dragon
    (("dragon", "wyvern", "griffin", "gryphon", "phoenix"), 3.2),
)


def _true_height(kind: str) -> float | None:
    # a noun phrase names its thing last: a pirate SHIP, a cat BURGLAR, an alpha WOLF
    import re as _re
    toks = _re.findall(r"[a-z]+", (kind or "").lower())
    if not toks:
        return None
    t = toks[-1]
    for cand in (t, t[:-1] if t.endswith("s") and len(t) > 3 and not t.endswith("ss") else t,
                 t[:-3] + "y" if t.endswith("ies") else t, t[:-3] + "f" if t.endswith("ves") else t):
        for words, h in _TRUE_HEIGHT:
            if cand in words:
                return h
    return None


_MEASURED: dict | None = None


def _measured() -> dict:
    """kind -> {w, h, d, tris, source} for models that arrived at true scale."""
    global _MEASURED
    if _MEASURED is None:
        try:
            _MEASURED = json.loads((BACKEND_ROOT / "assets" / "library_sizes.json").read_text(encoding="utf-8"))
        except Exception:
            _MEASURED = {}
    return _MEASURED


def default_height(kind: str) -> float:
    k = (kind or "").lower()
    for _pre in ("toon ", "anime ", "clay "):     # a drawn gardener is as tall as a gardener
        if k.startswith(_pre):
            k = k[len(_pre):]
    _pv = proc_vehicle(k)
    if _pv:
        return PROC_VEHICLE_SIZE[_pv][0]
    # (2026-12-14) a model that came with its true size (tools/cc0_library.py) is placed at it:
    # a bucket is 0.55 m, not the 1.0 m of a thing nobody measured
    ms = _measured().get(k) or _measured().get(canonical(k))
    if ms and ms.get("h", 0) > 0.02:
        return float(ms["h"])
    th = _true_height(k)
    if th is not None:
        return th
    import re
    _last = (re.findall(r"[a-z]+", k) or [""])[-1]
    # (2026-10-07) a word for a person by what they do is a person's height:
    # "fish" inside "fisherman" played a 0.8 m fisherman
    if len(_last) > 4 and re.search(r"(?:man|woman|men|keeper|chaser|grapher|vintner|rider|walker|runner|seeker|worker|maker|monk|smith|herd|ist|ian|wrestler|boxer|fencer|gymnast|jockey|sprinter|skater|surfer|skier|archer|golfer|matador|lifter|rikishi|yokozuna|leader)$", _last):   # (2026-10-27) a sumo wrestler was sized at 1.0 m
        return 1.75
    # (2026-10-25) the head noun decides before any word inside the phrase does: "hot dog vendor"
    # was sized as a dog (0.6 m). A person-word last is a person's height
    try:
        from app.game_export.generate import _BIPED
        if _last in _BIPED or (len(_last) > 4 and _last[:-1] in _BIPED and _last.endswith("s")):   # (2026-12-13) "guests" are guests
            return 1.75
    except Exception:
        pass
    for words, h in ((("dog", "cat", "fox", "rabbit"), 0.6),
                     (("horse", "cow", "deer"), 1.7),
                     (("car", "truck", "vehicle"), 1.4),
                     (("pegasus",), 2.0),
                     (("dragon", "griffin"), 3.2),
                     (("bird", "eagle", "hawk", "owl", "bat"), 0.5),
                     (("plane", "jet", "helicopter", "spaceship"), 3.0),
                     (("whale", "orca"), 8.0),
                     (("shark", "dolphin"), 2.6),
                     (("fish", "turtle", "seal", "stingray"), 0.8),
                     (("boat", "ship", "submarine"), 6.0),
                     (("monkey", "ape", "chimp"), 0.9),
                     (("penguin",), 0.8),
                     (("bottle", "cup", "mug", "vase", "lantern"), 0.35),
                     (("crate", "barrel", "chest", "banana"), 0.6),
                     (("man", "woman", "person", "human", "knight", "wizard"), 1.75)):
        # a compound names its thing last (a sailboat is a boat, a bobcat a
        # cat), so a keyword has to END a word: a carpenter is not a car
        if any(re.search(re.escape(w) + r"(?:s|es)?\b", k) for w in words):
            return h
    # A PERSON NOBODY LISTED IS A PERSON'S HEIGHT (2026-10-11): a generated
    # gladiator went into the arena at 1.0 m, the unknown default
    try:
        from app.game_export.generate import _BIPED
        if _last in _BIPED or (len(_last) > 4 and _last[:-1] in _BIPED and _last.endswith("s")):   # (2026-12-13) "guests" are guests
            return 1.75
    except Exception:
        pass
    return 1.0
