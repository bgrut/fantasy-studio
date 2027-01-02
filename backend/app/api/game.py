"""Game-mode API (Phase 30): prompt → playable web game, served back to the
frontend. Mirrors the render-jobs UX (submit → poll → play) but games build in
seconds and need NO GPU (library assets), so this works while the video lane's
generation is GPU-blocked.

Jobs are in-memory (games rebuild in ~30s; no DB migration risk). Built games
are served by the /games static mount added in main.py.
"""
from __future__ import annotations

import json
import sys
import threading
import time
import traceback
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()

BACKEND_ROOT = Path(__file__).resolve().parents[2]
GAME_JOBS_DIR = BACKEND_ROOT / "renders" / "game_jobs"

_jobs: dict[int, dict] = {}
_next_id = 1


def _rescan_jobs_from_disk() -> None:
    """THE GALLERY REMEMBERS (2026-09-20). Jobs lived only in memory and ids
    restarted at one, so a restart forgot every game the studio had built and
    the next build overwrote job_1's folder. Every finished build on disk
    comes back as a complete job (its spec, its sentence, its picture), and
    the id count continues past them."""
    global _next_id
    if not GAME_JOBS_DIR.exists():
        return
    import json as _json
    found = []
    for d in GAME_JOBS_DIR.iterdir():
        if not d.is_dir() or not d.name.startswith("job_") or not d.name[4:].isdigit():
            continue
        dist = d / "dist"
        if not (dist / "index.html").exists():
            continue
        spec_path = dist / "spec.json"
        try:
            spec = _json.loads(spec_path.read_text(encoding="utf-8")) if spec_path.exists() else {}
        except Exception:
            spec = {}
        jid = int(d.name[4:])
        if jid in _jobs:
            continue
        try:
            at = spec_path.stat().st_mtime if spec_path.exists() else d.stat().st_mtime
        except Exception:
            at = 0.0
        # (2026-12-16) the spec a game is rebuilt from is spec_full.json, written beside dist for this purpose. A
        # restored job carried dist/spec.json instead, whose models are named as the page finds them
        # ("./assets/rock.glb"), so after any restart "Export game" and publishing failed with "asset missing".
        _full = spec
        try:
            if (d / "spec_full.json").exists():
                _full = _json.loads((d / "spec_full.json").read_text(encoding="utf-8")) or spec
        except Exception:
            _full = spec
        job = {
            "id": jid, "prompt": spec.get("prompt") or "", "status": "complete", "stage": "done",
            "title": spec.get("title") or "", "genre": spec.get("genre") or "adventure",
            "player": (spec.get("player") or {}).get("name") if isinstance(spec.get("player"), dict) else None,
            "seed": spec.get("seed"), "created_at": at, "updated_at": at,
            "play_url": f"/games/job_{jid}/dist/", "spec_resolved": _full, "restored": True,
            "notes": ["restored from disk after a restart"],
        }
        if (dist / "_shot.png").exists():
            job["shot"] = f"/games/job_{jid}/dist/_shot.png"
        found.append(job)
    for job in found:
        _jobs[job["id"]] = job
    if _jobs:
        _next_id = max(_next_id, max(_jobs) + 1)


_rescan_jobs_from_disk()
_lock = threading.Lock()


def _record_start(prompt: str) -> int | None:
    """Insert a render_jobs row so game builds show up LIVE in the pipeline
    bar and land in Gallery/Insights like every video run. Never raises."""
    try:
        from app.db import get_conn
        with get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO render_jobs(project_name, topic, template_name, status, provider_name) "
                "VALUES ('game', ?, '__game__', 'rendering', 'GameExport')",
                (prompt,))
            return cur.lastrowid
    except Exception:
        return None


def _record_finish(row_id: int | None, ok: bool, play_url: str | None,
                   error: str | None) -> None:
    if row_id is None:
        return
    try:
        from app.db import get_conn
        with get_conn() as conn:
            conn.execute(
                "UPDATE render_jobs SET status=?, output_url=?, error_text=?, "
                "updated_at=datetime('now') WHERE id=?",
                ("complete" if ok else "failed", play_url, error, row_id))
    except Exception:
        pass


class GameExportRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)
    player: str | None = None    # override; None = cast from the prompt (extractor)
    godot: bool = False          # also emit a Godot 4 project
    seed: int | None = None      # world-layout seed; None = fresh random level
    base_job_id: int | None = None   # R-ITER: edit THIS game instead of generating anew
    # Phase 42 Inspector: the point (and thing) the user clicked in the game —
    # "place a book here" gets real coordinates instead of guessing
    at_x: float | None = None
    at_z: float | None = None
    at_target: str | None = None     # what was clicked: "ground", "wolf", ...
    # Phase 44: LINE TOOL second point — "place a fence here" tiles segments
    # from (at_x, at_z) to (at_x2, at_z2)
    at_x2: float | None = None
    at_z2: float | None = None
    # Phase 44: STYLE PRESET — user-selected in the studio, never LLM-guessed
    style: str | None = None
    # Phase 45: VIEW PRESET — 3d / topdown (2D Zelda) / side (side-scroller)
    view: str | None = None
    # Phase 44: RULE CHIP toggle — deterministic edit on one placed item
    rule_index: int | None = None
    rule_name: str | None = None
    rule_on: bool | None = None
    # Phase 136: dist-relative or assets/splats path of a Gaussian-splat world
    splat: str | None = None
    pano: str | None = None          # Phase 140: scene-image panorama world
    procedural: bool = False         # build vehicles in code (crisp) vs generated mesh
    # Pivot Move 1: LOCKED LAYERS — sections the user approved; edits carry
    # them forward verbatim ("player" | "world" | "objectives" | "entities" |
    # "entities:<name>"). None = keep the base game's locks.
    locked: list[str] | None = None
    # Pivot Move 5: QUALITY PACK — none/cinematic/noir/golden/retro
    grade: str | None = None


# FACTORY-READS-AS-FACTORY (2026-09-08): the LLM classified "a rusted mining
# outpost on a dead red moon" as an adventure one run and a factory the next,
# and the adventure reading costs a 25-minute hero mesh on CPU. The words that
# make a prompt a factory are few and deterministic, so read them here — the
# same way the swim guard reads "ocean" — and hold the genre to what they say.
import re as _fre
# (2026-12-12) to storm a castle, a gatehouse or a keep: come at from outside (COURTYARD storm in the runtime)
_BOARD_SHIP_RE = r"\bboard(?:s|ing|ed)?\s+(?:a|an|the|his|her|their)\s+(?:[a-z-]+\s+){0,2}(?:galleons?|ships?|frigates?|vessels?|brigs?|man-o'?-wars?|warships?|merchantm[ae]n|schooners?|sloops?)\b"
_STORM_CASTLE_RE = r"\bstorm(?:s|ed|ing)?\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}(?:castles?|gatehouses?|keeps?|fortress\w*|citadels?|strongholds?)\b"
_FACTORY_WORDS = _fre.compile(
    r"\b(factor(y|ies)|conveyor\w*|automat\w*|refiner\w*|smelt\w*|foundr(y|ies)|"
    r"production line|assembly line|logistics|supply chain|"
    r"mining (outpost|colony|base|station|rig|camp|op\w*)|ore processing|"
    r"bakery|brewery|distillery|sawmill|cannery|shipyard|windmill|watermill|"
    r"idle game|incremental game)\b", _fre.I)


# A LOOK IS ASKED FOR, NOT GUESSED (2026-09-29). Since 2026-08-30 the
# extractor chose a stylised look for nearly every prompt so no two games
# looked alike, and it overshot: of eleven different games, eight came out
# pixel, low-poly, cartoon, noir or horror when their sentences asked for none
# of it, and pixel and noir also moved the camera (a space shooter became a
# top-down 8-bit map). A stylised look is kept when the prompt's own words ask
# for it; otherwise the game is photoreal, and the studio's style chips still
# choose anything.
_STYLE_ASKED = {
    "cartoon": r"\b(cartoon\w*|toon|cel[- ]?shad\w*|cute|kids?|children|playful|whimsical|goofy|silly|pixar|disney)\b",
    "sketch": r"\b(sketch\w*|pencil|hand[- ]?drawn|doodle\w*)\b",
    "anime": r"\b(anime|manga|ghibli|chibi|shonen)\b",
    "horror": r"\b(horror|creepy|scary|terrifying|haunt\w*|nightmare\w*|dread|cursed|undead|asylum|eerie)\b",
    "pixel": r"\b(pixel\w*|8[- ]?bit|16[- ]?bit|retro|arcade|sprites?)\b",
    "lowpoly": r"\b(low[- ]?poly|polygonal|faceted|minimalist|flat[- ]?shaded)\b",
    "illustrated": r"\b(illustrat\w*|poster|painted|painterly|firewatch)\b",
    "dunescape": r"\b(dunes?|pilgrim\w*|journey)\b",
    "watercolor": r"\b(watercolou?r\w*|pastel|fairy ?tales?|gentle)\b",
    # (2026-10-26) a clay bowl on a potter's wheel is a thing in the world, not the world's look:
    # "a potter throwing a clay bowl on a wheel in a sunny Greek village" was built in plasticine
    "claymation": r"\b(clay(?!\s+(?:bowls?|pots?|jars?|vases?|cups?|plates?|tiles?|bricks?|pits?|soil|courts?|ovens?|kilns?|pipes?|tablets?|roofs?|pottery|figurines?|lamps?|jugs?|urns?|amphora\w*))\w*|plasticine|stop[- ]?motion|toys?)\b",
    "noir": r"\b(noir|black[- ]and[- ]white|monochrome|limbo|1940s|silhouettes?)\b",
    "storybook": r"\b(storybook|picture ?book|gothic|tim burton|bedtime)\b",
    "kawaii": r"\b(kawaii|cute|adorable|candy ?land|candyland|gumdrops?|lollipops?|sugar ?land)\b",
    "comic": r"\b(comic\w*|graphic novel)\b",
    # (2026-10-24) a paper lantern, a paperboy and a paper round are things in a world, not its look:
    # "a paper lantern festival ... at night" was cut out of card under a daylight grade
    "papercraft": r"\b(paper(?!\s*(?:lanterns?|boys?|girls?|routes?|rounds?|mills?)\b)\w*|origami|cardboard)\b",
    "synthwave": r"\b(synthwave|retrowave|vaporwave|outrun|80s)\b",
}


# a sentence about riding the log drive (2026-10-24): the hero casting and the log rule both read it
# (2026-10-24) rowing a boat: "rows", "rowing", a rowboat or a dinghy; not "rows of lavender"
_ROW_RE = _fre.compile(r"\b(row(?:s|ing|ed)?(?! of\b)(?= (?:a |the |his |her |their |out |across |over |to |back |hard |supplies|home|ashore|passengers|people|tourists|travell?ers|pilgrims|visitors|villagers|cargo|goods|fishermen|monks)|$)|rowboats?|row ?boats?|rowing boats?|dinghy|dinghies|dory|dories|skiff|oars(?:man|men)?)\b")
_LOG_RIDE_RE = _fre.compile(r"\b(log ?drivers?|log ?driving|log ?drives?|log ?roll(?:ing|ers?)|logrolling|river ?drivers?|river ?pigs?|log ?jams?|rid(?:e|es|ing) (?:a |the |down )?(?:logs?|timber)|(?:timber|logs?) (?:down|on|along) (?:a |the )?(?:wild |fast |rushing )?rivers?)\b")


# what a sentence NAMES as its look, for deciding against a chip: the style
# words themselves, never the incidental ones (a game "for kids" is not a
# request to overrule the chip). "default" is photoreal.
_STYLE_NAMED = [
    ("default", r"\b(photo-?real\w*|realistic|realism|lifelike|life-like|hyper-?real\w*|cinematic|gritty)\b"),
    ("cartoon", r"\b(cartoon\w*|toon|cel[- ]?shad\w*|pixar)\b"),
    ("horror", r"\b(horror|creepy|scary|terrifying|haunt\w*|nightmare\w*|eerie)\b"),
    ("pixel", r"\b(pixel[- ]?art|pixel\w*|8[- ]?bit|16[- ]?bit)\b"),
    ("lowpoly", r"\b(low[- ]?poly)\b"),
    ("anime", r"\b(anime|manga|ghibli)\b"),
    ("noir", r"\b(noir|black[- ]and[- ]white|monochrome)\b"),
    ("watercolor", r"\b(watercolou?r\w*)\b"),
    ("claymation", r"\b(claymation|plasticine|stop[- ]?motion)\b"),
    ("papercraft", r"\b(papercraft|origami)\b"),
    ("synthwave", r"\b(synthwave|retrowave|vaporwave|outrun)\b"),
    ("sketch", r"\b(sketch\w*|pencil[- ]drawn|hand[- ]?drawn)\b"),
    ("comic", r"\b(comic[- ]book|graphic novel)\b"),
    ("kawaii", r"\b(kawaii)\b"),
]


def _prompt_names_style(prompt: str):
    t = (prompt or "").lower()
    for st, pat in _STYLE_NAMED:
        if _fre.search(pat, t):
            return st
    return None


def _glb_rigged(path) -> bool:
    """Whether a .glb carries a skin or animation clips (reads only its JSON
    chunk). A path that is not a readable glb counts as rigged: this is a
    guard against one known failure, not a validator."""
    try:
        import json as _gj
        import struct as _gs
        with open(path, "rb") as fh:
            head = fh.read(20)
            if head[:4] != b"glTF":
                return True
            n = _gs.unpack("<I", head[12:16])[0]
            doc = _gj.loads(fh.read(n).decode("utf-8", "replace"))
        return bool(doc.get("skins") or doc.get("animations"))
    except Exception:
        return True


def _style_asked(style: str, prompt: str) -> bool:
    """Whether the sentence itself asks for this look."""
    pat = _STYLE_ASKED.get(style or "")
    return bool(pat and _fre.search(pat, (prompt or "").lower()))


# A PLACE YOU GO IS NOT A MACHINE YOU RUN (2026-10-04). "A shepherd crossing a
# meadow to the windmill on the hill" built a factory: windmill is on the
# factory list because "run a windmill that grinds grain" is one. A building
# named as where the walk ends ("to the windmill", "reach the old bakery")
# is a destination, and only counts when some other factory word is there.
_DESTINATION = _fre.compile(
    # (2026-10-22) "a hedgehog rolls through a candy factory" was a production-line sim:
    # moving through, across or round a factory is being in a place, and the place may
    # carry its own word (candy, toy, chocolate)
    # (2026-12-16) "a village with a windmill": something a place has is scenery too
    r"\b(to|reach|toward|towards|find|into|past|at|near|by|from|explore|explores|exploring|visit|enter|inside|through|across|around|round|in|within|throughout|with|beside|behind|under|below|beneath)\s+"
    r"(?:the |an? |old |abandoned |ruined |haunted |\w+'s )*(?:[a-z-]+ ){0,2}?"
    r"(bakery|brewery|distillery|sawmill|cannery|shipyard|windmill|watermill|factory|foundry|refinery)\b", _fre.I)


# a frontier town (2026-10-06): the runtime lays out its own street (WEST)
WEST_RE = r"\b(wild west|old west|western|frontier|cowboys?|cowgirls?|sheriffs?|saloons?|outlaws?|gunslingers?|high noon|desperados?)\b"
# aboard a space station (2026-10-06): the level is its inside
STATION_RE = (r"\b(space ?stations?|orbital (?:station|platform|outpost)|starships?|spaceships? interior|"
              r"aboard (?:the |a |an )?(?:ship|station|starship|space ?ship)|zero[- ]?g(?:ravity)?|"
              r"moon ?base|lunar base|mars ?base)\b")
# A SERVICE GAME (2026-10-06): brewing or cooking for customers at a counter
SERVICE_RE = (r"\b(barista|caf[e\u00e9]s?|coffee ?(?:shop|house|bar|cart)|tea ?(?:room|shop|house)|"
              r"diner|bistro|restaurant|food ?truck|waiter|waitress|bartender|"
              r"serve (?:the )?(?:customers|orders|drinks|food|coffee))\b")

def _reads_as_factory(prompt: str) -> bool:
    p = prompt or ""
    # (2026-12-30) ONE WORD IN A LIST IS SCENERY. "The farm has a red barn, a windmill, a scarecrow..." was built as
    # the factory game and lost all twenty-two of its details. A mill, a bakery or a brewery named as one item of
    # a list, or anywhere after the first sentence of a longer description, is a building in the world
    _first = _fre.split(r"(?<=[.!?])\s+", p.strip(), maxsplit=1)[0]
    _bw = r"(?:bakery|brewery|distillery|sawmill|cannery|shipyard|windmill|watermill)"
    hits = []
    for m in _FACTORY_WORDS.finditer(p):
        w = m.group(0).lower()
        if _fre.fullmatch(_bw, w):
            if m.start() >= len(_first):
                continue
            if "," in _first and (_fre.search(r"(?:,|\band)\s+(?:an?\s+|the\s+)?(?:[a-z]+\s+)?$", p[:m.start()].lower()) or _fre.match(r"\s*(?:,|\s+and\b)", p[m.end():].lower())):
                continue
        hits.append(w)
    if not hits:
        return False
    dest = {m.group(m.lastindex).lower() for m in _DESTINATION.finditer(p)}
    if not dest:
        return True
    return any(h.split()[0].rstrip("s") not in {d.rstrip("s") for d in dest}
               and h not in dest for h in hits)


def _expand_design_doc(prompt: str) -> str | None:
    """DESIGN-DOC-ALWAYS (2026-07-29): every build thinks like a game
    designer first — the local LLM expands the one-liner into a compact
    implementation doc (world, hero+abilities, mission beats, enemies,
    special rules), and EXTRACTION consumes the doc. This is the Claude-Code
    pattern: write the plan, then implement it. The user's literal words
    stay authoritative — the doc may only ADD detail, never contradict.
    Returns None (build from the raw prompt, exactly as before) when the
    prompt is already doc-sized or the LLM is unavailable."""
    if len(prompt) > 400:
        return None                      # user already wrote a design doc
    try:
        from app.orchestrator.llm import OllamaClient
        msg = OllamaClient().chat(
            [{"role": "system", "content":
              "You are a AAA game designer. Expand the player's one-line "
              "game idea into a compact implementation doc, max 180 words, "
              "with exactly these sections:\n"
              "WORLD: setting, time of day, weather, mood.\n"
              "HERO: who they are, how they move, signature ability/element "
              "(only if the concept implies one).\n"
              "MISSION: 2-4 concrete objective steps with counts.\n"
              "ENEMIES: kinds, counts, behavior.\n"
              "FEEL: one line on pacing and atmosphere.\n"
              "HARD RULES: never contradict or drop anything the player "
              "stated: every noun, number, and place they wrote must appear "
              "unchanged. Add vivid, specific detail only where they were "
              "silent. Plain text, no markdown headers beyond the section "
              "names."},
             {"role": "user", "content": prompt}],
            temperature=0.6, max_tokens=340)
        doc = (msg or {}).get("content") or ""
        return doc.strip() if len(doc.strip()) > 80 else None
    except Exception:  # noqa: BLE001 — LLM down: raw prompt path unchanged
        return None


_CAR_CLASSES = {
    # class -> parametric silhouette (metres + ratios). Hand-tuned so each
    # reads instantly from a distance: a coupe is long/low, a truck is tall
    # with a short cabin pushed forward.
    "sports":   {"length": 4.35, "width": 1.90, "bodyH": 0.50, "bodyY": 0.44,
                 "cabinLen": 0.40, "cabinH": 0.40, "cabinX": -0.06,
                 "wheelR": 0.33, "wheelBase": 0.32},
    "sedan":    {"length": 4.70, "width": 1.83, "bodyH": 0.62, "bodyY": 0.52,
                 "cabinLen": 0.46, "cabinH": 0.52, "cabinX": -0.03,
                 "wheelR": 0.34, "wheelBase": 0.31},
    "suv":      {"length": 4.75, "width": 1.95, "bodyH": 0.80, "bodyY": 0.66,
                 "cabinLen": 0.52, "cabinH": 0.62, "cabinX": -0.02,
                 "wheelR": 0.40, "wheelBase": 0.30},
    "truck":    {"length": 5.40, "width": 2.02, "bodyH": 0.84, "bodyY": 0.72,
                 "cabinLen": 0.36, "cabinH": 0.66, "cabinX": 0.10,
                 "wheelR": 0.44, "wheelBase": 0.31},
    "van":      {"length": 5.10, "width": 1.98, "bodyH": 0.96, "bodyY": 0.70,
                 "cabinLen": 0.66, "cabinH": 0.70, "cabinX": -0.04,
                 "wheelR": 0.38, "wheelBase": 0.32},
    "taxi":     {"length": 4.72, "width": 1.86, "bodyH": 0.66, "bodyY": 0.54,
                 "cabinLen": 0.48, "cabinH": 0.56, "cabinX": -0.02,
                 "wheelR": 0.35, "wheelBase": 0.31},
}
_CAR_PAINT = {
    "red": 0xb5202a, "blue": 0x1e4f9c, "black": 0x14161a, "white": 0xdfe3e8,
    "silver": 0xa9b0b8, "grey": 0x6d737a, "gray": 0x6d737a, "green": 0x1f6b3a,
    "yellow": 0xd9a410, "orange": 0xcf5a12, "purple": 0x5b2c86,
    "gold": 0xc8a13a, "pink": 0xcf5f8f,
}


def _singular(w: str) -> str:
    """wolves -> wolf, boxes -> box, benches -> bench, berries -> berry, glass stays."""
    w = (w or "").lower()
    if w in ("zombies", "cookies", "pixies", "genies", "brownies", "rookies", "movies", "selfies", "goalies", "hoodies", "calories", "birdies"):
        return w[:-1]
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith("ves") and len(w) > 4 and w not in ("eaves", "olives", "caves", "graves", "waves", "doves", "stoves", "groves", "coves"):
        return w[:-3] + "f"
    if w.endswith(("ches", "shes", "xes", "sses", "zes")):
        return w[:-2]
    if w.endswith("s") and not w.endswith("ss") and len(w) > 3:
        return w[:-1]
    return w

# EDITS THAT NEED NO PLANNER (2026-12-30). The edit benchmark ran the same eighteen edits twice and got two scores:
# whatever goes through the planner is not the same twice, and four kinds of edit never landed at all. These are
# read from the words and applied to the plan directly: a recolour, a cast member added at a spot, a swap of the
# clicked or named character, and the grass. Anything not understood here returns None and goes to the planner.
_EDIT_COLOURS = {
    "red": "#c22a22", "blue": "#2a5fd0", "green": "#2f9a3c", "yellow": "#e6c520", "gold": "#d9a520", "golden": "#d9a520",
    "silver": "#c4c8cf", "white": "#f0f0ee", "black": "#1c1c1e", "purple": "#9038c0", "violet": "#7a3cc0", "pink": "#ee6fa8",
    "orange": "#e8781e", "brown": "#7a4a26", "grey": "#808488", "gray": "#808488", "cyan": "#2ac0d0", "teal": "#1f8f88",
    "turquoise": "#30c8b8", "crimson": "#a0142a", "scarlet": "#d02418", "navy": "#1c2c6c", "bronze": "#b0703a", "copper": "#b86a3c",
    "magenta": "#d030a0", "lime": "#8ad030", "maroon": "#701a24", "tan": "#c8a878", "beige": "#d8c8a8", "ivory": "#ece6d0",
    "emerald": "#1fa060", "ruby": "#b0182c", "sapphire": "#2048b0"}
_EDIT_GREY_PARTS = {"armour", "armor", "mail", "plate", "helmet", "helm", "sword", "shield", "blade", "steel", "metal",
                    "chestplate", "breastplate", "gauntlet", "gauntlets", "axe", "spear", "lance"}
_EDIT_GLOW_PARTS = {"flame", "flames", "fire", "glow", "light", "lamp", "lantern", "ember", "embers"}
_EDIT_PROPS = {"fence", "sign", "rock", "tree", "bench", "campfire", "chest", "book", "crate", "barrel", "lamp", "wall", "building",
               "house", "torch", "beacon", "flower", "bush", "table", "chair", "statue", "storefront", "tower", "hut", "tent", "well"}
_EDIT_FOES = {"wolf", "bear", "zombie", "skeleton", "goblin", "monster", "spider", "dragon", "ghost", "bandit", "orc", "troll",
              "enemy", "demon", "vampire", "werewolf", "pirate", "robot", "alien", "snake", "scorpion", "shark", "rat"}
_EDIT_NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12}


# THE THINGS A DESCRIPTION NAMES (2026-12-30). "On the beach there are a wrecked rowboat, a treasure chest, a campfire,
# a cannon and three barrels" built the island and none of the five. A named thing that the library holds as a sound
# model (or the runtime draws itself) is stood beside the path out of the start, in the order it was named.
# (words, library kind or runtime prop, height in metres, how many a bare plural means)
_NAMED_PROPS = [
    (r"(?:wooden |covered |old |broken |hay )?(?:wagons?|stagecoach(?:es)?|carts?)", "wagon", 1.6, 1),
    (r"barrels?", "barrel", 0.5, 3),
    (r"(?:wooden |supply |old )?crates?", "crate", 0.6, 3),
    (r"(?:hay ?bales?|bales? of hay|haystacks?)", "haybale", 0.8, 3),
    (r"(?:stone |old |wishing |village )?wells?", "well", 1.3, 1),
    (r"scarecrows?", "scarecrow", 0.9, 1),
    (r"flags?", "flag", 0.8, 2),
    (r"(?:research |canvas |camping |small |army )?tents?", "tent", 2.0, 2),
    (r"cannons?", "cannon", 1.1, 2),
    (r"water ?towers?", "watertower", 2.4, 1),
    (r"(?:crooked |old |mossy )?(?:tomb ?stones?|grave ?stones?|headstones?)", "tombstone", 0.6, 4),
    (r"(?:stone |iron |paper |street |old )?(?:lanterns?|lamp ?posts?|street ?lamps?)", "lantern", 0.6, 2),
    (r"hitching (?:posts?|rails?)", "hitchpost", 1.2, 1),
    (r"(?:market |fruit |merchant )?stalls?", "stall", 1.6, 2),
    (r"igloos?", "igloo", 2.6, 1),
    (r"(?:rusty |old |ship's |iron )?anchors?", "anchor", 0.8, 1),
    (r"(?:stone |marble |town |old )?fountains?", "fountain", 1.8, 1),
    (r"(?:satellite|radar|radio) dish(?:es)?", "dish", 1.6, 1),
    (r"(?:red )?torii(?: gates?)?", "torii", 2.6, 1),
    (r"(?:bronze |temple |old |great )?bells?", "bell", 1.2, 1),
    (r"traffic lights?", "trafficlight", 0.5, 2),
    (r"wind ?mills?", "windmill", 3.2, 1),
    (r"(?:tall |giant |saguaro )?cact(?:us|uses|i)", "cactus", 0.9, 3),
    (r"(?:wrecked |old |wooden |small |beached )?(?:rowboats?|row boats?|dinghy|dinghies|rowing boats?)", "rowboat", 1.8, 1),
    (r"(?:treasure |gold |golden |wooden )?chests?", "chest", 0.6, 1),
    (r"(?:sunken |wrecked |ghost |old )?(?:ships?|shipwrecks?|galleons?)", "ship", 8.0, 1),
    (r"(?:camp ?fires?|bonfires?)", "campfire", 0.7, 1),
    (r"(?:sign ?posts?|wooden signs?)", "sign", 0.6, 1),
    (r"(?:stone |marble |ancient |old |mossy |bronze )?statues?", "statue", 0.9, 2),
    (r"(?:burning |flaming |lit |standing |wall )?torch(?:es)?", "torch", 0.5, 3),
    (r"(?:blocks? of ice|ice blocks?)", "iceblock", 1.0, 3),
    (r"bus (?:stops?|shelters?)", "busstop", 1.9, 1),
    (r"(?:hanging |thick |tangled |jungle |green )?(?:vines|creepers|lianas)", "vines", 0.7, 2),
    (r"(?:rope|swaying|hanging|plank) bridges?", "ropebridge", 3.2, 1),
    (r"(?:foot)?bridges?", "footbridge", 2.4, 1),
    (r"banks?", "bank", 4.2, 1),
    (r"(?:blacksmith'?s |smith'?s )?anvils?", "anvil", 0.6, 1),
    # (2027-01-01) five more, and the fence the runtime already knew how to build
    (r"(?:wooden |picket |old |broken |low )?fences?", "fence", 1.35, 3),
    (r"(?:blossoming |pink |old |lone )?(?:cherry(?: blossom)? trees?|sakura(?: trees?)?)", "cherrytree", 1.7, 1),
    (r"(?:red |old |broken |parked )?(?:snowmobiles?|skidoos?)", "snowmobile", 1.4, 1),
    (r"(?:crashed |wrecked |broken |abandoned |old |dead )?(?:rovers?|moon bugg(?:y|ies))", "rover", 1.7, 1),
    (r"(?:kelp(?: forests?| fronds?)?|seaweed)", "kelp", 0.9, 3),
    (r"(?:giant |huge |great )?clams?", "clam", 1.0, 2),
]

# (2027-01-01) WHAT A ROOM IS SAID TO HOLD. "Inside there is a grandfather clock, a fireplace, a grand piano, a tall bookshelf,
# a candle and a portrait on the wall" built the manor's hall with a crate and two chairs in it: named things were stood
# beside a path out of doors and nowhere else. These nine the runtime builds in code; the plan stands them at the far end
# of the hall, which is the wall the hero faces on coming in, and which no door or stair is cut into.
_ROOM_THINGS = [
    (r"(?:grandfather |long-?case |tall |old |ticking )*clocks?(?! ?tower)", "gclock"),
    (r"(?:stone |great |roaring |lit )*(?:fire ?places?|hearths?)", "fireplace"),
    (r"(?:grand |old |upright |dusty |black )*pianos?", "piano"),
    (r"(?:tall |old |dusty )*(?:book ?shel(?:f|ves)|book ?cases?)", "bookcase"),
    (r"(?:candelabras?|candles|candle ?sticks)", "candelabra"),
    (r"(?:candle ?stick|candle)", "candlestand"),
    (r"(?:oil |old |family |gilt )*(?:portraits?|paintings?)", "portrait"),
    (r"(?:leather |old |worn |red )*arm ?chairs?", "armchair"),
    (r"suits? of armou?r", "armour"),
    (r"chandeliers?", "chandelier"),
]


def _room_things(prompt: str, spec, interior: dict, notes: list, inside: bool = True) -> None:
    import math
    rooms = interior.get("rooms") or []
    if not rooms or len(rooms[0]) < 4:
        return
    hw, hd = float(rooms[0][2]) / 2.0, float(rooms[0][3]) / 2.0
    if hw < 4.2 or hd < 6.0:
        return
    txt = " " + " ".join((prompt or "").lower().split()) + " "
    have = " ".join([str(o.label or "") for o in spec.objectives] + [str(e.name or "") for e in spec.entities if (e.behavior or "static") != "static"]).lower()
    got, two = {}, set()
    for rx, kind in _ROOM_THINGS:
        m = _fre.search(rf"\b(?:(two|2|a pair of|three|several)\s+)?({rx})\b", txt)
        if not m or kind in got or (kind == "candlestand" and "candelabra" in got):
            continue
        if _fre.search(rf"\b(?:{rx})\b", have):
            continue                                     # a goal or a character already is it
        got[kind] = m.group(2).strip()
        if m.group(1):
            two.add(kind)
        # the planner cast it as a thing standing somewhere (a library clock outside the walls): this one is it
        spec.entities = [e for e in spec.entities if not ((e.behavior or "static") == "static" and _fre.fullmatch(rf"(?:[a-z\-]+ ){{0,2}}(?:{rx})", " ".join(str(e.name or "").lower().split())))]
    if not got:
        return
    back = hd - 0.25                                     # the far wall's inner face
    slot = {
        "fireplace": (0.0, back - 0.3, math.pi, 1.5),
        "portrait": (0.0, back - (0.51 if "fireplace" in got else 0.01), math.pi, 0.0),
        "gclock": (-2.0, back - 0.19, math.pi, 0.8),
        "bookcase": (2.2, back - 0.2, math.pi, 1.1),
        "candlestand": (min(3.5, hw - 0.9), back - 0.6, math.pi, 0.7),
        "candelabra": (min(3.5, hw - 0.9), back - 0.6, math.pi, 0.7),
        "armour": (-min(3.5, hw - 1.0), back - 0.5, math.pi, 0.9),
        "armchair": (-1.5, back - 2.5, 0.5, 1.0),
        "piano": (hw * 0.42, back - 4.3, math.pi, 2.0),
        "chandelier": (0.0, hd * 0.3, 0.0, 0.0),
    }
    new = [["np_" + k, round(slot[k][0], 2), round(slot[k][1], 2), round(slot[k][2], 2)] for k in got]
    solid = [(slot[k][0], slot[k][1], slot[k][3]) for k in got if slot[k][3] > 0]
    if "armchair" in two:                                # a pair, either side of the fire
        new.append(["np_armchair", 1.5, round(back - 2.5, 2), -0.5]); solid.append((1.5, back - 2.5, 1.0))
    # what the plan scattered where these now stand gives way, and so does anything to be picked up
    interior["furniture"] = [f for f in (interior.get("furniture") or [])
                             if not any(math.hypot(float(f[1]) - x, float(f[2]) - z) < r + 0.9 for x, z, r in solid)] + new
    lvl = spec.world.level if isinstance(spec.world.level, dict) else {}
    for q in ((lvl.get("collect_points") or []) if inside else []):
        for _ in range(4):
            if isinstance(q, list) and len(q) >= 2 and any(math.hypot(float(q[0]) - x, float(q[1]) - z) < r + 0.7 for x, z, r in solid):
                q[1] = round(max(-hd + 1.5, float(q[1]) - 2.2), 2); q[0] = round(float(q[0]) * 0.6, 2)
    for k, w in got.items():
        notes.append(f"'{w}' from the description " + ("hangs in the hall" if k in ("portrait", "chandelier") else "stands in the hall"))


def _named_props(prompt: str, spec, notes: list) -> list:
    """PlacedItemSpec dicts for the things the description names and nothing in the plan yet shows."""
    import math
    from app.game_export import library as _lib
    lvl = spec.world.level if isinstance(spec.world.level, dict) else {}
    path = lvl.get("path") or []
    if len(path) < 2 or lvl.get("interior") or getattr(spec, "genre", "") == "factory":
        return []
    # (2027-01-02) A CITY OF STREETS TAKES THEM TOO: "traffic lights, a bus stop, a fountain" were all left out of a city
    # laid out on a street map, because nothing was placed there at all. They stand on the pavement: just past the kerb of
    # the road the way runs along, and never inside a building
    osm = lvl.get("osm") if isinstance(lvl.get("osm"), dict) else None
    if lvl.get("osm") and not osm:
        return []
    txt = " " + " ".join((prompt or "").lower().split()) + " "
    # (2027-01-02) A MARKET HAS STALLS: "a chef chases three chickens through a night market" ran through a dark wood with
    # nothing for sale in it. A market, a bazaar or a fair that names no stall of its own is given three, and lanterns by night
    if _fre.search(r"\b(?:night |street |village |town |christmas |farmers'? |flea |fish |spice )?(?:markets?|bazaars?|souks?|fairs?)\b", txt) and not _fre.search(r"\bstalls?\b|\bsuper ?markets?\b|\bstock market\b", txt):
        txt += " three market stalls " + ("and two lanterns " if _fre.search(r"\b(night|dusk|midnight|evening|dark)\b", txt) and not _fre.search(r"\blanterns?\b", txt) else "")
    have = " ".join([str(e.name or "") for e in spec.entities] + [str(o.label or "") for o in spec.objectives]
                    + [str(i.kind or "") + " " + str(i.name or "") for i in spec.world.placed_items]
                    + [str(spec.player.name or ""), str(spec.player.ride or "")]
                    + [str(n) for n in notes if _fre.search(r"stands at its door|built by the runtime|built in code", str(n).lower())]).lower()
    num = dict(_EDIT_NUM, a=1, an=1)
    found = []
    for rx, kind, rad0, plural_n in _NAMED_PROPS:
        m = _fre.search(rf"\b(?:(a|an|one|two|three|four|five|six|seven|eight|\d+|some|several|a row of|a pile of|a stack of)\s+)?(?:[a-z\-]+\s+)?({rx})\b", txt)
        if not m:
            continue
        word = m.group(2)
        head = _singular(word.split()[-1])
        # (2027-01-02) a bridge that crosses something, or that the game is about, is the world's own; the one built
        # here is a thing standing among the others. And a bank is a frontier town's, not a river's
        if kind in ("footbridge", "ropebridge") and (osm or "ropebridge" in [f[1] for f in found] or _fre.search(
                r"\b(gorges?|chasms?|ravines?|canyons?|abyss\w*|crevasses?|tree ?houses?|tree ?tops?|canopy|drawbridges?|moats?|rivers?|streams?|creeks?|canals?|harbou?rs?|railway|train|highway|city|ship)\b"
                r"|\b(?:on|upon|across|over|cross(?:es|ing)?|repairs?|mends?|builds?|defends?|holds?)\s+(?:a|an|the|\w+)\s+(?:[a-z-]+\s+){0,2}(?:foot)?bridges?\b", txt)):
            continue
        if kind == "bank" and (osm or not _fre.search(r"\b(western|frontier|wild west|old west|saloon|sheriff|cowboys?|outlaws?|bandits?|gunslingers?|prairie|dusty town)\b", txt)
                               or _fre.search(r"\b(?:river|snow|fog|sand|mud|grassy|far|near|west|east|north|south|left|right) ?banks?\b|\bbanks? of\b", txt)):
            continue
        # a torch in the hand is the hero's, not a thing standing in the world
        if kind == "torch" and _fre.search(r"\b(?:carr(?:y|ies|ying)|holds?|holding|wields?|lights?|with|by|his|her|their)\s+(?:(?:a|an|the|his|her|their)\s+)?(?:[a-z\-]+\s+)?torch", txt) \
                and not _fre.search(r"\btorches\b", txt):
            continue
        if _fre.search(rf"\b(?:{rx})\b", have):
            continue                                     # a goal, a character, the hero's own ride, or the setting already raised it
        if _fre.search(rf"\b(?:in|on|aboard|drives?|rides?|sails?|pilots?|steers?|rows?)\s+(?:a|an|the|his|her|their)\s+(?:[a-z\-]+\s+)?{rx}\b", txt) and kind in ("wagon", "rowboat", "ship", "snowmobile", "rover"):
            continue                                     # the hero's vehicle, not a thing standing in the world
        q = m.group(1)
        n = int(q) if q and q.isdigit() else num.get(q or "", None)
        if n is None:
            n = plural_n if (word.endswith("s") and not word.endswith(("us", "ss"))) or word.startswith("blocks ") or q or kind in ("kelp", "fence") else 1
        if kind == "fence":                              # "a wooden fence" is a run of it, not one panel
            n = max(n, 3)
        asset, h = "", 0.0
        if kind == "ship":                               # the one model of the library that was looked at and stands right
            asset, h = _lib.resolve(kind) or "", 7.0
            if not asset:
                continue
        found.append((m.start(), kind, word, h, max(1, min(4, n)), asset, rad0))
    if not found:
        return []
    found.sort()
    # the path out of the start as distance -> point and heading
    segs, tot = [], 0.0
    for a_, b_ in zip(path, path[1:]):
        d = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
        if d > 0.01:
            segs.append((tot, d, a_, b_)); tot += d
    if not segs:
        return []

    def at(sd):
        sd = max(0.0, min(tot - 0.01, sd))
        for t0, d, a_, b_ in segs:
            if sd <= t0 + d:
                f = (sd - t0) / d
                return a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f, (b_[0] - a_[0]) / d, (b_[1] - a_[1]) / d
        t0, d, a_, b_ = segs[-1]
        return b_[0], b_[1], (b_[0] - a_[0]) / d, (b_[1] - a_[1]) / d
    hs, gn, gs = lvl.get("heights") or [], int(lvl.get("grid_n") or 0), float(lvl.get("size_m") or spec.world.size_m or 200.0)

    def ground(x, z):
        if not hs or gn < 2 or len(hs) < gn * gn:
            return None
        j = max(0, min(gn - 1, round((x / gs + 0.5) * (gn - 1)))); i = max(0, min(gn - 1, round((z / gs + 0.5) * (gn - 1))))
        return float(hs[i * gn + j])
    wl = spec.world.water_level
    dry_only = wl is not None and spec.player.mode != "swim"
    half = float(lvl.get("corridor_m") or 5.5) / 2.0
    taken = [(i.x, i.z, 1.6) for i in spec.world.placed_items] + [(0.0, 0.0, 3.0)]
    for q_ in (lvl.get("collect_points") or []):
        if isinstance(q_, (list, tuple)) and len(q_) >= 2:
            taken.append((float(q_[0]), float(q_[1]), 2.0))
    out, sd, side = [], 9.0, 1
    town = bool(_fre.search(r"\b(street|town|village|market|plaza|district)\b", " ".join(str(x) for x in notes).lower()))
    for _, kind, word, h, n, asset, rad in found[:12]:
        placed = 0
        for attempt in range(36 if (dry_only or osm) else 8):
            px, pz, dx, dz = at(sd)
            off = max(1.6 + rad * 0.5, half - 0.4 - rad * 0.3) if town else half + 1.6 + rad
            if osm:
                rw, rb = 9.0, 1e9
                for r_ in (osm.get("roads") or []):
                    rp = r_.get("pts") or []
                    for a_, b_ in zip(rp, rp[1:]):
                        ex, ez = b_[0] - a_[0], b_[1] - a_[1]; el = ex * ex + ez * ez or 1e-9
                        t_ = max(0.0, min(1.0, ((px - a_[0]) * ex + (pz - a_[1]) * ez) / el))
                        dd = math.hypot(px - a_[0] - ex * t_, pz - a_[1] - ez * t_)
                        if dd < rb:
                            rb, rw = dd, float(r_.get("w") or 9.0)
                off = rw / 2.0 + 0.55 + min(rad, 1.0) * 0.6
            cx, cz = px - dz * off * side, pz + dx * off * side
            g = ground(cx, cz)
            # (2026-12-31) THE BEACH THE PATH CROSSES IS DRY: on an archipelago the path is levelled at the waterline's own
            # height, so every spot beside it read as wet and a chest, a campfire, a cannon and the crates were all left
            # out. Ground no lower than the path beside it is as dry as the path is
            gp = ground(px, pz)
            in_bld = False
            if osm:
                for b_ in (osm.get("buildings") or []):
                    bp = b_.get("pts") or []
                    if bp and min(q[0] for q in bp) - 0.3 - rad * 0.5 < cx < max(q[0] for q in bp) + 0.3 + rad * 0.5 and min(q[1] for q in bp) - 0.3 - rad * 0.5 < cz < max(q[1] for q in bp) + 0.3 + rad * 0.5:
                        in_bld = True; break
                # not in the mouth of a crossing: another road within its own half-width of the spot
                for r_ in (osm.get("roads") or []):
                    rp = r_.get("pts") or []
                    for a_, b_ in zip(rp, rp[1:]):
                        ex, ez = b_[0] - a_[0], b_[1] - a_[1]; el = ex * ex + ez * ez or 1e-9
                        t_ = max(0.0, min(1.0, ((cx - a_[0]) * ex + (cz - a_[1]) * ez) / el))
                        if math.hypot(cx - a_[0] - ex * t_, cz - a_[1] - ez * t_) < float(r_.get("w") or 9.0) / 2.0 + 0.2:
                            in_bld = True
            # (2027-01-02) a block of ice stands on a frozen lake as well as beside it
            ok = not in_bld and not (dry_only and kind != "iceblock" and g is not None and g < float(wl) + 0.25 and not (gp is not None and g >= gp - 0.02 and g >= float(wl) - 0.02)) and all(math.hypot(cx - tx, cz - tz) > rad + tr for tx, tz, tr in taken)
            if ok:
                for k in range(n):
                    kx = cx + dx * (k - (n - 1) / 2.0) * rad * 1.5 - dz * side * (0.5 if k % 2 else 0.0)
                    kz = cz + dz * (k - (n - 1) / 2.0) * rad * 1.5 + dx * side * (0.5 if k % 2 else 0.0)
                    yaw = (math.degrees(math.atan2(-dz * side, dx * side)) + (k * 37 % 50) - 25) % 360
                    if kind in ("bank", "footbridge", "ropebridge"):
                        yaw = (math.degrees(math.atan2(-dz * side, dx * side)) + (180 if kind == "bank" else 0)) % 360
                    if kind == "fence":                  # a fence is one run of rails, end to end along the way
                        kx = cx + dx * (k - (n - 1) / 2.0) * 2.0
                        kz = cz + dz * (k - (n - 1) / 2.0) * 2.0
                        yaw = math.degrees(math.atan2(-dz, dx)) % 360
                    it = {"kind": kind, "name": word if n == 1 or word.endswith(("us", "ss")) else " ".join(word.split()[:-1] + [_singular(word.split()[-1])]), "x": round(kx, 2), "z": round(kz, 2),
                          "yaw_deg": round(yaw, 1), "height_m": h, "asset": asset, "collide": True}
                    out.append(it); taken.append((kx, kz, rad)); placed += 1
                side = -side; sd += 5.0 + rad
                break
            side = -side
            if attempt % 2:
                sd += 4.0
        if placed:
            notes.append(f"'{word}' from the description stands beside the path" + (f" ({placed})" if placed > 1 else ""))
        else:
            notes.append(f"'{word}' from the description was left out: no dry, clear ground beside the path")
    return out


def _direct_edit(base_spec: dict, prompt: str, at_target, at_x, at_z, notes: list):
    """The edited plan as a dict, or None when the words are not one of the edits read here."""
    import copy as _copy
    txt = " ".join((prompt or "").strip().strip(".!").lower().split())
    txt = _fre.sub(r"^(please|can you|could you|now)\s+", "", txt)
    if not txt or len(txt.split()) > 14:
        return None
    cur = _copy.deepcopy(base_spec)
    world = cur.setdefault("world", {})
    items = world.get("placed_items") or []
    ents = cur.get("entities") or []
    player = cur.setdefault("player", {})
    tgt = (at_target or "").strip().lower()

    def sing(t):
        ws = t.split()
        return " ".join(ws[:-1] + [_singular(ws[-1])]) if ws else ""

    def find(subject):
        """('player', player) | ('entity', e) | ('placed', [items]) | None"""
        sj = sing(_fre.sub(r"^(the|my|this|that|a|an)\s+", "", subject.strip()))
        if sj in ("it", "this", "that", "this one", "that one", "him", "her", "them", "thi"):
            sj = sing(tgt) if tgt and tgt != "ground" else ""
            if not sj and at_x is not None and at_z is not None and items:
                near = min(items, key=lambda i: (i.get("x", 0) - at_x) ** 2 + (i.get("z", 0) - at_z) ** 2)
                if (near.get("x", 0) - at_x) ** 2 + (near.get("z", 0) - at_z) ** 2 < 9.0:
                    sj = sing(str(near.get("kind") or ""))
        if not sj:
            return None
        if sj in ("player", "hero", "me", "myself", "character", "main character") or sj == sing(str(player.get("name") or "").lower()):
            return ("player", player)
        for e in ents:
            if sing(str(e.get("name") or "").lower()) == sj:
                return ("entity", e)
        got = [i for i in items if sj in (sing(str(i.get("kind") or "").lower()), sing(str(i.get("name") or "").lower()))]
        if got:
            return ("placed", got)
        for e in ents:                                   # "the wolf" for "grey wolf"
            if sj in sing(str(e.get("name") or "").lower()).split():
                return ("entity", e)
        return None

    # 1. a recolour
    cols = "|".join(sorted(_EDIT_COLOURS, key=len, reverse=True))
    m = _fre.match(rf"^(?:paint|colou?r|dye|tint|make|turn|change|recolou?r)\s+(.+?)\s+(?:to\s+|into\s+)?(?:a\s+)?(?:(bright|dark|light|deep|pale)\s+)?({cols})(?:\s+colou?red)?$", txt)
    if m:
        subj, shade, cname = m.group(1), m.group(2), m.group(3)
        owner, part = subj, None
        pm = _fre.match(r"^(.+?)(?:'s|’s|s')\s+(.+)$", subj) or None
        if pm:
            owner, part = pm.group(1), pm.group(2)
        else:
            pm = _fre.match(r"^(?:the\s+)?(.+?)\s+(?:of|on)\s+(.+)$", subj)
            if pm:
                owner, part = pm.group(2), pm.group(1)
        mode = None
        if part is not None:
            pw = part.split()[-1]
            mode = "grey" if pw in _EDIT_GREY_PARTS else "glow" if pw in _EDIT_GLOW_PARTS else "?"
        hit = find(owner)
        if hit is None and part is None:                 # "the armour" alone is the hero's; "the flames" every fire's
            bare = _fre.sub(r"^(the|my|this|that)\s+", "", subj).split()[-1]
            if bare in _EDIT_GREY_PARTS:
                hit, mode = ("player", player), "grey"
            elif bare in _EDIT_GLOW_PARTS:
                fires = [i for i in items if str(i.get("kind") or "").lower() in ("campfire", "beacon", "torch", "lamp", "lantern")]
                if fires:
                    hit, mode = ("placed", fires), "glow"
        if hit is None or mode == "?":
            return None                                  # a cloak or a hat has no colour of its own yet
        hexv = _EDIT_COLOURS[cname]
        if shade:
            r, g, b = (int(hexv[i:i + 2], 16) for i in (1, 3, 5))
            if shade in ("dark", "deep"):
                r, g, b = (int(v * 0.6) for v in (r, g, b))
            elif shade in ("light", "pale"):
                r, g, b = (int(v + (255 - v) * 0.45) for v in (r, g, b))
            hexv = "#%02x%02x%02x" % (r, g, b)
        name = (shade + " " if shade else "") + cname
        for t in (hit[1] if hit[0] == "placed" else [hit[1]]):
            t["tint"], t["tint_name"], t["tint_part"] = hexv, name, mode
        what = str(hit[1][0].get("kind")) if hit[0] == "placed" else str(hit[1].get("name"))
        notes.append(f"'{what}' recoloured {name}" + (" (its metal)" if mode == "grey" else " (its glow)" if mode == "glow" else ""))
        return cur

    # 2. the grass
    if "grass" in txt and len(txt.split()) <= 9:
        if _fre.search(r"\b(remove|delete|clear|no|without|get rid of|take away|turn off|hide|lose|cut)\b.*\bgrass\b", txt):
            world["grass"] = world["grass_user"] = False
            notes.append("grass off")
            return cur
        if _fre.search(r"\b(add|bring back|turn on|restore|grow|put back)\b.*\bgrass\b", txt):
            world["grass"] = world["grass_user"] = True
            notes.append("grass on")
            return cur

    # 3. a swap of the clicked or the named character
    m = _fre.match(r"^(?:replace|swap|change|turn)\s+(.+?)\s+(?:with|for|into|to)\s+(?:an?\s+|the\s+|some\s+)?(.+)$", txt)
    if m and len(m.group(2).split()) <= 3 and m.group(2).split()[-1] not in _EDIT_COLOURS:
        hit = find(m.group(1))
        if hit and hit[0] in ("player", "entity"):
            t = hit[1]
            old, new_raw = str(t.get("name") or "").lower(), m.group(2).strip()
            new = sing(new_raw)
            t["name"], t["asset"] = new, ""
            for k in ("tint", "tint_name", "tint_part"):
                t.pop(k, None)
            for o in cur.get("objectives") or []:
                if sing(str(o.get("label") or "").lower()) == sing(old):
                    o["label"] = new_raw if (new_raw != new and int(o.get("count") or 1) > 1) else (new + "s" if int(o.get("count") or 1) > 1 and not new.endswith("s") else new)
                    o["asset"] = None
            for k in ("title", "intro", "win_text"):
                if isinstance(cur.get(k), str) and old:
                    cur[k] = _fre.sub(rf"\b{_fre.escape(old)}(s?)\b", lambda mm: (new.capitalize() if mm.group(0)[0].isupper() else new) + mm.group(1), cur[k], flags=_fre.IGNORECASE)
            notes.append(f"'{old}' is now '{new}'")
            return cur

    # 4. a cast member added, at the clicked spot when there is one
    m = _fre.match(r"^(?:add|spawn|put|place|drop|summon)\s+(?:(a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|\d+)\s+)?(?:more\s+)?"
                   r"(?:(hostile|enemy|angry|wild|friendly|tame)\s+)?([a-z][a-z\- ]*?)"
                   r"(?:\s+as\s+(?:an?\s+)?(enemy|enemies|hostiles?|foes?|friends?|allies|ally|pets?|companions?))?"
                   r"(?:\s+(?:right\s+)?(?:here|there|at this spot|at that spot|on this spot|where i clicked))?$", txt)
    if m and m.group(3) and len(m.group(3).split()) <= 2:
        n_w, adj, noun_raw, role = m.group(1), m.group(2), m.group(3).strip(), m.group(4)
        noun = sing(noun_raw)
        n = _EDIT_NUM.get(n_w, None) if n_w and not n_w.isdigit() else (int(n_w) if n_w else None)
        if n is None:
            n = 2 if noun != noun_raw else 1
        head = noun.split()[-1]
        living = bool(role or adj) or head in _EDIT_FOES or _fre.fullmatch(
            r"deer|fox|horse|dog|cat|bird|boar|villager|npc|soldier|knight|guard|sheep|cow|chicken|pig|rabbit|goat|duck|farmer|merchant|child|wizard|witch", head)
        if living and head not in _EDIT_PROPS and noun not in ("enemy",):
            foe = bool(role and _fre.match(r"enem|hostile|foe", role)) or adj in ("hostile", "enemy", "angry", "wild") or (
                head in _EDIT_FOES and not (role or adj in ("friendly", "tame")))
            pal = bool(role and _fre.match(r"friend|all|pet|companion", role))
            e = {"name": noun, "behavior": "hostile" if foe else "follow" if pal else "wander", "count": max(1, min(24, n)),
                 "speed": 2.4 if foe else 1.5, "hp": 3}
            try:
                from app.game_export import library as _lib
                e["height_m"] = max(0.15, min(10.0, float(_lib.default_height(noun) or 1.0)))
            except Exception:
                pass
            if at_x is not None and at_z is not None:
                e["at"] = [round(float(at_x), 2), round(float(at_z), 2)]
            cur.setdefault("entities", []).append(e)
            notes.append(f"added {e['count']} × '{noun}' ({e['behavior']})" + (" where you clicked" if e.get("at") else ""))
            return cur

    # 5. a character or a placed thing taken out (not one a goal still counts on: that is the planner's to rework)
    m = _fre.match(r"^(?:remove|delete|get rid of|take away|take out|erase)\s+(?:all\s+(?:of\s+)?)?(.+)$", txt)
    if m and len(m.group(1).split()) <= 3:
        hit = find(m.group(1))
        if hit and hit[0] == "entity":
            nm_ = sing(str(hit[1].get("name") or "").lower())
            if not any(sing(str(o.get("label") or "").lower()) == nm_ for o in cur.get("objectives") or []):
                cur["entities"] = [e for e in ents if e is not hit[1]]
                notes.append(f"'{nm_}' removed")
                return cur
        elif hit and hit[0] == "placed":
            gone = {id(i) for i in hit[1]}
            world["placed_items"] = [i for i in items if id(i) not in gone]
            notes.append(f"{len(gone)} × '{hit[1][0].get('kind')}' removed")
            return cur
    return None



def _sentence_goals(p: str) -> list:
    """(2026-10-25) What a sentence asks the hero to do, when the planner wrote no step at all.
    Round 11 came back with four games of nothing to do: "a fox stealing eggs from a henhouse",
    "a hot air balloon pilot landing in a field of poppies", "an otter family floating down a
    kelp forest river", "a night train conductor walking along the carriages". The verbs say it.
    Returns [(kind, label, count)]."""
    p = (p or "").lower()
    out = []
    _wn = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twenty": 20}
    # taking things: steal, raid, pinch, snatch, loot, harvest, photograph
    m = _fre.search(r"\b(?:steal(?:s|ing)?|stole|raid(?:s|ing)?|pinch(?:es|ing)?|snatch(?:es|ing)?|loot(?:s|ing)?|nab(?:s|bing)?|swip(?:es|ing)|"
                    r"harvest(?:s|ing)?|pick(?:s|ing)?|catch(?:es|ing)?|photograph(?:s|ing)?|snap(?:s|ping)?|film(?:s|ing)?)\s+"
                    r"(?:(\d+|two|three|four|five|six|seven|eight|nine|ten|twenty)\s+)?(?:the\s+|some\s+|all\s+the\s+|a\s+few\s+)?((?:sea |wild |golden |fresh )?[a-z]+s)\b", p)
    if m and m.group(2) not in ("things", "lots", "pictures", "photos", "shots"):
        n = m.group(1)
        c = (int(n) if n and n.isdigit() else _wn.get(n or "", 0)) or 6
        out.append(("collect", m.group(2), max(1, min(c, 20))))
    # arriving: landing in or on, docking at, floating or drifting down to the end of something
    m = _fre.search(r"\b(?:land(?:s|ing)?|touch(?:es|ing)? down|set(?:s|ting)? down|dock(?:s|ing)?|moor(?:s|ing)?|arriv(?:es|ing))\s+(?:in|on|at|into|onto|beside)\s+"
                    r"(?:a|an|the)\s+([a-z]+\s+of\s+[a-z]+|(?:(?:tall|big|small|old|wide|green|open|grassy|quiet|little|great|high|far|lone|frozen|sandy|wild)\s+)?[a-z]+)", p)
    if m:
        lab = m.group(1)
        mo = _fre.match(r"([a-z]+) of ([a-z]+)", lab)
        if mo:                                            # "field of poppies" -> "the poppy field"
            lab = _singular(mo.group(2)) + " " + mo.group(1)
        out.append(("reach", "the " + lab, 1))
    m = _fre.search(r"\b(?:float(?:s|ing)?|drift(?:s|ing)?|paddl(?:es|ing)|sail(?:s|ing)?|row(?:s|ing)?|swim(?:s|ming)?|rafting|raft(?:s|ing)?)\s+(?:down|along|across)\s+"
                    r"(?:a|an|the)\s+(?:[a-z]+\s+){0,3}?(rivers?|streams?|creeks?|canals?|lakes?|bays?|lagoons?|estuar(?:y|ies))\b", p)
    if m and not any(k == "reach" for k, _, _ in out):
        out.append(("reach", "the end of the " + _singular(m.group(1)), 1))
    # (2026-10-26) a gondolier rows the canal to its end; a skater crosses the ice to the far bank
    if not any(k == "reach" for k, _, _ in out) and _fre.search(r"\bgondol(?:a|as|ier|iers)\b", p):
        out.append(("reach", "the end of the canal", 1))
    m = _fre.search(r"\b(?:skat(?:es|ing)?|glid(?:es|ing))\s+(?:across|over|along|down|on)\s+(?:a|an|the)\s+(?:[a-z]+\s+){0,2}?(ponds?|lakes?|rinks?|canals?|rivers?|ice)\b", p)
    if m and not any(k == "reach" for k, _, _ in out):
        out.append(("reach", "the far side of the " + _singular(m.group(1)), 1))
    # along a train: to the engine at its head
    if not any(k == "reach" for k, _, _ in out) and _fre.search(r"\b(train|carriages?|wagons?|coaches|locomotive|railway|railroad)\b", p) \
            and _fre.search(r"\b(walk(?:s|ing)?|mov(?:es|ing)|mak(?:es|ing) (?:his|her|their) way|mak(?:es|ing) rounds?|checks?|checking)\b", p):
        out.append(("reach", "the locomotive", 1))
    # a street musician plays for the passers-by (the runtime's BUSK pitches round the square)
    if not out and _fre.search(r"\b(busk\w*|street (?:musician|performer|violinist|guitarist|singer)s?|(?:playing|plays|play) (?:the |a |an |his |her |their )?"
                               r"(?:violin|fiddle|guitar|accordion|saxophone|sax|cello|flute|harp|trumpet|banjo|harmonica|bagpipes|ukulele|clarinet)\b)", p) \
            and _fre.search(r"\b(squares?|streets?|plazas?|piazzas?|markets?|stations?|bridges?|corners?|parks?|alleys?|sidewalks?|pavements?|town|city|old town)\b", p):
        out.append(("repair", "crowds", 3))
    # ringing, lighting, opening, reaching: the thing is the place the walk ends
    m = _fre.search(r"\b(?:ring(?:s|ing)?|light(?:s|ing)?|open(?:s|ing)?|reach(?:es|ing)?|climb(?:s|ing)?(?:\s+to)?)\s+(?:the\s+|a\s+)(?:great\s+|old\s+|top\s+of\s+the\s+)?([a-z]+)\b", p)
    if m and not any(k == "reach" for k, _, _ in out) and m.group(1) not in ("way", "end", "day", "night"):
        out.append(("reach", "the " + m.group(1), 1))
    return out


def classify_hot_edit(prompt: str) -> dict | None:
    """HOT EDITS (2026-08-05, the studio unlock): an edit that only moves
    runtime dials should never rebuild the world. Rebuilding two minutes to
    change one number is what makes iteration — and therefore quality —
    not happen. Returns a patch the running game applies in a frame, or
    None when the edit needs real geometry (COLD: new terrain, new cast,
    new city, weather, time of day).

    Deterministic on purpose: the LLM is not consulted, so a hot edit can
    never silently re-roll the world the user already approved."""
    import re as _re
    p = (prompt or "").lower().strip()
    if not p:
        return None
    # any word implying new geometry/content forces the cold path
    if _re.search(r"\b(add|place|put|spawn|remove|delete|build|make it a|"
                  r"turn it into|new |another |city|forest|desert|island|"
                  r"night|day|dusk|dawn|sunset|rain|snow|storm|weather|"
                  r"terrain|mountain|river|road|building|house|tree)\b", p):
        return None
    patch: dict = {}

    def _num(default=None):
        m = _re.search(r"(\d+(?:\.\d+)?)", p)
        return float(m.group(1)) if m else default

    # MISREADS FIXED (2026-10-02): "up"/"down" matched "pick up" and "slow
    # down"; "set ... to N" ignored N for speeds and enemy health and scaled
    # by 0.72 instead; "stronger"/"weaker" enemies changed their SPEED. The
    # direction words are now "turn up"/"turn down" style phrases, a stated
    # number is used as the value wherever one is given, and strength words
    # mean health.
    more = bool(_re.search(r"\b(more|faster|quicker|higher|increase|raise|boost|"
                           r"(turn|crank|bump) (it )?up|stronger|brighter|tougher|"
                           r"thicker|heavier|denser|harder|bigger)\b", p))
    less = bool(_re.search(r"\b(less|fewer|slower|slow down|lower|decrease|reduce|"
                           r"(turn|tone) (it )?down|weaker|darker|easier|thinner|"
                           r"lighter|clearer|softer|smaller)\b", p))
    _set = bool(_re.search(r"\b(set|make)\b.*\b(to|=|at)\s*\d", p)) or bool(_re.search(r"\bset\b", p))
    if not (more or less or _set):
        return None
    if more and less:
        return None              # "faster but weaker" is two edits; the planner reads it whole
    k = 1.35 if more else 0.72
    _given = _num(None) if _set else None

    if _re.search(r"\b(fog|haze|mist)\b", p):
        patch["fog_density"] = round(_num(6.0) if _re.search(r"\bset\b", p)
                                     else 6.0 * k, 2)
    if _re.search(r"\b(sun|light|lighting|bright)\b", p):
        patch["sun_intensity"] = round(2.2 * k, 2)
    if _re.search(r"\b(exposure|contrast|dark|bright)\b", p) and "sun" not in p:
        patch["exposure"] = round(1.0 * k, 2)
    if _re.search(r"\b(enemy|enemies|wolves|wolf|hostiles?|guards?|rivals?|monsters?|zombies?)\b", p):
        if _re.search(r"\b(hp|health|tough\w*|strong\w*|weak\w*|harder|easier|durable)\b", p):
            patch["enemy_hp"] = int(max(1, round(_given if _given is not None else 3 * k)))
        elif _re.search(r"\b(speed|fast\w*|slow\w*|quick\w*)\b", p):
            patch["enemy_speed"] = round(_given if _given is not None else 2.6 * k, 2)
    elif _re.search(r"\b(hp|health|lives|tough)\b", p):
        patch["player_hp"] = int(max(1, round(_num(5) if _re.search(r"\bset\b", p)
                                              else 5 * k)))
    elif _re.search(r"\b(speed|run\w*|walk\w*|mov\w*|fast\w*|slow\w*|quick\w*)\b", p):
        if _given is not None:
            # a number given is the walking speed; the run keeps its ratio
            patch["walk_speed"] = round(_given, 2)
            patch["run_speed"] = round(_given * 2.5, 2)
        else:
            patch["walk_speed"] = round(2.0 * k, 2)
            patch["run_speed"] = round(5.0 * k, 2)
    return patch or None


_GEN_POOL = None


def _free_vram_for_play(job: dict | None = None) -> None:
    """THE GAME GETS THE GPU (2026-10-20). The planner and the build's own vision
    checks leave a model parked in video memory for minutes after a build (gemma3,
    8 GB of a 16 GB card), and the game opened right after it starved: the
    benchmark measured worlds at 1-2 fps that run at 60. Once the game is built,
    every resident model is evicted; the next prompt reloads one in seconds."""
    try:
        import requests as _rq
        for _m in _rq.get("http://localhost:11434/api/ps", timeout=3).json().get("models", []):
            _rq.post("http://localhost:11434/api/generate", json={"model": _m["name"], "keep_alive": 0}, timeout=5)
            if job is not None:
                job.setdefault("notes", []).append(f"freed the GPU for play: unloaded {_m['name']}")
    except Exception:  # noqa: BLE001 - no Ollama, nothing to free
        pass


def _gen_eta() -> str:
    """How long a first-time generation takes on this machine, for the stage
    line. Three of the four stage lines said "slow without a GPU" whatever the
    machine had; this is the one the hero's line already used."""
    try:
        from app.game_export.generate import gpu_available
        return "~6 min on your GPU" if gpu_available() else "~25-30 min on CPU"
    except Exception:
        return "a few minutes"


def _ensure_asset_limited(kind: str, secs: float, verbose: bool = False) -> bool:
    """GENERATION HAS A CLOCK (2026-09-23). A hero the library lacked once went
    to image-to-3D generation and hung a build for an hour. The generation
    runs on its own thread; the build waits `secs`, then carries on with the
    stand-in. The thread finishes in the background and registers the asset
    in the library, so the next build of that noun gets the real thing."""
    global _GEN_POOL
    import concurrent.futures as _cf
    from app.game_export.generate import ensure_asset
    if _GEN_POOL is None:
        _GEN_POOL = _cf.ThreadPoolExecutor(max_workers=1, thread_name_prefix="assetgen")

    def _generate_then_let_go():
        # (2026-09-30) the server kept SDXL and the judge resident after a
        # generation, 15.6 GB of a 30 GB machine, and the next build's planner
        # and TRELLIS.2 could not load beside it; the memory goes back when the
        # generation ends, whichever way it ends
        try:
            return ensure_asset(kind, None, 45000, verbose)
        finally:
            try:
                from app.asset_gen.reference import unload_reference_pipeline
                unload_reference_pipeline()
            except Exception:
                pass
    fut = _GEN_POOL.submit(_generate_then_let_go)
    try:
        fut.result(timeout=secs)
        return True
    except _cf.TimeoutError:
        return False


def _infer_car_params(prompt: str, cast: str) -> dict | None:
    """Parametric-car params from the user's words (2026-08-04). Research
    verdict: cars are hard-surface parametric objects — image-to-3D melts
    rooflines and smears wheels on every single one. Built-in-code cars are
    crisp by construction; the prompt picks class + paint."""
    import re as _re
    t = (prompt + " " + (cast or "")).lower()
    if not _re.search(r"\b(car|truck|van|taxi|cab|suv|jeep|sedan|coupe|"
                      r"pickup|lorry|ferrari|lamborghini|porsche|mustang|"
                      r"corvette|f150|f-150|racer|racecar|race car)\b", t):
        return None
    if _re.search(r"\b(truck|pickup|f150|f-150|lorry)\b", t):
        cls = "truck"
    elif _re.search(r"\b(van|minivan|bus)\b", t):
        cls = "van"
    elif _re.search(r"\b(suv|jeep|4x4|crossover)\b", t):
        cls = "suv"
    elif _re.search(r"\b(taxi|cab)\b", t):
        cls = "taxi"
    elif _re.search(r"\b(sports?|ferrari|lamborghini|porsche|mustang|"
                    r"corvette|coupe|racer|racecar|race car|supercar)\b", t):
        cls = "sports"
    else:
        cls = "sedan"
    p = dict(_CAR_CLASSES[cls])
    paint = 0xf2c200 if cls == "taxi" else _CAR_CLASSES and 0xb5202a
    for name, hexv in _CAR_PAINT.items():
        if _re.search(rf"\b{name}\b", t):
            paint = hexv
            break
    p["paint"] = paint
    p["_class"] = cls
    return p


def _infer_vfx(prompt: str, hero: str = "") -> str | None:
    """Ability-VFX element from the game's THEME. Two-gate design: the text
    must signal a magical/elemental concept (bender, mage, dragon, wraith…)
    AND name an element. Word-boundary regexes kill false positives —
    'fireflies' must never set a fox on fire."""
    import re as _re
    p = prompt.lower()

    def has(w: str) -> bool:
        return _re.search(rf"\b{w}", p) is not None

    magical = any(has(w) for w in (
        "bender", "bending", "mage", "wizard", "sorcer", "witch", "warlock",
        "elemental", "magic", "summon", "avatar", "spell", "druid",
        "necromancer", "enchant", "mystic", "shaman"))
    # THE CREATURE HAS TO BE THE HERO (2026-10-07): "a knight climbs the
    # dragon's castle" set the knight ablaze with orbiting fire, because a
    # dragon was in the sentence; a ghost hunter would have worn shadow. A
    # creature word only lends its element to a hero who is that creature.
    _h = ((hero or "").lower().split() or [""])[-1]     # the head noun: a ghost hunter is a hunter
    creature = any(has(w) for w in (
        "dragon", "phoenix", "wraith", "golem", "demon", "spirit", "ghost",
        "genie", "djinn", "yeti")) and (not _h or any(w in _h for w in (
        "dragon", "phoenix", "wraith", "golem", "demon", "spirit", "ghost",
        "genie", "djinn", "yeti")))
    if not (magical or creature):
        return None
    if any(has(w) for w in ("water", "tide", "wave", "aqua", "ocean")):
        return "water"
    if _re.search(r"\bfire(?!fl)", p) or any(has(w) for w in
            ("flame", "ember", "lava", "inferno", "phoenix")):
        return "fire"
    if any(has(w) for w in ("frost", "ice ", "icy", "snow", "blizzard", "glacier", "yeti")):
        return "frost"
    if any(has(w) for w in ("lightning", "thunder", "electric", "storm")):
        return "electric"
    if any(has(w) for w in ("shadow", "dark", "void", "necromancer", "wraith", "ghost", "demon")):
        return "shadow"
    if any(has(w) for w in ("nature", "druid", "forest spirit", "vine", "leaf", "bloom")):
        return "nature"
    if _re.search(r"\bwind\b", p) or any(has(w) for w in
            ("air bend", "airbend", "gale", "tempest", "sky spirit")):
        return "wind"
    if magical:
        return "arcane"        # a wizard with no named element still glows
    return "fire" if (has("dragon") and (not _h or "dragon" in _h)) else None


def _run_job(job_id: int, req: GameExportRequest) -> None:
    job = _jobs[job_id]
    row_id = _record_start(req.prompt)     # metrics: live row in the pipeline bar

    def stage(s: str) -> None:
        job["stage"] = s
        job["updated_at"] = time.time()

    try:
        from app.game_export import library
        from app.game_export.extractor import extract_game_spec
        from app.game_export.dressing import game_scatter
        from app.game_export.spec import ScatterSpec
        from app.game_export.verify_game import verify_dist
        from app.game_export.web_exporter import export_web_game

        # R-ITER: a base_job_id means EDIT that game — patch its saved spec
        # with the change request instead of extracting from scratch. Same
        # seed = same world; cached assets = the edit lands in seconds.
        base_spec = None
        if req.base_job_id is not None:
            import json as _json
            base_spec = (_jobs.get(req.base_job_id) or {}).get("spec_resolved")
            if base_spec is None:
                p = GAME_JOBS_DIR / f"job_{req.base_job_id}" / "spec_full.json"
                if p.exists():
                    base_spec = _json.loads(p.read_text(encoding="utf-8"))
            if base_spec is None:
                raise RuntimeError(
                    f"game #{req.base_job_id} has no saved spec to edit. Rebuild it once first")

        if base_spec is not None:
            stage("applying your edit")
            from app.game_export.spec import spec_from_dict as _sfd
            spec = None
            # RULE CHIP toggle (Phase 44): fully deterministic — flip one rule
            # on one placed item, re-export. No LLM anywhere near it.
            if (req.rule_index is not None and req.rule_name
                    and req.rule_on is not None):
                import copy as _copy
                cur = _copy.deepcopy(base_spec)
                items = (cur.get("world") or {}).get("placed_items") or []
                if not (0 <= req.rule_index < len(items)):
                    raise RuntimeError("rule toggle: placed item index out of range")
                it = items[req.rule_index]
                rl = [r for r in (it.get("rules") or []) if r != req.rule_name]
                if req.rule_on:
                    rl.append(req.rule_name)
                it["rules"] = rl
                # (2026-12-30) a rule turned off stays off: the build's default rules gave a campfire its safe zone back
                _off = [r for r in (it.get("rules_off") or []) if r != req.rule_name]
                if not req.rule_on:
                    _off.append(req.rule_name)
                it["rules_off"] = _off
                spec = _sfd(cur)
                job.setdefault("notes", []).append(
                    f"rule '{req.rule_name}' {'ON' if req.rule_on else 'OFF'} "
                    f"for '{it.get('name') or it.get('kind')}'")
            # INSPECTOR FAST PATH: "place a book here" with clicked coordinates
            # is fully deterministic — no LLM round-trip, the edit lands in the
            # time it takes to re-export. Longer sentences still go to the LLM.
            # (2026-12-30) edits read from the words alone: recolour, add cast at a spot, swap, grass
            if spec is None:
                _dn = []
                try:
                    _de = _direct_edit(base_spec, req.prompt, req.at_target, req.at_x, req.at_z, _dn)
                    if _de is not None:
                        spec = _sfd(_de)
                        job.setdefault("notes", []).extend(_dn)
                except Exception as _dee:
                    print(f"[game] direct edit not applied ({type(_dee).__name__}: {_dee})")
                    spec = None
            if spec is None and req.at_x is not None and req.at_z is not None:
                import copy as _copy
                import re as _re
                m = _re.match(
                    r"^\s*(?:please\s+)?(?:place|put|add|drop|spawn)\s+"
                    r"(?:an|a|the|another|some)?\b\s*(.+)$",
                    req.prompt.strip(), _re.IGNORECASE)
                # LIVING THINGS ARE CAST, NOT PLACED (2026-10-02): "add two
                # wolves" with a click attached became one static prop called
                # "wolve". A count, or a creature or person, is a change to
                # the cast, which the planner makes (it still reads the spot).
                if m and _re.search(r"\b(two|three|four|five|six|several|some|many|a few|\d+)\s+\w+|"
                                    r"\b(wolf|wolves|bear|bears|deer|fox|foxes|dragon|dragons|zombie|zombies|"
                                    r"skeleton|skeletons|goblin|goblins|guard|guards|enemy|enemies|monster|monsters|"
                                    r"villager|villagers|npc|npcs|soldier|soldiers|knight|knights|horse|horses|"
                                    r"dog|dogs|cat|cats|bird|birds|spider|spiders|rat|rats|boar|boars|ghost|ghosts)\b",
                                    m.group(1), _re.IGNORECASE):
                    m = None
                if m:
                    rest = m.group(1)
                    interact = None
                    low = rest.lower()
                    for sep in (" that says ", " which says ", " saying ",
                                " that reads ", " with hint ", " with the hint ",
                                " with text ", " that tells "):
                        if sep in low:
                            i = low.index(sep)
                            interact = rest[i + len(sep):].strip().strip("\"'“”‘’.") or None
                            rest = rest[:i]
                            break
                    # LOCATIVE STRIPPING (2026-08-06). This was five literal
                    # phrases, so "add storefront at the point i picked" left a
                    # six-word noun, missed the <=3 word gate below, and fell
                    # through to the LLM — which regenerates the spec and threw
                    # an entire OSM city away to add one shop. A surgical
                    # append must not depend on the user phrasing "here"
                    # exactly: the coordinates are already attached, so the
                    # locative carries no information and is pure noise.
                    for _pat in (
                        r"\bwhere\s+i\s+(clicked|picked|selected|pointed).*$",
                        r"\b(at|on|in|to)\s+(this|that|the|my)?\s*"
                        r"(selected|clicked|picked|chosen|marked)?\s*"
                        r"(point|spot|place|location|marker|pin|position|pick)\b.*$",
                        r"\b(right\s+)?(here|there)\b",
                    ):
                        rest = _re.sub(_pat, "", rest, flags=_re.IGNORECASE)
                    noun = rest.strip(" .!,\"'")
                    # strip PURPOSE clauses — "a fence to block the dogs" is
                    # still just a fence (the blocking comes free: colliders)
                    for cut in (" to ", " so ", " for ", " between ",
                                " from ", " because "):
                        if cut in noun.lower():
                            noun = noun[:noun.lower().index(cut)]
                    noun = noun.strip(" .!,\"'")
                    if noun and len(noun.split()) <= 3:
                        w = noun.split()[-1].lower()
                        # wolves -> wolf, boxes -> box, benches -> bench (2026-10-02:
                        # a bare trailing-s cut made "wolve", "boxe", "benche")
                        kind = _singular(w)
                        cur = _copy.deepcopy(base_spec)
                        items = cur.setdefault("world", {}).setdefault("placed_items", [])
                        if req.at_x2 is not None and req.at_z2 is not None:
                            # LINE TOOL: tile segments from A to B ("place a
                            # fence here" spans the two clicked points)
                            import math as _m
                            dx = req.at_x2 - req.at_x
                            dz = req.at_z2 - req.at_z
                            dist = _m.hypot(dx, dz)
                            seg = 2.0
                            # floor keeps spacing >= seg so the de-overlap
                            # nudge never scatters a deliberate line run
                            n = max(1, min(48, int(dist / seg)))
                            yaw = _m.degrees(_m.atan2(-dz, dx))
                            for i in range(n):
                                t = (i + 0.5) / n
                                items.append({
                                    "kind": kind, "name": noun.lower(),
                                    "x": round(req.at_x + dx * t, 2),
                                    "z": round(req.at_z + dz * t, 2),
                                    "yaw_deg": round(yaw, 1),
                                    "interact": interact if i == n // 2 else None})
                            job.setdefault("notes", []).append(
                                f"placed {n} × '{noun}' along your line ({dist:.0f} m)")
                        else:
                            # FACE THE STREET (2026-08-06): a shopfront dropped
                            # at the right spot but at an arbitrary angle still
                            # reads as a mistake — real buildings front onto the
                            # road. Structures snap parallel to the nearest kerb;
                            # loose props (books, chests) keep their free angle,
                            # because a crate askew in an alley is correct.
                            _drop = {"kind": kind, "name": noun.lower(),
                                     "x": round(req.at_x, 2),
                                     "z": round(req.at_z, 2),
                                     "interact": interact}
                            _STRUCT = ("building", "shop", "store", "storefront",
                                       "shopfront", "cafe", "restaurant", "bar",
                                       "office", "tower", "house", "hut", "stall",
                                       "kiosk", "wall", "fence", "sign", "billboard")
                            if any(w in (kind + " " + noun).lower() for w in _STRUCT):
                                _roads = ((cur.get("world") or {}).get("level")
                                          or {}).get("osm", {}).get("roads")
                                if _roads:
                                    from app.game_export.level import nearest_road_yaw
                                    _ry = nearest_road_yaw(_roads, req.at_x, req.at_z)
                                    if _ry is not None:
                                        _drop["yaw_deg"] = _ry
                                        job.setdefault("notes", []).append(
                                            f"'{noun}' aligned to the street ({_ry:.0f}°)")
                            items.append(_drop)
                            job.setdefault("notes", []).append(
                                f"placed '{noun}' at ({req.at_x:.1f}, {req.at_z:.1f})"
                                + (" with a readable hint" if interact else ""))
                        spec = _sfd(cur)
            if spec is None:
                from app.game_export.extractor import patch_game_spec
                change = req.prompt
                if req.at_x is not None and req.at_z is not None:
                    tgt = f" on the {req.at_target}" if req.at_target else ""
                    change += (
                        f"\n\nCONTEXT: the user clicked world position "
                        f"x={req.at_x:.1f}, z={req.at_z:.1f}{tgt}. Words like "
                        f"'here'/'this spot'/'this one' refer to that selection; "
                        f"use these exact coordinates for any placed_items you add.")
                elif req.at_target:
                    change += (f"\n\nCONTEXT: the user clicked the {req.at_target}. "
                               f"'this'/'it' refers to that.")
                # Pivot Move 1 — LOCKED LAYERS: tell the LLM what is frozen…
                _locked = list(req.locked if req.locked is not None
                               else (base_spec.get("locked") or []))
                if _locked:
                    change += ("\n\nLOCKED (approved by the user. Copy these "
                               "sections from the base spec VERBATIM, never "
                               "modify them): " + ", ".join(_locked))
                spec = patch_game_spec(base_spec, change, verbose=False)
                # (2026-12-30) what the planner does not know about, it drops: a colour, a clicked spot and a rule
                # turned off are carried from the base game onto whatever kept its name
                try:
                    _TK = ("tint", "tint_name", "tint_part")
                    if (base_spec.get("world") or {}).get("grass_user") is not None and spec.world.grass_user is None:
                        spec.world.grass_user = (base_spec.get("world") or {}).get("grass_user")
                    _bp = base_spec.get("player") or {}
                    if _bp.get("tint") and spec.player.name == _bp.get("name"):
                        for _k in _TK:
                            setattr(spec.player, _k, _bp.get(_k))
                    _be = {str(e.get("name")): e for e in (base_spec.get("entities") or [])}
                    for _e in spec.entities:
                        _b = _be.get(_e.name)
                        if _b:
                            for _k in _TK + ("at",):
                                if _b.get(_k) is not None:
                                    setattr(_e, _k, _b.get(_k))
                    _bi = (base_spec.get("world") or {}).get("placed_items") or []
                    for _it in spec.world.placed_items:
                        _b = next((b for b in _bi if b.get("kind") == _it.kind and abs(b.get("x", 0) - _it.x) < 0.05 and abs(b.get("z", 0) - _it.z) < 0.05), None)
                        if _b:
                            for _k in _TK + ("rules_off",):
                                if _b.get(_k):
                                    setattr(_it, _k, _b.get(_k))
                except Exception as _ce:
                    print(f"[game] edit: colours not carried ({_ce})")
                # …and then ENFORCE it deterministically: whatever the LLM
                # did, locked sections are restored from the base game. A
                # lock is a promise, not a suggestion.
                try:
                    from ..game_export.spec import (PlayerSpec as _PS,
                                                    WorldSpec as _WS,
                                                    EntitySpec as _ES,
                                                    ObjectiveSpec as _OS)
                    for _sec in _locked:
                        if _sec == "player" and base_spec.get("player"):
                            spec.player = _PS(**base_spec["player"])
                        elif _sec == "world" and base_spec.get("world"):
                            spec.world = _WS(**base_spec["world"])
                        elif _sec == "objectives" and base_spec.get("objectives") is not None:
                            spec.objectives = [_OS(**o) for o in base_spec["objectives"]]
                        elif _sec == "entities" and base_spec.get("entities") is not None:
                            spec.entities = [_ES(**e) for e in base_spec["entities"]]
                        elif _sec.startswith("entities:"):
                            _nm = _sec.split(":", 1)[1].strip().lower()
                            _base_e = next((e for e in (base_spec.get("entities") or [])
                                            if str(e.get("name", "")).lower() == _nm), None)
                            if _base_e:
                                _kept = [e for e in spec.entities
                                         if e.name.lower() != _nm]
                                spec.entities = _kept + [_ES(**_base_e)]
                    spec.locked = _locked
                except Exception:
                    pass
                # STYLE + VIEW ARE SACRED (2026-07-08): the LLM must never
                # drop or drift them during an edit — carry the base game's
                # choices forward; only the explicit-word overrides below may
                # change them
                try:
                    spec.style = base_spec.get("style", spec.style) or spec.style
                    spec.view = base_spec.get("view", spec.view) or spec.view
                    spec.grade = base_spec.get("grade", spec.grade) or spec.grade
                except Exception:
                    pass
                # THE WORLD IS SACRED TOO (2026-07-28): "give the knight 3
                # more hp" once moved the fight OUTSIDE the castle — the LLM
                # re-imagined the scenery during an unrelated edit. Unless the
                # edit explicitly talks about the world, every world field and
                # the SEED carry forward from the base game; only placed_items
                # (LLM may add) and the deterministic sky/weather/style word
                # overrides below may differ.
                import re as _re0
                _wl = req.prompt.lower()
                _world_words = (
                    "world", "setting", "scene", "scenery", "environment",
                    "map", "terrain", "ground", "move to", "teleport",
                    "city", "forest", "desert", "ocean", "island", "castle",
                    "dungeon", "mansion", "arena", "stadium", "village",
                    "mountain", "cave", "indoor", "outdoor", "outside",
                    "inside", "interior", "sky", "weather", "night", "day",
                    "sunset", "snow", "rain", "storm", "fog", "grass", "trees", "water", "river", "lake")
                if not any(_re0.search(r"\b" + _re0.escape(w) + r"\b", _wl) for w in _world_words):
                    # (2026-12-30) the base world used to be copied over field by field as raw dicts. With a spot
                    # clicked that put plain dicts where the exporter expects typed scatter and died there; with
                    # nothing clicked the copy helper was not even imported, the error was swallowed and the world
                    # was not carried at all. The base world now goes through the world's own model.
                    _keep_items = spec.world.placed_items
                    try:
                        _bw = dict(base_spec.get("world") or {})
                        _bw.pop("placed_items", None)
                        _nw = type(spec.world).model_validate({**spec.world.model_dump(), **_bw})
                        _nw.placed_items = _keep_items
                        spec.world = _nw
                    except Exception as _e:
                        print(f"[game] edit: base world not carried forward ({_e})")
                try:
                    spec.seed = base_spec.get("seed", spec.seed) or spec.seed
                except Exception:
                    pass
                # THE USER'S EXPLICIT WORDS WIN (2026-07-08): when an edit
                # literally names a sky or weather, that beats whatever the
                # LLM picked — "make it a starry night" once came back as
                # sky="space" (washed-out airless glare, not night).
                import re as _re
                _cl = req.prompt.lower()
                for w, sky in (("starry", "night"), ("night", "night"),
                               ("midnight", "night"), ("sunrise", "sunset"),
                               ("dawn", "sunset"), ("sunset", "sunset"),
                               ("dusk", "dusk"), ("twilight", "dusk"),
                               ("noon", "day"), ("daytime", "day"), ("daylight", "day"),
                               ("overcast", "overcast"), ("cloudy", "overcast"),
                               ("mars", "mars"), ("outer space", "space")):
                    # "in one day", "a night watchman" are not the time of day:
                    # a sky word counts when the edit sets it ("make it night",
                    # "at night", "to dusk", "night time") or names little else
                    _skyset = rf"\b(make it|turn it|switch to|change to|set to|set it to|at|into|to|it'?s)\s+(a\s+|an\s+)?(\w+\s+)?{_re.escape(w)}\b|\b{_re.escape(w)}\s*(time|sky)\b"
                    if _re.search(_skyset, _cl) or (_re.search(rf"\b{_re.escape(w)}\b", _cl) and len(_cl.split()) <= 3):
                        if spec.world.sky != sky:
                            job.setdefault("notes", []).append(
                                f"sky set to {sky} (your words beat the AI's pick)")
                        spec.world.sky = sky
                        break
                for w, wx in (("blizzard", "snow"), ("snowstorm", "snow"),
                              ("snow", "snow"), ("rain", "rain"),
                              ("drizzle", "rain"), ("rainstorm", "rain"), ("thunderstorm", "rain"),
                              ("clear sky", "none"), ("clear skies", "none")):
                    if _re.search(rf"\b{_re.escape(w)}\b", _cl):
                        spec.world.weather = wx
                        break
                # style words in edits are deterministic too ("make it horror")
                # ...but only when the edit is about the look of the game: "make
                # the boss scary" and "more realistic enemies" are about one
                # character, and switched the whole game to horror or photoreal
                _look_edit = bool(_re.search(r"\b(make|turn|switch|change|convert|restyle|re-?style)\b.*\b(it|game|world|everything|whole thing|the look|style|art)\b"
                                             r"|\b(style|art style|look|aesthetic|graphics)\b", _cl)) \
                    or len(_cl.split()) <= 3
                for w, st in (("horror", "horror"), ("scary", "horror"),
                              ("spooky", "horror"), ("anime", "anime"),
                              ("cartoon", "cartoon"), ("toon", "cartoon"),
                              ("cel-shaded", "cartoon"), ("pixel", "pixel"),
                              ("retro", "pixel"), ("8-bit", "pixel"),
                              ("low-poly", "lowpoly"), ("low poly", "lowpoly"),
                              ("photoreal", "default"), ("realistic", "default")):
                    if _look_edit and _re.search(rf"\b{_re.escape(w)}\b", _cl):
                        spec.style = st
                        job.setdefault("notes", []).append(f"style set to {st}")
                        break
                # view words in edits are deterministic too ("make it top-down")
                for w, vw in (("top-down", "topdown"), ("top down", "topdown"),
                              ("topdown", "topdown"), ("overhead", "topdown"),
                              ("side-scroller", "side"), ("side scroller", "side"),
                              ("sidescroller", "side"), ("platformer", "side"),
                              ("side view", "side"), ("2d", "topdown"),
                              ("3d", "3d"), ("third person", "3d")):
                    # a camera word counts when the edit is about the camera or
                    # the view ("a lamp overhead" is not a request for top-down)
                    if w == "overhead" and not _re.search(r"\b(camera|view|overhead (view|camera))\b", _cl):
                        continue
                    if w in ("2d", "3d") and not _re.search(r"\b(make|turn|switch|change|convert)\b|\b(camera|view)\b", _cl):
                        continue
                    if _re.search(rf"\b{_re.escape(w)}\b", _cl):
                        spec.view = vw
                        job.setdefault("notes", []).append(f"view set to {vw}")
                        break
                # SAFETY NET: LLM-added placed items sometimes forget the
                # coordinates from context — new items land where you clicked
                if req.at_x is not None and req.at_z is not None:
                    base_n = len(((base_spec.get("world") or {})
                                  .get("placed_items")) or [])
                    for it in spec.world.placed_items[base_n:]:
                        if abs(it.x) < 1e-6 and abs(it.z) < 1e-6:
                            it.x, it.z = round(req.at_x, 2), round(req.at_z, 2)
            job["title"] = spec.title
            job["edited_from"] = req.base_job_id
        else:
            stage("designing")
            # (2026-12-16) the seed is drawn before the planner speaks, and the planner speaks from it
            import random as _seed_random
            _build_seed = req.seed if req.seed is not None else _seed_random.randint(1, 999_999)
            try:
                from app.orchestrator.llm import set_build_seed as _set_build_seed
                _set_build_seed(_build_seed)
            except Exception:
                pass
            # DESIGN-DOC-ALWAYS: think like a designer, then build. The doc
            # rides ABOVE the user's prompt so their words stay the contract.
            # a factory has no hero and no enemies, and the doc's sections
            # are HERO/MISSION/ENEMIES: expanding one only invents a quest
            _doc = None if _reads_as_factory(req.prompt) else _expand_design_doc(req.prompt)
            if _doc:
                job.setdefault("notes", []).append("design doc written")
                job["design_doc"] = _doc
            stage("extracting")
            # DETERMINISM FIX (2026-07-29): extraction reads ONLY the user's
            # raw prompt — feeding the doc in let it invent creatures (a
            # 'snow warbler' with unverified orientation) and fragment
            # objectives. The doc now enriches FLAVOR ONLY below: narrative
            # intro + title. Casting, objectives, and world verbs stay a
            # pure function of the user's words.
            spec = extract_game_spec(req.prompt, verbose=False)
            try: spec.prompt = req.prompt            # the sentence that made it rides with the spec
            except Exception: pass
            # THE GULLS ARE THE SKY'S (2026-10-20): "gulls wheel overhead" was cast
            # as six fireflies, the library's nearest flyer. Sea birds that only
            # set the scene are the runtime's own wheeling flock (ambient 'gulls')
            try:
                import re as _bre
                _birds = [e for e in spec.entities if _bre.fullmatch(r"(sea ?)?gulls?|seabirds?|sea birds?|terns?|gannets?|cormorants?|puffins?|albatross(es)?",
                                                                     (e.name or "").lower().strip()) and e.behavior != "hostile"]
                if _birds:
                    spec.entities = [e for e in spec.entities if e not in _birds]
                    job.setdefault("notes", []).append("the sea birds wheel overhead as the sky's own flock")
            except Exception:  # noqa: BLE001
                pass
            # THE STEPS ARE THE SENTENCE'S (2026-09-29): a collect or defeat step
            # the model made up, with no word of the prompt in it, is dropped
            try:
                from app.game_export.extractor import ground_objectives, sought_object, label_grounded
                from app.game_export.spec import ObjectiveSpec as _GOS
                _kept, _dropped = ground_objectives(list(spec.objectives), req.prompt)
                if _dropped:
                    spec.objectives = _kept
                    for _d in _dropped:
                        job.setdefault("notes", []).append(
                            f"the step '{_d.kind} {_d.label}' was left out: the prompt did not ask for it")
                # THE SENTENCE NAMES WHAT IT SEEKS (2026-09-30): "searching a
                # rainy city for a stolen painting" was planned as three clues.
                # When no collect step is the prompt's own, the thing the
                # sentence is looking for becomes the step.
                _sought = sought_object(req.prompt)
                _col = [o for o in spec.objectives if o.kind == "collect"]
                if _sought and _col and not any(label_grounded(o.label, req.prompt) for o in _col):
                    _first = spec.objectives.index(_col[0])
                    spec.objectives = [o for o in spec.objectives if o not in _col]
                    spec.objectives.insert(_first, _GOS(kind="collect", label=_sought[0], count=_sought[1]))
                    job.setdefault("notes", []).append(
                        f"the step is the sentence's own: collect {_sought[1]} {_sought[0]} "
                        f"(the planner had written {', '.join(o.label for o in _col)})")
            except Exception as _ge:
                job.setdefault("notes", []).append(f"objective grounding skipped: {_ge}")
            # a tower defence or a platformer names what it is; neither is a
            # production system, however much building the sentence mentions
            try:
                from app.game_export.extractor import (TD_WORDS as _TDW, PLATFORMER_WORDS as _PFW,
                                                       MYSTERY_WORDS as _MYW)
                import re as _gre
                _named_genre = bool(_gre.search(_TDW, (req.prompt or "").lower())
                                    or _gre.search(_PFW, (req.prompt or "").lower())
                                    or _gre.search(_MYW, (req.prompt or "").lower()))
            except Exception:
                _named_genre = False
            if _named_genre and getattr(spec, "genre", "") == "factory":
                spec.genre = "adventure"
                spec.theme = None
                job.setdefault("notes", []).append(
                    "genre held to adventure: the prompt names a tower defence, a platformer or a mystery")
            # A HERO WITH ERRANDS IS AN ADVENTURE (2026-12-17). "A robot gardener waters four greenhouses on mars and
            # repairs the broken solar array" was built as a factory on green grass: greenhouses and an array read to
            # the planner as a base to expand. A factory has no hero. A sentence whose subject is someone who goes and
            # does things, and that names no production (no belt, no line, nothing made into anything), is theirs to play.
            try:
                import re as _hre
                _hp = (req.prompt or "").lower().strip()
                if (getattr(spec, "genre", "") == "factory" and base_spec is None
                        and _hre.match(r"(?:an?|the|one|two|three)\s+(?:[a-z'-]+\s+){1,5}?(?:waters?|repairs?|mends?|fixes|collects?|gathers?|rescues?|saves?|delivers?|"
                                       r"fights?|defeats?|duels?|slays?|explores?|finds?|search(?:es)?|escapes?|feeds?|herds?|hunts?|catch(?:es)?|climbs?|"
                                       r"cross(?:es)?|reach(?:es)?|steals?|sneaks?|chases?|races?|relights?|lights?|guards?|protects?|photographs?|"
                                       r"picks?|rides?|drives?|flies|sails?|swims?|walks?|runs?|visits?|tends?|cleans?|paints?|carries|brings?|returns?)\b", _hp)
                        and not _hre.search(r"\b(factor(?:y|ies)|automat\w*|conveyors?|belts?|production|assembly|assembl\w+|logistics?|idle|incremental|tycoon|"
                                            r"refin\w*|smelt\w*|manufactur\w*|builder|supply chain|into|produc\w*|processe?s?|machines?|base[- ]building|expand\w*|colony sim\w*)\b", _hp)):
                    spec.genre = "adventure"
                    spec.theme = None
                    job.setdefault("notes", []).append(
                        "genre held to adventure: the sentence is about someone who goes and does things, and names nothing to produce")
            except Exception as _he:
                job.setdefault("notes", []).append(f"hero genre rule skipped: {_he}")
            # A CITY IS BUILT ON THE WORLDLET (2026-09-29). "A city builder where
            # I lay roads, zone houses and grow the population to 500" came out
            # as a quarry with its words swapped. The factory engine builds it:
            # the same grid, the same hands, roads and zones instead of belts
            # and rigs, and a population to grow instead of credits to bank.
            try:
                import re as _cre
                from app.game_export.extractor import CITY_WORDS
                _cp = (req.prompt or "").lower()
                if _cre.search(CITY_WORDS, _cp) and not _named_genre:
                    _cm = _cre.search(r"\bpopulation\s+(?:of|to)\s+(\d[\d,]*)|(\d[\d,]*)\s+(?:people|citizens|residents|population)\b", _cp)
                    _tgt = int((_cm.group(1) or _cm.group(2)).replace(",", "")) if _cm else 500
                    _tgt = max(100, min(_tgt, 5000))
                    _noun = next((w for w in ("village", "town", "metropolis", "city") if _cre.search(r"\b" + w + r"\b", _cp)), "city")
                    spec.genre = "factory"
                    spec.theme = None
                    spec.city = {"target": _tgt, "noun": _noun}
                    job.setdefault("notes", []).append(
                        f"city builder: lay roads, zone homes, shops and works, and grow the {_noun} to {_tgt} people")
            except Exception as _ce:
                job.setdefault("notes", []).append(f"city rule skipped: {_ce}")
            # A SUPERHERO FLIES (2026-10-06): "a superhero game: fly over the
            # city at night and stop the robbers" came out as an explorer on foot
            # with a pistol, no robbers, and "reach the robbers". The hero is a
            # superhero who flies; the robbers are people who run when they see
            # you coming; stopping one is landing a blow (F).
            try:
                import re as _hre
                _hp = (req.prompt or "").lower()
                if _hre.search(r"\b(super ?hero(?:es|ine)?|superpowers?|caped (?:crusader|hero)|vigilante|crime[- ]?fighter)\b", _hp) \
                        and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _HOS, EntitySpec as _HES
                    spec.player.name = "superhero"
                    spec.player.asset = ""
                    spec.player.mode = "fly"
                    spec.player.walk_speed = max(spec.player.walk_speed, 7.0)
                    spec.player.run_speed = max(spec.player.run_speed, 16.0)
                    _bad = _hre.search(r"\b(robbers?|thieves|thief|criminals?|crooks?|bandits?|villains?|henchmen|gangsters?|muggers?)\b", _hp)
                    _bw = _bad.group(1) if _bad else "robbers"
                    _bw = _bw if _bw.endswith("s") or _bw.endswith("men") else ("thieves" if _bw == "thief" else _bw + "s")
                    _nm = _hre.search(r"\b(\d+|two|three|four|five|six)\s+" + _bw[:4], _hp)
                    _words = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
                    _n = (_words.get(_nm.group(1)) or int(_nm.group(1))) if _nm and (_nm.group(1) in _words or _nm.group(1).isdigit()) else 4
                    _n = max(2, min(_n, 8))
                    spec.entities = [e for e in spec.entities if e.behavior not in ("hostile", "flee", "guard")]
                    spec.entities.append(_HES(name="thug", behavior="flee", count=_n, speed=3.4, hp=1, height_m=1.75))
                    spec.objectives = [_HOS(kind="defeat", label=_bw, count=_n)]
                    job.setdefault("notes", []).append(f"superhero: you fly; {_n} {_bw} run when they see you; stop them with F")
            except Exception as _he:
                job.setdefault("notes", []).append(f"superhero rule skipped: {_he}")
            # A CAFE SERVES PEOPLE (2026-10-06): "a barista game: brew coffee
            # orders for customers" read as a production chain and became the
            # crystal worldlet. Brewing for a customer at a counter is a
            # service game; it is never the factory.
            try:
                import re as _sre
                if _sre.search(SERVICE_RE, (req.prompt or "").lower()):
                    _named_genre = True
                    # the planner's "collect N orders" is replaced by the serve
                    # step later; drop it now so no mesh is generated for it
                    from app.game_export.extractor import MYSTERY_WORDS as _MYW3
                    if not _sre.search(_MYW3, (req.prompt or "").lower()):
                        spec.objectives = [o for o in spec.objectives if o.kind != "collect"]
                    if getattr(spec, "genre", "") == "factory":
                        spec.genre = "adventure"
                        spec.theme = None
                        job.setdefault("notes", []).append("genre held to adventure: a cafe serves customers, it is not a production line")
                    # the one behind the counter is dressed for it (2026-10-06):
                    # "a barista game" was played by the stock woman in a crop top
                    _staff = _sre.search(r"\b(barista|waiter|waitress|bartender|chef|baker)\b", (req.prompt or "").lower())
                    _sw = _staff.group(1) if _staff else "barista"
                    if (spec.player.name or "").lower() != _sw:
                        spec.player.name = _sw
                        spec.player.asset = ""
                        job.setdefault("notes", []).append(f"hero: the {_sw}, in the clothes of the job")
            except Exception:
                pass
            # A THING TO FIX IS FIXED, NOT VISITED (2026-10-06): "fix five broken
            # panels" was planned as five steps of "reach broken panel N". Fixing
            # is its own verb: the broken things stand about the level and you
            # hold E at each until it comes back.
            try:
                import re as _rre
                _rp = (req.prompt or "").lower()
                _rm = _rre.search(r"\b(?:fix(?:es|ing)?|repair(?:s|ing)?|restore|mend|reactivate|reboot|power up|bring back online|"
                                  r"put(?:s|ting)? out|extinguish(?:es|ing)?|douse[sd]?|dousing|"
                                  # (2026-12-14) "lights three campfires before nightfall" had no step at all
                                  r"light(?:s|ing)?|kindl(?:es?|ing)|ignit(?:es?|ing)|"
                                  r"drop(?:s|ping)? off|drop(?:s|ping)?|deliver(?:s|ing)?|"
                                  r"chop(?:s|ping)? down|chop(?:s|ping)?|cut(?:s|ting)? down|fells|felling|"
                                  # (2026-10-24) "searches a snowy slope for three lost hikers": the place
                                  # can come between the search and the ones searched for
                                  r"find(?:s|ing)?|locate[sd]?|locating|track(?:s|ing)? down|search(?:es|ing)?(?:\s+[a-z]+){0,4}?\s+for|look(?:s|ing)? for|"
                                  # (2026-10-25) "collecting honey from the hives" collected ten glowing "honeys" off the path
                                  r"(?:collect|harvest|gather|take|rob)(?:s|ing|bing)?\s+(?:the\s+|some\s+|their\s+)?honey(?:comb)?\s+(?:from|out of)|"
                                  r"check(?:s|ing)?(?:\s+on)?|inspect(?:s|ing)?|tend(?:s|ing)?(?:\s+to)?|water(?:s|ing)?)\s+"
                                  # (2026-10-17) "repairs a broken antenna" took "a" for the noun: "Fix 1 a broken"
                                  r"(?:all\s+)?(?:of\s+)?(?:the\s+|every\s+|an?\s+|his\s+|her\s+|their\s+|its\s+|my\s+)?(\d+|two|three|four|five|six|seven|eight|nine|ten)?\s*"
                                  r"((?:broken|damaged|dead|faulty|offline|burnt[- ]out|failing|leaking|busted)\s+)?([a-z]+)(?:\s+([a-z]+))?", _rp)
                if _rm and getattr(spec, "genre", "") != "factory":
                    # (2026-10-20) "delivers packages through a rainy city" read "packages through" for the noun
                    _STOP = {"in", "on", "at", "before", "across", "around", "of", "to", "and", "so", "while", "for", "with", "the", "inside", "aboard",
                             "through", "throughout", "into", "onto", "along", "past", "over", "under", "between", "from", "by", "toward", "towards",
                             "within", "near", "during", "until", "after", "up", "down", "out", "via", "beneath", "behind", "beyond", "under"}
                    _n1, _n2 = _rm.group(3), _rm.group(4)
                    _noun = _n1 if (not _n2 or _n2 in _STOP) else (_n1 + " " + _n2)
                    # "restore power", "restore order", "restore peace" are not things to fix
                    # a drop or a delivery is only this objective when what is dropped is a parcel of some kind
                    if _rre.match(r"(drop|deliver)", _rm.group(0)) and not _rre.search(r"package|parcel|letter|mail|pizza|crate|box|supplies|medicine|food|meal|bread|loa(?:f|ves)|pies?|cakes?|buns|hot ?dogs?|hotdogs?|sandwich\w*|burgers?|tacos?|noodles?|dumplings?|kebabs?|pretzels?|pastr|cookies|groceries|flowers|bouquets?|milk|newspapers?|papers|presents|gifts|cheese|eggs|soup|cocoa|coffee|potions?|scrolls?", _noun):
                        _noun = "it"
                    # (2026-10-07) and felling is this objective only for wood
                    if _rre.match(r"(chop|cut|fell)", _rm.group(0)) and not _rre.search(r"tree|pine|oak|birch|spruce|log|timber", _noun):
                        _noun = "it"
                    # finding is this objective only for people who are lost (2026-10-07):
                    # "finds three lost hikers"; "find the three lanterns" stays a collect
                    if _rre.match(r"(find|locat|track|search|look)", _rm.group(0)):
                        if _rre.search(r"\b(hikers?|climbers?|skiers?|campers?|people|children|kids|survivors?|villagers?|explorers?|walkers?|tourists?|scouts?)\b", _noun):
                            _noun = ("lost " + _noun) if not _noun.startswith(("lost", "missing", "stranded")) else _noun
                        else:
                            _noun = "it"
                    # (2026-10-07) a beekeeper checks hives: checking is this objective only for hives
                    # (2026-10-25) watering is this objective only for growing things, and only off the garden
                    # (a garden waters its own sprouts): "a robot gardener watering plants on a space station"
                    # was "collect 10 waters"
                    if _rre.match(r"water", _rm.group(0)):
                        if _rre.search(r"\b(plants?|seedlings?|crops?|flowers?|herbs?|vegetables|greens|trees?|saplings?|lettuces?|tomatoes|beds?)\b", _noun) \
                                and _rre.search(r"\b(stations?|space|ships?|domes?|labs?|greenhouses?|hydroponic\w*|orbit\w*|mars|moon|colony)\b", _rp):
                            _noun = "thirsty " + _noun if not _noun.startswith(("thirsty", "wilting", "dry")) else _noun
                        # (2026-12-17) "waters four greenhouses on mars" had no step: a greenhouse watered is its beds watered
                        elif _rre.search(r"\b(greenhouses?|glasshouses?|domes?|planters?|nurser(?:y|ies)|hydroponic\w*)\b", _noun) \
                                and _rre.search(r"\b(stations?|space|ships?|labs?|orbit\w*|mars|moon|colony|planet|asteroid)\b", _rp):
                            spec.objectives = [o for o in spec.objectives if not (o.kind == "reach" and _rre.search(r"greenhouse|glasshouse|dome|planter|nursery|hydroponic", (o.label or "").lower()))]
                            _noun = "thirsty greenhouse beds"
                        else:
                            _noun = "it"
                    if _rre.match(r"(check|inspect|tend|collect|harvest|gather|take|rob)", _rm.group(0)) and not _rre.search(r"\b(?:bee)?hives?\b", _noun):
                        _noun = "it"
                    # (2026-12-14) lighting is this objective only for fires: the runtime lays each one cold in a ring of stones
                    if _rre.match(r"(light|kindl|ignit)", _rm.group(0)):
                        if _rre.search(r"\b(camp ?fires?|bonfires?|fires?|beacons?|watch ?fires?|braziers?|pyres?)\b", _noun):
                            _noun = "unlit " + _noun.split()[0] if _noun.split()[0] not in ("signal",) else "unlit " + _noun
                        else:
                            _noun = "it"
                    if _noun not in _STOP and _noun.split()[0] not in ("it", "them", "everything", "things", "power", "order",
                                                                       "peace", "balance", "hope", "faith", "harmony", "life", "magic",
                                                                       "light", "honor", "honour", "justice", "memory", "memories", "his", "her", "their", "my"):
                        _wd = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
                        _c = _rm.group(1)
                        _cnt = (int(_c) if _c and _c.isdigit() else _wd.get(_c or "", 0)) or (4 if _noun.endswith("s") else 1)
                        # (2026-10-20) a delivery with no number is a round: "delivers warm bread
                        # around a cozy village" was one drop. Bread, milk, flowers go to several doors.
                        if (not (_c and (_c.isdigit() or _c in _wd)) and _rre.match(r"(drop|deliver)", _rm.group(0))
                                and _rre.search(r"\b(around|round|rounds|houses|homes|doors|village|town|street|neighbou?rs?|everyone|each|every)\b", _rp)):
                            _cnt = max(_cnt, 4)
                        _lab = ((_rm.group(2) or "") + _noun).strip()
                        from app.game_export.spec import ObjectiveSpec as _ROS
                        _stem = _noun.split()[-1].rstrip("s")[:5]
                        _rest = [o for o in spec.objectives
                                 if not (o.kind in ("reach", "collect", "repair") and _stem and _stem in (o.label or "").lower())]
                        # (2026-10-17) the tools and parts a repair needs are gathered first:
                        # "fix the antenna" came before "collect 3 repair tools"
                        _kit = [o for o in _rest if o.kind == "collect" and _rre.search(
                            r"\b(tools?|toolkits?|toolbox|parts?|spares?|kits?|supplies|components?|fuses?|batter(?:y|ies)|wires?|cables?|valves?|gears?)\b", (o.label or "").lower())]
                        spec.objectives = _kit + [_ROS(kind="repair", label=_lab, count=max(1, min(_cnt, 10)))] + [o for o in _rest if o not in _kit]
                        # a delivery's drop points are its pads: "drops packages on rooftops" also
                        # came back with "reach 5 rooftop", a step no pad could ever finish
                        if _rre.match(r"(drop|deliver)", _rm.group(0)):
                            spec.objectives = [o for o in spec.objectives if not (o.kind == "reach" and _rre.search(
                                r"roof|house|home|door|building|address|destination|drop|customer|deliver|point|depot|recipient", (o.label or "").lower()))]
                        # (2026-10-25) the honey comes out of the hives: no glowing "honeys" lying about besides
                        _honeyV = bool(_rre.match(r"(collect|harvest|gather|take|rob)", _rm.group(0)))
                        if _honeyV:
                            spec.objectives = [o for o in spec.objectives if not (o.kind == "collect" and _rre.search(r"hone|comb|jar", (o.label or "").lower()))]
                        # the broken things are the runtime's own fixtures: the planner's
                        # "panel" props were generated as a mesh and stood about besides
                        # (a fire planned as an enemy to defeat was dropped with its whole objective;
                        # the fires are the runtime's fixtures, whatever behaviour they were given)
                        _last = _noun.split()[-1].rstrip("s")
                        spec.entities = [e for e in spec.entities
                                         if not (_rre.search(r"\b" + _rre.escape(_last) + r"s?\b", (e.name or "").lower())
                                                 and e.behavior in ("static", "wander", "hostile", "flee"))]
                        job.setdefault("notes", []).append(f"delivery: {_cnt} {_lab} to hand over (hold E at each door)" if _rre.match(r"(drop|deliver)", _rm.group(0))
                                                             else f"honey: {_cnt} {_lab} to open (hold E at each)" if _honeyV
                                                             else f"repair: {_cnt} {_lab} to fix (hold E at each)")
            except Exception as _re_e:
                job.setdefault("notes", []).append(f"repair rule skipped: {_re_e}")
            # THE SECOND JOB IN THE SENTENCE (2026-12-17). The rule above reads one piece of work. "Waters four
            # greenhouses on mars and repairs the broken solar array" left the array as a place to walk to. Each
            # further thing the sentence says is fixed, repaired, mended or restored is its own step, in the
            # sentence's order, in place of the planner's walk to it.
            try:
                import re as _r2
                _p2 = (req.prompt or "").lower()
                _wd2 = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
                _stop2 = {"in", "on", "at", "before", "across", "around", "of", "to", "and", "so", "while", "for", "with", "the", "inside", "aboard",
                          "through", "into", "onto", "along", "past", "over", "under", "between", "from", "by", "toward", "towards", "within",
                          "near", "during", "until", "after", "up", "down", "out", "then", "but", "as", "when", "that", "which", "it", "them",
                          "everything", "things", "power", "order", "peace", "balance", "hope", "faith", "harmony", "life", "magic", "light",
                          "honor", "honour", "justice", "memory", "memories", "his", "her", "their", "my"}
                if getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _R2S
                    for _m2 in _r2.finditer(r"\b(?:fix(?:es|ing)?|repair(?:s|ing)?|mend(?:s|ing)?|restor(?:es?|ing)|reactivat(?:es?|ing)|reboot(?:s|ing)?)\s+"
                                            r"(?:all\s+)?(?:of\s+)?(?:the\s+|every\s+|an?\s+|his\s+|her\s+|their\s+|its\s+|my\s+)?(\d+|two|three|four|five|six|seven|eight|nine|ten)?\s*"
                                            r"((?:broken|damaged|dead|faulty|offline|burnt[- ]out|failing|leaking|busted)\s+)?([a-z]+)(?:\s+([a-z]+))?", _p2):
                        _a, _b2 = _m2.group(3), _m2.group(4)
                        if _a in _stop2:
                            continue
                        _nn = _a if (not _b2 or _b2 in _stop2) else (_a + " " + _b2)
                        _st2 = _nn.split()[-1].rstrip("s")[:5]
                        _st1 = _nn.split()[0].rstrip("s")[:5]
                        if any(o.kind == "repair" and (_st2 in (o.label or "").lower() or _st1 in (o.label or "").lower()) for o in spec.objectives):
                            continue
                        _c2 = _m2.group(1)
                        _n2c = (int(_c2) if _c2 and _c2.isdigit() else _wd2.get(_c2 or "", 0)) or (3 if _nn.endswith("s") and not _nn.endswith("ss") else 1)
                        _new = _R2S(kind="repair", label=((_m2.group(2) or "") + _nn).strip(), count=max(1, min(_n2c, 10)))
                        _same = [i for i, o in enumerate(spec.objectives) if o.kind in ("reach", "collect") and (_st2 in (o.label or "").lower() or (_b2 and _st1 in (o.label or "").lower()))]
                        if _same:
                            _at = _same[0]
                            spec.objectives = [o for i, o in enumerate(spec.objectives) if i not in _same]
                        else:
                            _at = len(spec.objectives) - (1 if spec.objectives and spec.objectives[-1].kind == "reach" else 0)
                        spec.objectives.insert(min(_at, len(spec.objectives)), _new)
                        job.setdefault("notes", []).append(f"a second job from the sentence: {_new.label} to fix ({_new.count}; hold E at each)")
            except Exception as _r2e:
                job.setdefault("notes", []).append(f"second repair rule skipped: {_r2e}")
            # THE LAST THING THE SENTENCE DOES (2026-12-18). "A storybook witch gathers five herbs in a swamp and brews a
            # potion in her cauldron" stopped at the fifth herb. What the hero does last, at a thing the sentence
            # names (brews in her cauldron, cooks on the campfire, forges at the anvil, rings the bell), is the
            # last step: the walk to that thing, which the runtime builds
            try:
                import re as _l2
                _pl2 = (req.prompt or "").lower()
                _lm = _l2.search(r"\band (?:then )?(?:brews?|cooks?|boils?|stews?|simmers?|mix(?:es)?|stirs?)\b[^,.;]*?\b(?:in|at|on|over|by)\s+(?:her|his|their|the|a|an)\s+(?:[a-z-]+\s+)?(cauldron|campfire|camp fire|fire|hearth|pot)\b", _pl2)
                if _lm and spec.genre not in ("factory", "city") and base_spec is None and not job.get("_naval") \
                        and spec.objectives and spec.objectives[-1].kind in ("collect", "defeat", "hunt") \
                        and not any(_lm.group(1) in (o.label or "").lower() for o in spec.objectives):
                    from app.game_export.spec import ObjectiveSpec as _L2S
                    _thing = "cauldron" if _lm.group(1) in ("cauldron", "pot") else "campfire"
                    spec.objectives.append(_L2S(kind="reach", label=f"the {_thing}", count=1))
                    job.setdefault("notes", []).append(f"the last thing the sentence does is a step: back to the {_thing}")
            except Exception as _l2e:
                job.setdefault("notes", []).append(f"last-clause rule skipped: {_l2e}")
            # WHAT YOU ESCAPE YOU DO NOT HAVE TO KILL (2026-12-18). "A deep sea diver ... finds three chests and
            # escapes a giant squid" ended on "defeat squid", and a diver has nothing to fight a squid with. The
            # thing escaped, fled or outrun stays a hunter; the step is getting away: the planner's own last walk
            # if it gave one, else a way out the place has (a diver's submarine), else safety.
            try:
                import re as _e2
                _pe = (req.prompt or "").lower()
                _em = _e2.search(r"\b(?:escap(?:es?|ing)|flee(?:s|ing)?|outruns?|outrunning|evad(?:es?|ing)|gets? away from|runs? (?:away )?from)\s+(?:from\s+)?"
                                 r"(?:(?:a|an|the|two|three|four|five|six|\d+)\s+)?((?:[\w-]+\s+){0,2}[\w-]+)", _pe)
                if _em and spec.genre != "factory" and base_spec is None:
                    _ew = [w.rstrip("s") for w in _em.group(1).split() if len(w) > 2]
                    _hit = [i for i, o in enumerate(spec.objectives) if o.kind in ("defeat", "hunt", "eliminate")
                            and any(w and w in (o.label or "").lower() for w in _ew)]
                    if _hit:
                        from app.game_export.spec import ObjectiveSpec as _E2S
                        _lab = spec.objectives[_hit[0]].label
                        spec.objectives = [o for i, o in enumerate(spec.objectives) if i not in _hit]
                        if not (spec.objectives and spec.objectives[-1].kind == "reach"):
                            _sea = bool(_e2.search(r"\b(divers?|diving|deep[- ]sea|underwater|seabed|sea ?floor|shipwrecks?|reefs?|abyss\w*|ocean floor)\b", _pe))
                            spec.objectives.append(_E2S(kind="reach", label="the submarine" if _sea else "safety", count=1))
                        job.setdefault("notes", []).append(
                            f"what the sentence escapes is not fought: '{_lab}' is a hunter to get away from, and the last step is {spec.objectives[-1].label}")
            except Exception as _e2e:
                job.setdefault("notes", []).append(f"escape rule skipped: {_e2e}")
            # A STREET VENDOR SERVES THE STREET (2026-10-25): "a hot dog vendor serving customers on a
            # snowy chicago street corner" was planned as "score customers", a goal no runtime system
            # keeps. Outdoors (the cafe's counter game is indoors), a vendor's round is carrying the
            # food to the customers waiting along the street: the delivery game, in the food's name
            try:
                _vp = (req.prompt or "").lower()
                _vf = _fre.search(r"\b(hot ?dogs?|hotdogs?|tacos?|pretzels?|kebabs?|noodles?|dumplings?|burgers?|sandwich(?:es)?|ice creams?|crepes?|churros?|roasted chestnuts|chestnuts|coffee|tea|lemonade|pizza)\b", _vp)
                if (_vf and _fre.search(r"\b(vendors?|sellers?|hawkers?|stands?|carts?|stalls?|kiosks?|trucks?|serv(?:e|es|ing)|sell(?:s|ing)?)\b", _vp)
                        and not any(o.kind in ("repair", "serve") for o in spec.objectives)
                        and getattr(spec, "genre", "adventure") not in ("factory", "racing", "sports")):
                    from app.game_export.spec import ObjectiveSpec as _VOS
                    _food = _vf.group(1).replace("hotdog", "hot dog")
                    _food = _food if _food.endswith(("s", "ea", "ee", "ade", "ts")) else _food + "s"
                    _vn = _fre.search(r"\b(\d+|three|four|five|six|seven|eight|ten)\s+(?:customers|people|orders)\b", _vp)
                    _vc = {"three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10}.get(_vn.group(1), 0) if _vn and not _vn.group(1).isdigit() else (int(_vn.group(1)) if _vn else 5)
                    spec.objectives = [_VOS(kind="repair", label=_food, count=max(3, min(_vc or 5, 10)))] + [
                        o for o in spec.objectives if o.kind not in ("score", "collect") or not _fre.search(r"customer|order|people|sale", (o.label or "").lower())]
                    spec.entities = [e for e in spec.entities if not _fre.search(r"\b(hot ?dogs?|dogs?|customers?)\b", (e.name or "").lower()) or e.behavior == "guide"]
                    job.setdefault("notes", []).append(f"vendor: {_food} carried to the customers along the street (hold E at each)")
            except Exception as _ve:
                job.setdefault("notes", []).append(f"vendor rule skipped: {_ve}")
            # WEATHER IS NOT A CREATURE (2026-10-07): "reach the farmhouse before the
            # tornado" cast the tornado as a half-metre hostile, a mesh was made of
            # it and the storm chaser was handed a blade to fight it. A tornado, a
            # storm, a blizzard is the world's own: the runtime draws it.
            try:
                import re as _wre
                _wx = [e for e in spec.entities if _wre.search(r"\b(tornado|twister|hurricane|cyclone|typhoon|storm|thunderstorm|lightning|"
                                                              r"blizzard|avalanche|tsunami|sandstorm|dust storm|waterspout|funnel cloud)s?\b", (e.name or "").lower())]
                if _wx:
                    spec.entities = [e for e in spec.entities if e not in _wx]
                    job.setdefault("notes", []).append(
                        f"weather is the world's, not a creature: {', '.join(sorted({e.name for e in _wx}))} drawn by the runtime")
            except Exception:
                pass
            # A HARVEST IS PICKED (2026-10-07): "a vintner harvests grapes in a
            # tuscan vineyard and carries them to the stone winery" came back as
            # one step, "reach the stone": no grapes, and the winery cut short.
            try:
                import re as _hre
                from app.game_export.spec import ObjectiveSpec as _HOS
                _hp = (req.prompt or "").lower()
                _hm = _hre.search(r"\b(?:harvest(?:s|ing)?|pick(?:s|ing)?|gather(?:s|ing)?)\s+(?:the\s+|some\s+)?(\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|twenty)?\s*"
                                  r"(?:ripe\s+|fresh\s+|wild\s+)?(grapes|apples|olives|oranges|lemons|cherries|pears|peaches|plums|berries|strawberries|"
                                  r"tomatoes|pumpkins|melons|lavender|sunflowers|tulips|tea leaves|tea|corn|wheat|hops|figs|dates|coconuts)\b", _hp)
                if _hm and getattr(spec, "genre", "") != "factory" and not any(o.kind in ("collect", "repair") for o in spec.objectives):
                    _hw = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "twenty": 20}
                    _hc = _hm.group(1)
                    _hn = (int(_hc) if _hc and _hc.isdigit() else _hw.get(_hc or "", 0)) or 8
                    _hl = {"grapes": "bunches of grapes"}.get(_hm.group(2), _hm.group(2))
                    spec.objectives = [_HOS(kind="collect", label=_hl, count=max(1, min(_hn, 20)))] + list(spec.objectives)
                    job.setdefault("notes", []).append(f"harvest: {_hn} {_hl} to pick before the rest")
                # a place the sentence names in full keeps its noun: "the stone" is "the stone winery"
                _PLACE = r"(winery|farmhouse|farm|house|barn|cottage|cabin|hut|lodge|tower|lighthouse|temple|shrine|monastery|church|chapel|cathedral|castle|mill|windmill|market|harbour|harbor|dock|station|camp|village|inn|tavern|bell|gate|bridge|cave|summit)"
                for _o in spec.objectives:
                    if _o.kind != "reach" or not _o.label:
                        continue
                    _lab = _o.label.lower().strip()
                    if _hre.search(r"\b" + _PLACE + r"s?\b", _lab):
                        continue
                    _mm = _hre.search(_hre.escape(_lab) + r"\s+" + _PLACE + r"\b", _hp)
                    if _mm:
                        _o.label = _o.label.strip() + " " + _mm.group(1)
            except Exception as _he:
                job.setdefault("notes", []).append(f"harvest rule skipped: {_he}")
            # A HUNDRED IS A CHORE (2026-10-07): "harvests grapes" was planned as
            # "collect 100 grapes". A count the sentence never said is held to a
            # day's play; a number the sentence does say is kept.
            try:
                import re as _cre
                for _o in spec.objectives:
                    if _o.kind == "collect" and (_o.count or 0) > 24 and not _cre.search(r"\b" + str(_o.count) + r"\b", req.prompt or ""):
                        job.setdefault("notes", []).append(f"collect {_o.count} {_o.label} -> 12 (the sentence did not ask for {_o.count})")
                        _o.count = 12
            except Exception:
                pass
            # a monk of the Himalaya wears maroon (2026-10-07): the stock monk is a
            # hooded friar, and "a monk climbs a himalayan monastery" played one
            try:
                import re as _mre
                if (spec.player.name or "").lower().strip() == "monk" and _mre.search(
                        r"\b(himalaya\w*|tibet\w*|nepal\w*|bhutan\w*|buddhis\w*|shaolin|gompa|lamas?|lamaser\w*)\b", (req.prompt or "").lower()):
                    spec.player.name = "buddhist monk"
                    spec.player.asset = ""
                    job.setdefault("notes", []).append("hero: a buddhist monk, in the robes of the place")
            except Exception:
                pass
            # THE DRIVER DRIVES THE TRAIN (2026-10-22): "a train driver takes a steam train through
            # snowy mountain passes" walked through the snow on foot, no line, no engine. Whoever
            # drives, takes or runs a train is seen as the locomotive on its line (RAIL, buildLoco)
            try:
                import re as _tre
                _tp = (req.prompt or "").lower()
                if ((_tre.search(r"\b(?:drives?|driving|takes?|taking|runs?|running|operates?|pilots?|conducts?|steers?|crews?)\s+(?:a|an|the|his|her|their|an old|the old)?\s*(?:[a-z-]+\s+){0,2}?(?:train|locomotive|steam engine|express)\b", _tp)
                     or _tre.match(r"\s*(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}?(?:steam\s+)?(?:train|locomotive|steam engine|express train)\s+(?:chugs?|runs?|climbs?|crosses|races?|steams?|travels?|carries|winds?|rolls?|thunders?)\b", _tp))
                        and not getattr(spec.world, "platforms", False) and getattr(spec, "genre", "") != "factory"):
                    spec.player.name = "steam locomotive"
                    spec.player.asset = ""
                    spec.player.mode = "drive"
                    spec.player.walk_speed, spec.player.run_speed = max(spec.player.walk_speed, 9.0), max(spec.player.run_speed, 16.0)
                    spec.entities = [e for e in spec.entities if not _tre.search(r"\b(trains?|locomotives?|carriages?|wagons?)\b", (e.name or "").lower())]
                    job.setdefault("notes", []).append("you drive the train: the locomotive on its line, the regulator open")
            except Exception as _tre_e:
                job.setdefault("notes", []).append(f"train rule skipped: {_tre_e}")
            # A RIDER IS CARRIED (2026-10-22): "a dragon rider flies between floating islands"
            # was a knight walking. Whoever rides a dragon, a griffin or a horse is seen as
            # the mount from the saddle's camera: the hero is the mount, and it flies if a
            # mount of that kind flies
            try:
                import re as _mre2
                _mp2 = (req.prompt or "").lower()
                # (2026-12-19) "on horseback" is riding a horse, and so is "on her horse": a cowboy on horseback walked
                _mp2 = _mre2.sub(r"\bon (horse|camel|elephant|pony|dragon)back\b", r"riding a \1", _mp2)
                _mp2 = _mre2.sub(r"\b(?:on|upon|atop) (his|her|their|my) ((?:[a-z-]+ ){0,2}?(?:horse|pony|stallion|mare|steed|camel|elephant|dragon|griffin|pegasus|unicorn))\b", r"riding \1 \2", _mp2)
                _MOUNTS = r"(dragons?|wyverns?|griffins?|gryphons?|pegas(?:us|i)|phoenix(?:es)?|eagles?|horses?|ponies|pony|stallions?|mares?|unicorns?|camels?|elephants?|wolf|wolves|bears?|tigers?|dire ?wolf|stags?|elk|moose)"
                _mm2 = (_mre2.search(r"\b" + _MOUNTS + r"[- ]riders?\b", _mp2)
                        or _mre2.search(r"\b(?:rides?|riding|rode|mounted on|astride|saddles? up)\s+(?:on\s+)?(?:a|an|the|his|her|their|my)?\s*(?:[a-z-]+\s+){0,2}?" + _MOUNTS + r"\b", _mp2))
                if _mm2 and not getattr(spec.world, "platforms", False) and getattr(spec, "genre", "") != "factory":
                    _mount = _mm2.group(1).rstrip("s") if not _mm2.group(1).endswith(("ss", "us")) else _mm2.group(1)
                    _mount = {"ponie": "pony", "wolve": "wolf", "pegasi": "pegasus", "phoenixe": "phoenix", "dire wolf": "wolf", "direwolf": "wolf"}.get(_mount, _mount)
                    _flyer = _mre2.match(r"(dragon|wyvern|griffin|gryphon|pegasus|phoenix|eagle)", _mount)
                    if (spec.player.name or "").lower() != _mount:
                        # (2026-12-17) whoever the sentence put in the saddle is in the saddle: "a wizard rides a horse"
                        # was a horse alone, with three wizards walking about the village
                        try:
                            from app.game_export.bake import ensure_playable as _rep
                            from app.game_export.generate import guess_pattern as _rgp
                            _rn = (spec.player.name or "").lower().strip()
                            if _rn and _rn not in ("player", "hero", "rider", "man", "person") and _mount not in _rn:   # (2026-12-19) and on a mount that flies: a knight on a pegasus was a horse alone in the air
                                _rg = _rep(_rn, verbose=False)
                                if _rg and _rgp(_rn) == "biped":
                                    spec.player.rider, spec.player.rider_asset = _rn, str(_rg)
                        except Exception:
                            pass
                        spec.player.name = _mount
                        spec.player.asset = ""
                        spec.player.mode = "fly" if _flyer else "walk"
                        if _flyer:
                            spec.player.walk_speed, spec.player.run_speed = max(spec.player.walk_speed, 9.0), max(spec.player.run_speed, 18.0)
                            # (2026-12-19) a beast that carries somebody through the air is big enough to carry them
                            if spec.player.rider and _mount in ("dragon", "wyvern", "griffin", "gryphon", "phoenix", "eagle"):
                                job["_ridden_flyer_h"] = 3.6 if _mount in ("dragon", "wyvern") else 2.6
                        spec.entities = [e for e in spec.entities if _mount not in (e.name or "").lower() or e.behavior == "hostile"]
                        job.setdefault("notes", []).append(f"a rider is carried: you ride the {_mount}" + (" through the air" if _flyer else "")
                                                             + (f", the {spec.player.rider} in the saddle" if spec.player.rider else ""))
            except Exception as _mte:
                job.setdefault("notes", []).append(f"mount rule skipped: {_mte}")
            # A SEA BATTLE IS FOUGHT IN SHIPS (2026-10-06): "a pirate captain sails
            # across a stormy sea and sinks three enemy ships" was a lighthouse
            # keeper with a sword in a dark wood, no water, no ships. The hero
            # is the ship: it sails (rides the waterline) and fires its guns;
            # the enemy are ships on the same sea, and sinking them is the job.
            try:
                import re as _nre
                _np = (req.prompt or "").lower()
                # (2026-10-23) "a viking longship raids a foggy coast" stood a viking on a sand spit:
                # a longship is a ship, and a raid by one is sailed
                _longship = bool(_nre.search(r"\b(longships?|drakkars?|viking (?:ships?|boats?|fleet))\b", _np))
                # (2026-12-18) A RAID ON A PLACE IS MADE ON FOOT: "a viking rows a longship across a fjord and raids a
                # monastery for three golden chalices" was a sea battle with three enemy ships, and the monastery was
                # never entered. Where what is raided, looted or sacked is a place on land, the ship only brought
                # the raider there: the hero is the person, and what they came for is there to take
                _land_raid = bool(_nre.search(r"\b(?:raids?|loots?|plunders?|sacks?|pillages?|storms?|robs?)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}"
                                              r"(?:monaster(?:y|ies)|abbeys?|priory|church(?:es)?|chapels?|villages?|towns?|forts?|fortress(?:es)?|castles?|keeps?|temples?|halls?|farms?|settlements?|strongholds?)\b", _np))
                if _land_raid:
                    job["_land_raid"] = True
                    job.setdefault("notes", []).append("a raid on a place is made on foot: the ship brought the raider, the raider is the hero")
                if (not _nre.search(_BOARD_SHIP_RE, _np)     # (2026-12-14) a boarding is fought on a deck, on foot (below)
                        and not _land_raid
                        and (_nre.search(r"\b(sails?|sailing|naval|sea battle|ship battle|broadside|cannons?|sinks?|sinking|galleons?|frigates?|warships?|fleet|armada)\b", _np) or _longship)
                        and (_nre.search(r"\b(ships?|galleons?|frigates?|fleet|warships?|boats?|vessels?|navy|armada)\b", _np) or _longship)
                        and not _nre.search(r"\b(space|star|air|sky)\s?ships?\b", _np)
                        # (2026-10-22) "a paper boat sails down a rain gutter" was given three enemy
                        # ships to sink: sailing is not fighting; a battle says so
                        and _nre.search(r"\b(battles?|cannons?|sinks?|sinking|enem(?:y|ies)|fleet|armada|broadside|warships?|navy|naval|fights?|fighting|attacks?|raids?|plunder\w*|duel)\b", _np)
                        and not _nre.search(r"\b(paper|toy|model|origami|bath ?tub|rubber duck)\s+(?:boats?|ships?|sailboats?)\b", _np)
                        and getattr(spec, "genre", "") != "factory"):
                    from app.game_export.spec import ObjectiveSpec as _NOS, EntitySpec as _NES
                    spec.player.name = "longship" if _longship else "pirate ship"
                    spec.player.asset = ""
                    spec.player.mode = "swim"
                    spec.player.buoyant = True
                    spec.player.attack = "ranged"
                    spec.player.walk_speed = max(spec.player.walk_speed, 6.0)
                    spec.player.run_speed = max(spec.player.run_speed, 11.0)
                    spec.world.archetype = "archipelago"
                    if _nre.search(r"\b(storm\w*|tempest|squall|gale)\b", _np):
                        spec.world.weather = "rain"
                        if spec.world.sky == "night" and not _nre.search(r"\b(night|midnight|moon\w*|dark)\b", _np):
                            spec.world.sky = "overcast"      # a storm at sea is grey, not black
                    spec.player.height_m = 18.0               # a swimmer is sized by its length: a galleon
                    job["_naval"] = True                       # build_level lays out open sea and a deep lane
                    # (2026-12-14) the hero IS the ship: the planner's own "longship" prop, a library mesh that
                    # reads as a white car, floated in the fjord beside the built one
                    spec.entities = [e for e in spec.entities if not (e.behavior != "hostile" and _nre.search(
                        r"\b(longships?|drakkars?|ships?|boats?|galleons?|frigates?|vessels?)\b", (e.name or "").lower()))]
                    # palm islands in a sea that runs to the horizon (the flora's island
                    # biome ends the land at a shore), not a jungle round a pond
                    spec.world.flora = "palm island"
                    if _longship:   # (2026-10-23) a viking raid is on a northern coast: spruce and birch, not palms
                        spec.world.flora = "norse coast"
                    _wd = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
                    _nm = _nre.search(r"\b(\d+|two|three|four|five|six)\s+(?:enemy\s+|rival\s+|navy\s+|merchant\s+)?(?:ships?|galleons?|frigates?|boats?|vessels?)", _np)
                    _n = (int(_nm.group(1)) if _nm.group(1).isdigit() else _wd[_nm.group(1)]) if _nm else 3
                    _n = max(1, min(_n, 6))
                    spec.entities = [e for e in spec.entities if e.behavior not in ("hostile", "guard", "flee", "vehicle")
                                     and not _nre.search(r"\b(ships?|boats?|galleons?)\b", (e.name or "").lower())]
                    spec.entities.append(_NES(name="enemy ship", behavior="hostile", count=_n, speed=2.6, hp=4, height_m=10.0))   # (the runtime sizes a galleon itself; 10 is the schema's ceiling)
                    spec.objectives = [_NOS(kind="defeat", label="enemy ships", count=_n)]
                    job.setdefault("notes", []).append(f"sea battle: you sail the ship and fire its guns; {_n} enemy ships")
            except Exception as _ne:
                job.setdefault("notes", []).append(f"naval rule skipped: {_ne}")
            # A SHIP BOARDED (2026-12-14): "a pirate captain boards an enemy galleon, fights five sailors and steals
            # the treasure map" was a sea battle. To board is to fight on a deck: the hero stays on foot, the two
            # ships lie lashed together (the runtime builds them, BOARD), the crew is the sentence's count, and
            # what is stolen lies on their chart table
            try:
                _bp = (req.prompt or "").lower()
                if (_fre.search(_BOARD_SHIP_RE, _bp) and base_spec is None and getattr(spec, "genre", "") not in ("factory", "towerdefense")
                        and "objectives" not in (spec.locked or [])):
                    from app.game_export.spec import ObjectiveSpec as _BOS, EntitySpec as _BES
                    _bw = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
                    _bm = _fre.search(r"\b(\d+|two|three|four|five|six|seven|eight)\s+(?:[a-z-]+\s+)?(sailors?|marines?|soldiers?|guards?|pirates?|crew(?:m[ae]n)?|deckhands?|officers?|men|redcoats?)\b", _bp)
                    _bn = max(2, min(6, (int(_bm.group(1)) if _bm.group(1).isdigit() else _bw[_bm.group(1)]) if _bm else 4))
                    _bwho = (_bm.group(2) if _bm else "sailors")
                    _bwho = _bwho if _bwho.endswith(("s", "men")) else _bwho + "s"
                    _bbody = next((k for k in ("sailor", "fisherman", "bandit", "man") if (BACKEND_ROOT / "assets" / "library" / f"{k}_anim.glb").exists()), "man")
                    spec.entities = [e for e in spec.entities if e.behavior in ("guide", "companion")
                                     and not _fre.search(r"\b(ships?|galleons?|boats?|maps?|sailors?|crew)\b", (e.name or "").lower())]
                    spec.entities.append(_BES(name=_bbody, behavior="hostile", count=_bn, hp=3, role=_bwho.rstrip("s") if not _bwho.endswith("men") else None))
                    _bs = _fre.search(r"\b(?:steal(?:s|ing)?|tak(?:es?|ing)|seiz(?:es?|ing)|grabs?|captur(?:es?|ing)|recover(?:s|ing)?|find(?:s|ing)?)\s+(?:the|a|an|their|its|his|her)\s+((?:[a-z-]+\s+)?(?:maps?|charts?|chests?|treasure|gold|crown|logbook|orders|flag|key))\b", _bp)
                    _bobj = [_BOS(kind="defeat", label=_bwho, count=_bn)]
                    _bobj.append(_BOS(kind="collect", label=(_bs.group(1).strip() if _bs else "treasure map"), count=1))
                    _bobj.append(_BOS(kind="reach", label="your own deck", count=1))
                    spec.objectives = _bobj
                    spec.player.mode = "walk"
                    spec.world.archetype = "archipelago"
                    spec.world.flora = "palm island"
                    if spec.world.weather == "snow":
                        spec.world.weather = "none"
                    job["_boarding"] = True
                    job.setdefault("notes", []).append(
                        f"a ship boarded: two ships lashed side by side, {_bn} {_bwho} (played by the library's {_bbody}) on their deck, the {_bobj[1].label} on their chart table")
            except Exception as _be:
                job.setdefault("notes", []).append(f"boarding rule skipped: {_be}")
            # ZERO G IS FLOATING (2026-10-06): "an astronaut floats through a space
            # station in zero gravity" walked the corridors. Weightless, the hero
            # drifts: flight, slow, kept under the ceiling by the runtime.
            try:
                import re as _zre
                _zp = (req.prompt or "").lower()
                # (2026-10-22) "an astronaut repairs a broken satellite in orbit above the earth" stood
                # walking on nothing at the origin: outside in orbit is a spacewalk, and a spacewalk floats
                # (2026-10-26) "fixing a broken solar panel on the outside of a space station" walked 34 m under
                # the station with the camera in the astronaut's helmet: the outside of a station is a spacewalk
                _eva = (_zre.search(r"\b(in orbit|orbit(?:ing|s)? (?:the |above the )?(?:earth|planet|moon)|space ?walks?|spacewalking|eva|satellites?|"
                                    r"(?:on the )?outside (?:of )?(?:the |a |an )?(?:space ?station|station|ship|spacecraft|iss|hull)|"
                                    r"solar (?:panels?|arrays?|wings?) (?:on|of|outside) (?:the |a )?(?:space ?station|station|iss|satellite))\b", _zp)
                        and _zre.search(r"\b(astronauts?|cosmonauts?|spacem[ae]n|spacewom[ae]n|engineers?|technicians?|robots?|you)\b", _zp))
                if ((_zre.search(STATION_RE, _zp) and _zre.search(r"\b(zero[- ]?g(?:ravity)?|weightless\w*|floats?|floating|drifts?|drifting|microgravity)\b", _zp)) or _eva) \
                        and getattr(spec, "genre", "") != "factory" and (spec.player.mode or "walk") == "walk":
                    spec.player.mode = "fly"
                    spec.player.walk_speed = 2.4
                    spec.player.run_speed = 4.8
                    job.setdefault("notes", []).append("zero gravity: the hero floats (Space up, C down)")
            except Exception as _ze:
                job.setdefault("notes", []).append(f"zero-g rule skipped: {_ze}")
            # ONE TOMB IS ONE (2026-11-15): "a knight explores a sunken city to find a hidden tomb" came back
            # from the planner as collect 5 "a hidden tombs", the HUD reading "Collect 5 a hidden tombs" and
            # five glowing pickups for a building. A label never carries its article, and a single place the
            # sentence goes to find (a tomb, a shrine, a door, a spring) is reached, not gathered by fives
            try:
                for _o in spec.objectives:
                    _lb = (_o.label or "").strip()
                    _art = _fre.match(r"^(?:a|an)\s+(.+)$", _lb, _fre.I)
                    if _art:
                        _o.label = _lb = _art.group(1)
                    if _o.kind != "collect" or not _lb:
                        continue
                    _head = _lb.lower().split()[-1]
                    _sing = _head[:-1] if _head.endswith("s") and not _head.endswith("ss") else _head
                    if (_sing in ("tomb", "shrine", "door", "doorway", "garden", "spring", "observatory", "temple", "chapel", "vault",
                                 "cave", "grotto", "chamber", "crypt", "gate", "library", "city", "village", "lighthouse", "tower")
                            and _fre.search(r"\b(?:find|finds|finding|discover\w*|uncover\w*|locate\w*|reach\w*|seek\w*|search(?:es|ing)? for)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}" + _sing + r"\b", (req.prompt or "").lower())):
                        _words = _lb.split()
                        _words[-1] = _sing
                        job.setdefault("notes", []).append(f"collect {_o.count} '{_lb}' -> reach the {' '.join(_words)} (the sentence finds one)")
                        _o.kind, _o.label, _o.count, _o.asset = "reach", " ".join(_words), 1, None
                _rseen, _dd = set(), []
                for _o in spec.objectives:          # and once: a planner's own "reach hidden tomb" is the same step
                    _k = (_o.label or "").lower().split()[-1] if _o.kind == "reach" and (_o.label or "").strip() else None
                    if _k and _k in _rseen:
                        continue
                    if _k:
                        _rseen.add(_k)
                    _dd.append(_o)
                spec.objectives = _dd
            except Exception as _oe:
                job.setdefault("notes", []).append(f"one-place rule skipped: {_oe}")
            # NOTHING TO REACH THAT IS ALREADY IN HAND (2026-10-07): "finds the
            # missing diamond" ended on "reach the diamond" after collecting it.
            try:
                _got = [(o.label or "").lower().replace("the ", "").strip().split()[-1].rstrip("s") for o in spec.objectives if o.kind == "collect" and (o.label or "").strip()]
                _kept2 = []
                for _o in spec.objectives:
                    _w = (_o.label or "").lower().replace("the ", "").strip().split()
                    if _o.kind == "reach" and _w and _w[-1].rstrip("s") in _got:
                        job.setdefault("notes", []).append(f"'reach {_o.label}' dropped: it is collected already")
                        continue
                    _kept2.append(_o)
                spec.objectives = _kept2
            except Exception:
                pass
            # ONE KIND OF THING IS ONE STEP (2026-10-07): "searches for three clues"
            # came back as collect "clue 1", "clue 2", "clue 3", each its own
            # generated model (nine minutes of a build) and three steps where the
            # sentence had one. Collect steps whose labels differ only by a
            # trailing number are one step of that many.
            try:
                import re as _mre
                _merged, _seen = [], {}
                for _o in spec.objectives:
                    _m = _mre.match(r"^(.*?)[\s#_-]*(\d+)$", (_o.label or "").strip()) if _o.kind == "collect" else None
                    if _m and _m.group(1).strip():
                        _base = _m.group(1).strip()
                        if _base in _seen:
                            _seen[_base].count += max(1, _o.count or 1); continue
                        _o.label = _base if _base.endswith("s") else _base + "s"
                        _o.count = max(1, _o.count or 1)
                        _seen[_base] = _o
                    _merged.append(_o)
                if len(_merged) < len(spec.objectives):
                    job.setdefault("notes", []).append("numbered pickups merged: " + ", ".join(f"{o.count} {o.label}" for o in _merged if o.kind == "collect"))
                    spec.objectives = _merged
            except Exception as _me:
                job.setdefault("notes", []).append(f"pickup merge skipped: {_me}")
            # A PHOTOGRAPH IS OF SOMETHING (2026-10-25): "a scuba diver photographing sea turtles on a coral
            # reef" collected six glowing orbs called "photos". The step is the creatures themselves: each
            # one found is a picture taken (the runtime flashes and counts the shot)
            try:
                _ph = _fre.search(r"\b(?:photograph(?:s|ing|ed)?|snap(?:s|ping)?|film(?:s|ing)?|tak(?:es|ing) (?:photos|pictures|snapshots) of|shoot(?:s|ing) (?:photos|pictures) of)\s+"
                                  r"(?:the\s+|some\s+|wild\s+|rare\s+)?((?:sea |wild |snow |polar |giant |great |humpback |grey |gray |red |blue |manta )?[a-z]+s)\b", (req.prompt or "").lower())
                if _ph:
                    for o in spec.objectives:
                        if o.kind == "collect" and _fre.fullmatch(r"(?:photos?|pictures?|photographs?|snapshots?|shots?|images?)(?: of .*)?", (o.label or "").strip().lower()):
                            o.label = _ph.group(1)
                            job.setdefault("notes", []).append(f"pictures to take: {o.count} {o.label}, each one found is a photograph")
            except Exception as _phe:
                job.setdefault("notes", []).append(f"photo rule skipped: {_phe}")
            # A FLOCK IS HERDED (2026-10-26): "a shepherd herding sheep down a Scottish glen in the rain" stood
            # among sheep with nothing to do but reach a village. Herding is its own job: the flock shies from
            # you, and you drive it into the pen; the animals are the herd, not wanderers
            try:
                _hm = _fre.search(r"\b(?:herd(?:s|ing|ed)?|drov(?:e|ing)|driv(?:es|ing)|round(?:s|ing)? up|pen(?:s|ning)?|gather(?:s|ing)?)\s+(?:the\s+|a\s+|some\s+|his\s+|her\s+|their\s+)?(?:flock of\s+|herd of\s+)?(?:(\d+|two|three|four|five|six|seven|eight|nine|ten|twelve)\s+)?"
                                  r"(sheep|cattle|cows?|goats?|geese|ducks?|horses?|llamas?|alpacas?|reindeer|pigs?|chickens?|hens?|turkeys?|camels?|yaks?)\b", (req.prompt or "").lower()) \
                    or (_fre.search(r"\b(shepherds?|shepherdess|goatherds?|cowboys?|cowherds?|drovers?|gooseherds?|swineherds?)\b", (req.prompt or "").lower())
                        and _fre.search(r"\b(sheep|cattle|cows?|goats?|geese|pigs?|herds?|flocks?)\b", (req.prompt or "").lower()) and None)
                if _hm is None and _fre.search(r"\b(shepherds?|shepherdess)\b", (req.prompt or "").lower()) and _fre.search(r"\bsheep\b", (req.prompt or "").lower()):
                    # (2026-12-12) "a shepherd guides ten sheep down an alpine pass" asked for six: the
                    # count is the sentence's own wherever a number stands before the sheep
                    _hm = _fre.search(r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten|twelve)\s+(sheep)\b", (req.prompt or "").lower()) \
                        or _fre.search(r"(?:())(sheep)", "sheep")
                if _hm and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _HOS, EntitySpec as _HES
                    _an = _hm.group(2)
                    _an = {"cow": "cows", "cattle": "cows", "goat": "goats", "duck": "ducks", "horse": "horses", "llama": "llamas", "alpaca": "alpacas", "pig": "pigs",
                           "chicken": "chickens", "hen": "hens", "turkey": "turkeys", "camel": "camels", "yak": "yaks"}.get(_an, _an)
                    _wn = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12}
                    _nc = _hm.group(1)
                    _n = (int(_nc) if _nc and _nc.isdigit() else _wn.get(_nc or "", 0)) or 6
                    _one = {"sheep": "sheep", "geese": "goose", "reindeer": "reindeer"}.get(_an, _an.rstrip("s"))
                    spec.objectives = [o for o in spec.objectives if o.kind not in ("collect", "reach") or not _fre.search(_one[:4], (o.label or "").lower())]
                    spec.objectives = [_HOS(kind="herd", label=_an, count=max(2, min(_n, 12)))] + [o for o in spec.objectives if o.kind not in ("reach",)]
                    _have = [e for e in spec.entities if _fre.search(r"\b" + _one[:4], (e.name or "").lower())]
                    for e in _have:
                        e.behavior = "herd"; e.count = max(e.count or 1, _n + 2)
                    if not _have:
                        spec.entities.append(_HES(name=_one, behavior="herd", count=_n + 2, speed=1.6, height_m=library.default_height(_one)))
                    job.setdefault("notes", []).append(f"herding: drive {_n} {_an} into the pen; they shy from you")
            except Exception as _hre:
                job.setdefault("notes", []).append(f"herd rule skipped: {_hre}")
            # A FIND IS UNCOVERED (2026-10-26): "an archaeologist brushing sand off a buried statue in the
            # desert" was asked to "collect sand". The sand is what comes away; the job is the find. The
            # runtime's DIG lays it half sunk in a trench with a mound of sand over each part to brush off
            try:
                _dg = _fre.search(r"\b(?:brush(?:es|ing)?\s+(?:the\s+)?(?:sand|dust|dirt|earth|soil)\s+(?:off|from)|dig(?:s|ging)?(?:\s+up|\s+out)?|excavat\w+|unearth\w*|uncover\w*)\s+"
                                  r"(?:a|an|the|some)?\s*(?:(?:buried|ancient|old|stone|giant|great|lost|golden|huge|marble|fallen|dinosaur|mammoth)\s+){0,3}"
                                  r"(statue|fossils?|bones|skeleton|dinosaur|mummy|sarcophagus|mosaic|idol|pharaoh|relic|warrior|bust|colossus|sphinx)\b", (req.prompt or "").lower())
                if _dg and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _DOS
                    _fn = {"fossils": "fossil", "bones": "skeleton", "dinosaur": "dinosaur skeleton"}.get(_dg.group(1), _dg.group(1))
                    spec.objectives = [o for o in spec.objectives if not (o.kind == "collect" and _fre.search(r"\b(sand|dust|dirt|earth|soil|statues?|fossils?|bones?|relics?)\b", (o.label or "").lower()))]
                    spec.objectives = [_DOS(kind="repair", label="buried " + _fn, count=4)] + [o for o in spec.objectives if o.kind != "repair"]
                    spec.entities = [e for e in spec.entities if not _fre.search(r"\b(sand|dust|statues?|fossils?|skeletons?)\b", (e.name or "").lower())]
                    job.setdefault("notes", []).append(f"dig: uncover the buried {_fn}, four mounds of sand to brush off")
            except Exception as _dge:
                job.setdefault("notes", []).append(f"dig rule skipped: {_dge}")
            # A POTTER THROWS AT THE WHEEL (2026-10-26): "a potter throwing clay bowls on a wheel in a
            # hillside workshop" was asked to "collect clays" in a birch wood. The runtime's POTTERY stands
            # the shop beside the spawn with kick wheels in a row; the job is a pot thrown at each wheel
            try:
                _pl = (req.prompt or "").lower()
                _pt = _fre.search(r"\b(potters?|pottery|potteries|ceramicists?|potter'?s wheel|kick ?wheels?|throw(?:s|ing)?\s+(?:\w+\s+){0,3}(?:bowls?|pots?|vases?|jugs?|mugs?|cups?|jars?|urns?|pitchers?|plates?))\b", _pl)
                if _pt and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _POS
                    _ob = _fre.search(r"\b(bowls?|pots?|vases?|jugs?|mugs?|cups?|jars?|urns?|pitchers?|plates?)\b", _pl)
                    _th = _ob.group(1) if _ob else "pot"
                    _th = _th[:-1] if _th.endswith("s") else _th
                    _nm = _fre.search(r"\b(two|three|four|five|[2-5])\s+(?:\w+\s+){0,2}" + _th, _pl)
                    _n = ({"two": 2, "three": 3, "four": 4, "five": 5}.get(_nm.group(1)) or int(_nm.group(1))) if _nm else 3
                    _potw = r"\b(clays?|bowls?|pots?|vases?|jugs?|mugs?|cups?|jars?|urns?|pitchers?|plates?|wheels?|kilns?|workshops?|pottery|glaze\w*)\b"
                    spec.objectives = [o for o in spec.objectives if not (o.kind in ("collect", "reach", "repair") and _fre.search(_potw, (o.label or "").lower()))]
                    spec.objectives = [_POS(kind="repair", label=f"{_th}s on the wheel", count=_n)] + [o for o in spec.objectives if o.kind != "repair"]
                    spec.entities = [e for e in spec.entities if not _fre.search(_potw, (e.name or "").lower())]
                    job.setdefault("notes", []).append(f"pottery: the shop stands by the spawn; throw {_n} {_th}s, one on each kick wheel")
            except Exception as _pte:
                job.setdefault("notes", []).append(f"pottery rule skipped: {_pte}")
            # A SMITH FORGES AT HIS OWN ANVIL (2026-10-28): "a blacksmith forges a sword at the anvil in a
            # mountain village smithy" stood the smithy by the spawn and sent him 70 m off to "reach anvil" in
            # a wood. The work is at the forge: three heats, the blade drawn glowing from the coals and hammered
            # on the anvil till it dulls, then quenched in the barrel (runtime FORGE)
            try:
                _pl = (req.prompt or "").lower()
                # (2027-01-02) "a blacksmith's anvil" among the things of a market square made the wizard who stood there
                # forge three heats before the goblins he was told to defeat. The smith's things, named as things, are things
                _pl = _fre.sub(r"\b(?:black|sword)smith'?s'?\s+(?:anvils?|forges?|shops?|stalls?|hammers?|workshops?|houses?|tools?)\b", " ", _pl)
                if _fre.search(r"\b(blacksmiths?|smithy|smithies|swordsmiths?|forg(?:e|es|ing)\s+(?:an?\s+|the\s+)?(?:\w+\s+){0,2}(?:swords?|blades?|horseshoes?|axes?|daggers?|knives|knife))\b", _pl) \
                        and getattr(spec, "genre", "") != "factory" and not any(o.kind == "repair" for o in spec.objectives):
                    from app.game_export.spec import ObjectiveSpec as _FOS
                    _fw = r"\b(anvils?|forges?|smithy|swords?|blades?|bellows|hammers?|hearths?|coals?|iron|steel)\b"
                    spec.objectives = [_FOS(kind="repair", label="heats at the anvil", count=3)] + \
                        [o for o in spec.objectives if not (o.kind in ("collect", "reach") and _fre.search(_fw, (o.label or "").lower()))]
                    job.setdefault("notes", []).append("forge: the smithy by the spawn; three heats hammered on the anvil, then the quench")
            except Exception as _fge:
                job.setdefault("notes", []).append(f"forge rule skipped: {_fge}")
            # A WEATHER BALLOON IS LAUNCHED (2026-10-27): "a scientist launching a weather balloon" was asked to
            # collect "balloon components" and then to "reach balloon launch altitude" on foot. The sonde's parts
            # are gathered from round the base, then the balloon is filled at the launch shed and let go
            try:
                _pl = (req.prompt or "").lower()
                if _fre.search(r"\b(weather balloons?|radiosondes?|sounding balloons?|met balloons?)\b", _pl) and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _BOS
                    _balw = r"\b(balloons?|radiosondes?|sondes?|helium|launch\w*|altitude|instruments?|components?|parts?|weather|equipment|gear|supplies)\b"
                    spec.objectives = [o for o in spec.objectives if not _fre.search(_balw, (o.label or "").lower())]
                    spec.objectives = [_BOS(kind="collect", label="instrument parts", count=3), _BOS(kind="repair", label="weather balloon", count=1)] + \
                        [o for o in spec.objectives if o.kind not in ("collect", "repair")]
                    spec.objectives = [o for o in spec.objectives if not (o.kind == "reach" and _fre.search(r"\b(launch|site|altitude|sky)\b", (o.label or "").lower()))]
                    job.setdefault("notes", []).append("weather balloon: gather the sonde's parts round the base, then fill the balloon at the launch shed and let it go")
            except Exception as _wbe:
                job.setdefault("notes", []).append(f"weather balloon rule skipped: {_wbe}")
            # NOTHING TO PICK UP IN A FEELING (2026-10-25): "a monk ringing the great bell at the top of a
            # mountain monastery" was asked to "collect peace" as glowing orbs on the path. A collect step
            # whose thing is a feeling or an idea is not a thing to pick up; it goes
            try:
                _abs = [o for o in spec.objectives if o.kind == "collect" and _fre.fullmatch(
                    r"(?:inner |true |the )?(peace|harmony|serenity|calm|calmness|tranquil+ity|wisdom|enlightenment|courage|hope|love|joy|happiness|"
                    r"faith|balance|knowledge|memor(?:y|ies)|dreams?|inspiration|focus|clarity|mindfulness|kindness|gratitude|strength|spirit|energy|karma|blessings?|"
                    r"resonance|echo(?:es)?|vibrations?|silence|stillness|devotion|prayers?|meditation|chants?|sounds?|tones?)",
                    (o.label or "").strip().lower())]
                if _abs and len(_abs) < len(spec.objectives):
                    spec.objectives = [o for o in spec.objectives if o not in _abs]
                    job.setdefault("notes", []).append("not a thing to pick up: " + ", ".join(o.label for o in _abs))
            except Exception as _abe:
                job.setdefault("notes", []).append(f"abstract pickups skipped: {_abe}")
            # THE SENTENCE'S OWN GOALS (2026-10-07): "a little bee collects nectar
            # from flowers ... and brings it back to the hive" came back with no
            # objectives at all and played as an empty meadow. When the planner
            # writes none, the verbs say what they are: gather something, then
            # take it somewhere.
            try:
                import re as _ore
                if not spec.objectives and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _OBO
                    _op = (req.prompt or "").lower()
                    _wn = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twenty": 20}
                    _col = _ore.search(r"\b(?:collects?|collecting|gathers?|gathering|picks?|picking|finds?|finding|grabs?|forages?|foraging)\s+"
                                       r"(?:up\s+)?(?:(\d+|two|three|four|five|six|seven|eight|nine|ten|twenty)\s+)?(?:the\s+|some\s+|all\s+the\s+)?([a-z]+)", _op)
                    if _col and _col.group(2) not in ("up", "it", "them", "everything"):
                        _cn = _col.group(1)
                        _cc = (int(_cn) if _cn and _cn.isdigit() else _wn.get(_cn or "", 0)) or 8
                        spec.objectives.append(_OBO(kind="collect", label=_col.group(2), count=max(1, min(_cc, 20))))
                    _back = _ore.search(r"\b(?:brings?|bringing|carr(?:y|ies|ying)|takes?|taking|returns?|returning|flies|fly|gets?|heads?)\s+(?:it\s+|them\s+)?(?:back\s+)?(?:home\s+)?(?:to|into)\s+(?:the\s+|its\s+|his\s+|her\s+|their\s+)?([a-z]+)", _op)
                    if _back and _back.group(1) not in ("the", "a"):
                        spec.objectives.append(_OBO(kind="reach", label="the " + _back.group(1), count=1))
                    if not spec.objectives:
                        for _k, _l, _c in _sentence_goals(_op):
                            spec.objectives.append(_OBO(kind=_k, label=_l, count=_c))
                    if spec.objectives:
                        job.setdefault("notes", []).append("objectives read from the sentence's verbs: " + ", ".join(f"{o.kind} {o.label}" for o in spec.objectives))
            except Exception as _oe:
                job.setdefault("notes", []).append(f"verb objectives skipped: {_oe}")
            # YOU ARE THE GHOST (2026-10-22): "a ghost haunts a victorian mansion scaring the
            # guests at midnight" was played by a detective collecting clues. A sentence whose
            # subject is the ghost makes you the ghost: the guests are there to be scared off
            # (they flee you, a touch frightens them away), and nobody is a mystery to solve
            try:
                import re as _hre2
                _hp2 = (req.prompt or "").lower()
                _hm2 = _hre2.match(r"\s*(?:a|an|the|you are an?|play as an?)\s+(?:[a-z-]+\s+){0,2}?(ghosts?|spirits?|phantoms?|poltergeists?|spectres?|specters?|wraiths?|banshees?|apparitions?)\s+"
                                   r"(?:who\s+)?(haunts?|scares?|frightens?|spooks?|terrifies|terrorizes?|terrorises?|roams?|wanders?|drifts?|floats?|glides?|lurks?|rattles?|moans?)\b", _hp2)
                if _hm2 and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _HO2, EntitySpec as _HE2
                    _who = _hre2.search(r"\b(guests?|visitors?|tourists?|residents?|family|families|children|kids|villagers?|campers?|teenagers?|people|townsfolk|staff|servants?|investigators?|hunters?)\b", _hp2)
                    _who_n = (_who.group(1) if _who else "guests")
                    _who_n = {"family": "family members", "families": "family members", "children": "children", "kids": "kids", "people": "people", "staff": "staff", "townsfolk": "townsfolk"}.get(_who_n, _who_n if _who_n.endswith("s") else _who_n + "s")
                    _nm2 = _hre2.search(r"\b(\d+|two|three|four|five|six|seven|eight|ten)\s+" + _hre2.escape(_who_n.split()[0].rstrip("s")), _hp2)
                    _n2 = int(_nm2.group(1)) if _nm2 and _nm2.group(1).isdigit() else {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10}.get(_nm2.group(1), 6) if _nm2 else 6
                    spec.player.name = "ghost"
                    spec.player.asset = ""
                    spec.player.attack = "melee"
                    _body = "woman" if _hre2.search(r"\b(she|her|lady|woman|girl|bride|maid|queen|nun|widow)\b", _hp2) else "man"
                    # (2026-12-19) the planner's own guests go too: four of them stood still beside the four who flee, one on the ghost's own spot
                    _wstem = _hre2.escape(_who_n.split()[0].rstrip("s"))
                    spec.entities = [e for e in spec.entities if not _hre2.search(r"\b(ghosts?|spirits?|phantoms?|detectives?|clues?|" + _wstem + r"\w*)\b", (e.name or "").lower())
                                     and e.behavior not in ("hostile", "guard", "suspect")]
                    spec.entities.append(_HE2(name=_body, behavior="flee", count=_n2, speed=2.2, hp=1, height_m=1.75, role=("a " + _who_n.split()[0].rstrip("s"))))
                    spec.objectives = [_HO2(kind="defeat", label=_who_n, count=_n2)]
                    job["_haunter"] = True
                    job.setdefault("notes", []).append(f"you are the ghost: {_n2} {_who_n} to frighten away (they flee you; a touch sends them running)")
            except Exception as _hge:
                job.setdefault("notes", []).append(f"haunter rule skipped: {_hge}")
            # A SNOWBALL FIGHT IS THROWN (2026-10-22): "two kids have a snowball fight in a
            # snowy backyard" was a football goal and one giant snowball to score with. In a
            # snowball fight the hero throws (the runtime's ranged shot is a snowball), the
            # other side throws back, and a hit is the point
            try:
                import re as _sre2
                _sp2 = (req.prompt or "").lower()
                if (_sre2.search(r"\bsnow ?balls? (?:fights?|battles?|wars?)\b|\bthrow(?:s|ing)? snow ?balls?\b|\bsnow ?ball(?:s|ing)? (?:the|at)\b", _sp2)
                        and getattr(spec, "genre", "") != "factory"):
                    from app.game_export.spec import ObjectiveSpec as _SO2, EntitySpec as _SE2
                    _foe = _sre2.search(r"\b(kids?|children|friends?|siblings?|brothers?|sisters?|neighbou?rs?|elves|elf|penguins?|yetis?|snowmen|snowman|teams?)\b", _sp2)
                    _fname = {"children": "kid", "kids": "kid", "friends": "kid", "friend": "kid", "siblings": "kid", "teams": "kid", "team": "kid",
                              "brothers": "kid", "sisters": "kid", "neighbours": "kid", "neighbors": "kid", "elves": "elf", "snowmen": "snowman"}.get(_foe.group(1), _foe.group(1).rstrip("s")) if _foe else "kid"
                    _nf = 4
                    spec.player.attack = "ranged"
                    spec.entities = [e for e in spec.entities if e.behavior in ("guide",) or not _sre2.search(r"\b(kids?|child\w*|snowballs?|elf|elves)\b", (e.name or "").lower())]
                    spec.entities.append(_SE2(name=_fname, behavior="hostile", count=_nf, speed=2.0, hp=1, height_m=1.0))
                    spec.objectives = [_SO2(kind="defeat", label="snowball hits", count=_nf)]
                    job["_snowfight"] = True
                    job.setdefault("notes", []).append(f"a snowball fight: you throw (F), {_nf} on the other side throw back; hit each of them")
            except Exception as _sne:
                job.setdefault("notes", []).append(f"snowball rule skipped: {_sne}")
            # A GHOST IS CAUGHT, NOT PICKED UP (2026-10-07): "a ghost hunter
            # captures five ghosts in a foggy graveyard with a lantern" made the
            # ghosts glowing orbs to collect while three pale figures wandered.
            # The ghosts drift away from you and the lantern's beam catches them.
            try:
                import re as _gre2
                _gp2 = (req.prompt or "").lower()
                _gm = _gre2.search(r"\b(?:captures?|capturing|catch(?:es|ing)?|traps?|trapping|banish(?:es|ing)?|exorcis\w*|hunts?|hunting)\s+"
                                   r"(?:(\d+|two|three|four|five|six|seven|eight)\s+)?(?:the\s+)?(ghosts?|spirits?|phantoms?|spectres?|specters?|wraiths?|poltergeists?)\b", _gp2)
                if _gm and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _GHO, EntitySpec as _GHE
                    _wd2 = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
                    _c2 = _gm.group(1)
                    _n2 = max(1, min((int(_c2) if _c2 and _c2.isdigit() else _wd2.get(_c2 or "", 0)) or 4, 8))
                    _word = _gm.group(2).rstrip("s") if not _gm.group(2).endswith("ss") else _gm.group(2)
                    spec.entities = [e for e in spec.entities if not _gre2.search(r"\b(ghosts?|spirits?|phantoms?|spectres?|specters?|wraiths?|poltergeists?)\b", (e.name or "").lower())]
                    spec.entities.append(_GHE(name=_word, behavior="flee", count=_n2, speed=1.6, hp=1, height_m=1.8, spectral=True))
                    spec.objectives = [_GHO(kind="defeat", label=_word + "s", count=_n2)] + [
                        o for o in spec.objectives if o.kind not in ("collect", "defeat") or not _gre2.search(_word, (o.label or "").lower())]
                    job["_hunt"] = True
                    job.setdefault("notes", []).append(f"ghost hunt: {_n2} {_word}s drift away from you; the lantern's beam catches them (F)")
                    # the one who hunts them is a ghost hunter, not the library's
                    # "hunter" in a modern catsuit (2026-10-07)
                    if _gre2.search(r"\b(ghost|spirit|paranormal|phantom)[ -]?(hunter|huntress|investigator|catcher)s?\b", _gp2) \
                            and (spec.player.name or "").lower() in ("", "hunter", "huntress", "man", "woman", "explorer", "detective", "ranger", "keeper"):
                        spec.player.name = "ghost hunter"
                        spec.player.asset = ""
            except Exception as _ghe:
                job.setdefault("notes", []).append(f"ghost hunt rule skipped: {_ghe}")
            # A RESCUE ENDS WHERE THEY ARE HELD (2026-10-07): "a knight climbs the
            # dragon's castle to rescue the princess" was planned as "collect 1
            # princess", a person picked up like a coin. The one to be rescued
            # waits at the end of the climb; whatever guards them is beaten on
            # the way; reaching them wins the game.
            try:
                import re as _cre2
                _cp2 = (req.prompt or "").lower()
                _cm = _cre2.search(r"\b(?:rescue|rescues|rescuing|save|saves|saving|free|frees|freeing)\s+(?:the|a|an|his|her|their)\s+([a-z]+)", _cp2)
                _place = _cre2.search(r"\b(castle|tower|keep|fortress|dungeon|temple|cave|lair|palace|prison|camp|fort)\b", _cp2)
                if _cm and _cm.group(1) not in ("day", "world", "village", "town", "city", "planet", "kingdom", "forest", "ship", "station") \
                        and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import ObjectiveSpec as _RSO, EntitySpec as _RSE
                    _who = _cm.group(1)
                    _goal = f"the {_who} at the {_place.group(1)}" if _place else f"the {_who}"
                    _keep = [o for o in spec.objectives if o.kind in ("defeat", "eliminate", "hunt", "survive")]
                    spec.objectives = _keep + [_RSO(kind="reach", label=_goal, count=1)]
                    spec.entities = [e for e in spec.entities if not _cre2.search(r"\b" + _who.rstrip("s") + r"", (e.name or "").lower())]
                    spec.entities.append(_RSE(name=_who, behavior="static", count=1, speed=0.0, height_m=1.7))
                    if not spec.win_text or "collect" in (spec.win_text or "").lower():
                        spec.win_text = f"You rescued the {_who}!"
                    job.setdefault("notes", []).append(f"rescue: the {_who} waits at the end; reaching them wins")
                # SEVERAL TO BRING DOWN (2026-12-10): "a firefighter rescues three cats from a burning
                # apartment block" read "Bring apartment block down from the burning window", with the cats
                # as three pickups lying in the street. A number of them is that many at the window, and the
                # ladder goes up once for each
                _WN = {"two": 2, "three": 3, "four": 4}
                _cn = _cre2.search(r"\b(?:rescue|rescues|rescuing|save|saves|saving)\s+(\d|two|three|four)\s+(?:(?:trapped|stranded|stuck|little|frightened|scared)\s+)?([a-z]+)", _cp2)
                if (_cn and not _cm and getattr(spec, "genre", "") != "factory"
                        and _cre2.search(r"\b(burning|on fire|ablaze|blaz\w+|in flames)\b", _cp2)
                        and _cre2.search(r"\b(buildings?|apartments?|blocks?|houses?|towers?|flats?|tenements?|hotels?|offices?|windows?|skyscrapers?)\b", _cp2)):
                    from app.game_export.spec import ObjectiveSpec as _RSO, EntitySpec as _RSE
                    _n = max(2, min(4, int(_cn.group(1)) if _cn.group(1).isdigit() else _WN[_cn.group(1)]))
                    _many = _cn.group(2)
                    _one = {"children": "child", "people": "person", "puppies": "puppy", "babies": "baby", "men": "man", "women": "woman"}.get(
                        _many, _many[:-1] if _many.endswith("s") and not _many.endswith("ss") else _many)
                    _keep = [o for o in spec.objectives if o.kind in ("defeat", "eliminate", "hunt", "survive")]
                    spec.objectives = _keep + [_RSO(kind="reach", label=f"the {['', '', 'two', 'three', 'four'][_n]} {_many}", count=1)]
                    spec.entities = [e for e in spec.entities if not _cre2.search(r"\b" + _one, (e.name or "").lower())]
                    spec.entities.append(_RSE(name=_one, behavior="static", count=_n, speed=0.0, height_m=library.default_height(_one) if hasattr(library, "default_height") else 1.7))
                    spec.win_text = f"All {['', '', 'two', 'three', 'four'][_n]} {_many} are down and safe!"
                    job.setdefault("notes", []).append(f"rescue: {_n} {_many} at the burning window; the ladder goes up once for each")
            except Exception as _rse:
                job.setdefault("notes", []).append(f"rescue rule skipped: {_rse}")
            # A WESTERN HAS A SHERIFF (2026-10-06): "a wild west sheriff stops
            # four bandits" was played by the ranger in a green field jacket
            # with a blade. The hero is the role the sentence names, dressed
            # for the frontier, and a frontier lawman carries a revolver.
            try:
                import re as _wre
                _wp = (req.prompt or "").lower()
                if _wre.search(WEST_RE, _wp) and getattr(spec, "genre", "") != "factory":
                    _wr = _wre.search(r"\b(sheriff|marshal|deputy|cowboy|cowgirl|gunslinger|outlaw|bandit|ranger)\b", _wp)
                    _role = _wr.group(1) if _wr else "cowboy"
                    if _role == "ranger":
                        _role = "cowboy"
                    # (2026-12-19) who rides is in the saddle already: "a cowboy rides a horse across the prairie" recast
                    # the horse as the cowboy, and the cowboy sat on a cowboy while the horse stood at the rail
                    if (spec.player.name or "").lower() != _role and not getattr(spec.player, "rider", None):
                        spec.player.name = _role
                        spec.player.asset = ""
                    if spec.player.attack != "ranged" and _wre.search(r"\b(sheriff|marshal|deputy|cowboy|cowgirl|gunslinger|outlaw|bandit)\b", _role):
                        spec.player.attack = "ranged"
                    if not spec.grade or spec.grade == "none":
                        spec.grade = "golden"
                    # the world is desert round a frontier street: named "town" it was
                    # dressed with the city kit, brick apartment blocks round the saloon
                    spec.world.name = "frontier desert"
                    spec.world.scatter = []
                    # horses tied at the rails: a frontier street is not empty (2026-10-06)
                    if not any("horse" in (e.name or "").lower() for e in spec.entities):
                        from app.game_export.spec import EntitySpec as _WES
                        spec.entities.append(_WES(name="horse", behavior="static", count=3, speed=0.0, height_m=1.7))
                    job.setdefault("notes", []).append(f"frontier town: the {_role}, a six-shooter, a dirt main street")
            except Exception as _we:
                job.setdefault("notes", []).append(f"western rule skipped: {_we}")
            # A CANDY LAND IS MADE OF SWEETS (2026-10-06): the runtime builds the
            # lollipops, canes, gumdrops and the cupcake staircase itself; the
            # planner's job is the light (pastel sky), no meadow grass or oak
            # wood, a hero who can jump, and no separate "cupcake" mesh to
            # generate for four minutes and then skip.
            try:
                import re as _cre
                _cp = (req.prompt or "").lower()
                if _cre.search(r"\b(candy ?land|candyland|candy (?:world|kingdom|island|forest|planet|village|meadow)|sugar ?land|"
                               r"sweets? (?:land|world|kingdom)|gumdrops?|lollipops?|cupcakes?|gingerbread|cotton candy)\b", _cp) \
                        and getattr(spec, "genre", "") != "factory":
                    from app.game_export.spec import PaletteSpec as _CPS
                    spec.world.palette = _CPS(sky="#ffc4e4", fog="#ffe2f2", sun_color="#fff2dc")
                    spec.world.fog_density = min(spec.world.fog_density or 0.3, 0.12)   # sugar air, not a fog bank
                    spec.world.ground_color = [0.70, 0.93, 0.78]
                    spec.world.grass = False
                    spec.world.scatter = []
                    spec.world.weather = "none"
                    spec.world.sky = "day"
                    spec.player.jump = True
                    spec.entities = [e for e in spec.entities
                                     if not _cre.search(r"\b(cupcakes?|lollipops?|gumdrops?|candy canes?|donuts?|sweets?)\b", (e.name or "").lower())]
                    job.setdefault("notes", []).append("candy land: lollipop trees, gumdrops and a cupcake staircase, built in the runtime")
            except Exception as _ce:
                job.setdefault("notes", []).append(f"candy rule skipped: {_ce}")
            # A GARDEN HAS NO DEER IN IT (2026-10-06): "a cute cartoon gardener
            # picks carrots ... in a sunny vegetable garden" was cast three deer
            # wandering the beds. Big wild animals the sentence never named
            # leave a garden; if nothing is left pottering about, a cat is.
            try:
                import re as _gre
                _gp = (req.prompt or "").lower()
                if _gre.search(r"\b(gardens?|gardener|gardening|allotments?|veg(?:etable|gie)? (?:patch|plot))\b", _gp) \
                        and not _gre.search(r"\b(zen|rock|beer|sky|underwater|coral|japanese|palace|botanical) gardens?\b", _gp) \
                        and not _gre.search(r"\b(mars|martian|moons?|lunar|space|orbit\w*|asteroids?|planet)\b", _gp):   # (2026-12-18) no cat pads about on Mars
                    _BIG = ("deer", "elk", "moose", "horse", "bear", "wolf", "boar", "gazelle", "tiger", "gorilla", "stag")
                    _kept = [e for e in spec.entities
                             if not (e.behavior in ("wander", "follow", "flee")
                                     and any(_gre.search(r"\b" + b + r"s?\b", (e.name or "").lower()) for b in _BIG)
                                     and not _gre.search(r"\b" + _gre.escape((e.name or "").lower()) + r"s?\b", _gp))]
                    if len(_kept) != len(spec.entities):
                        job.setdefault("notes", []).append("garden: the wild animals the prompt never named were left out")
                    spec.entities = _kept
                    if not any(e.behavior == "wander" for e in spec.entities):
                        from app.game_export.spec import EntitySpec as _GES
                        spec.entities.append(_GES(name="cat", behavior="wander", count=1, speed=1.1, height_m=0.32))
            except Exception as _ge:
                job.setdefault("notes", []).append(f"garden rule skipped: {_ge}")
            if _reads_as_factory(req.prompt) and not _named_genre and getattr(spec, "genre", "") != "factory":
                spec.genre = "factory"
                job.setdefault("notes", []).append(
                    "genre held to factory: the prompt names a production system")
            # A TOWER DEFENCE IS HELD TO ITS SHAPE (2026-09-27). "Goblins march
            # down a road and I build archer towers" came out as a ten-second
            # survive timer with the player cast AS a goblin and nothing to
            # build. The build verb names the genre, so when the sentence has
            # it the game becomes one defend step, the attackers stay hostile,
            # and the hero is a defender with a bow.
            try:
                import re as _tdre
                from app.game_export.extractor import TD_WORDS, defended_noun
                from app.game_export.spec import EntitySpec, ObjectiveSpec
                _tp = (req.prompt or "").lower()
                if _tdre.search(TD_WORDS, _tp):
                    _old = next((o for o in spec.objectives if o.kind == "defend"), None)
                    _mw = _tdre.search(r"\b(\d+)\s+waves?\b", _tp)
                    _waves = max(3, min(int(_mw.group(1)) if _mw else ((_old.count if _old else 5) or 5), 8))
                    _what = (_old.label if _old and _old.label else "") or defended_noun(_tp)
                    spec.objectives = [ObjectiveSpec(kind="defend", label=_what, count=_waves)]
                    _foes = [e for e in spec.entities if e.behavior == "hostile"]
                    if not _foes:
                        spec.entities.append(EntitySpec(name="goblin", behavior="hostile", count=8, speed=2.2))
                        _foes = spec.entities[-1:]
                    for e in _foes:
                        e.speed = min(max(e.speed, 1.6), 2.8)    # a march, not a sprint: towers need time
                    _foe_names = {(e.name or "").lower().rstrip("s") for e in _foes}
                    if (spec.player.name or "").lower().rstrip("s") in _foe_names or not spec.player.name:
                        spec.player.name = "ranger"
                        spec.player.asset = ""
                    if spec.player.attack == "none":
                        spec.player.attack = "ranged"
                    job.setdefault("notes", []).append(
                        f"tower defence: hold the {_what} through {_waves} waves; T raises a tower")
            except Exception as _tde:
                job.setdefault("notes", []).append(f"tower defence rule skipped: {_tde}")
            # A MYSTERY IS A DEDUCTION (2026-09-29). "A murder at the manor:
            # question the suspects and name the killer" came out as collect five
            # orbs and walk to a beacon. A whodunit has clues that say what the
            # killer is like, suspects who show you what they are like, and one
            # name to say out loud. The case itself is dealt by the runtime from
            # the seed; this casts the people and sets the two steps.
            try:
                import re as _myre
                from app.game_export.extractor import MYSTERY_WORDS
                from app.game_export.bake import ensure_playable as _myep
                from app.game_export.spec import EntitySpec, ObjectiveSpec
                _mp = (req.prompt or "").lower()
                if _myre.search(MYSTERY_WORDS, _mp) and getattr(spec, "genre", "") != "factory" and not job.get("_haunter"):
                    _NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
                    _ms = _myre.search(r"\b(\d+|two|three|four|five|six)\s+suspects\b", _mp)
                    _nsus = max(3, min(5, int(_NUM.get(_ms.group(1), _ms.group(1))) if _ms else 4))
                    _mc = _myre.search(r"\b(\d+|two|three|four)\s+clues\b", _mp)
                    _nclue = max(2, min(4, int(_NUM.get(_mc.group(1), _mc.group(1))) if _mc else 3))
                    _crime = ("the thief" if _myre.search(r"\b(thief|theft|stole|stolen|robbery|missing)\b", _mp)
                              else "the killer")
                    # the people the sentence names come first, then the setting's usual cast
                    _ROLE_WORDS = ("butler", "maid", "gardener", "cook", "chef", "chauffeur", "driver",
                                   "doctor", "nurse", "priest", "vicar", "banker", "baker", "captain",
                                   "engineer", "pilot", "medic", "professor", "heir", "heiress", "widow",
                                   "widower", "nephew", "niece", "lawyer", "colonel", "actress", "actor",
                                   "singer", "mayor", "sheriff", "bartender", "blacksmith", "scientist",
                                   "conductor", "porter", "housekeeper", "secretary", "governess",
                                   "groundskeeper", "mechanic", "navigator", "stranger", "neighbour", "neighbor")
                    _roles = [w for w in _ROLE_WORDS if _myre.search(r"\b" + w + r"s?\b", _mp)]
                    if _myre.search(r"\b(manor|mansion|estate|country house|dinner|party|castle|house)\b", _mp):
                        _usual = ["butler", "gardener", "housekeeper", "chauffeur", "heir"]
                    elif _myre.search(r"\b(ship|station|space|colony|starship|spaceship|base)\b", _mp):
                        _usual = ["captain", "engineer", "medic", "pilot", "navigator"]
                    elif _myre.search(r"\b(train|express|carriage|railway)\b", _mp):
                        _usual = ["conductor", "porter", "banker", "actress", "doctor"]
                    elif _myre.search(r"\b(town|village|saloon|western|frontier)\b", _mp):
                        _usual = ["sheriff", "bartender", "blacksmith", "banker", "vicar"]
                    else:
                        _usual = ["neighbour", "business partner", "nephew", "stranger", "doctor"]
                    for w in _usual:
                        if len(_roles) >= _nsus:
                            break
                        if w not in _roles:
                            _roles.append(w)
                    _roles = _roles[:_nsus]
                    # each suspect is played by a different body the library already has
                    _BODY_FOR = {"chauffeur": "courier", "driver": "courier", "scientist": "scientist",
                                 "professor": "scientist", "doctor": "scientist", "medic": "scientist",
                                 "engineer": "engineer", "mechanic": "engineer", "captain": "explorer",
                                 "pilot": "explorer", "navigator": "explorer", "sheriff": "soldier",
                                 "colonel": "soldier", "gardener": "keeper", "groundskeeper": "keeper",
                                 "blacksmith": "keeper", "porter": "courier", "conductor": "courier"}
                    # clothed people only: "man" is the bare base body and "driver" is a car
                    _POOL = ["courier", "keeper", "scientist", "engineer", "explorer", "thug",
                             "hunter", "ranger", "detective", "soldier"]
                    _pl = (spec.player.name or "").lower().strip()
                    if not _pl or _pl in _roles or _pl in ("man", "woman", "person", "guide"):
                        spec.player.name = "detective"
                        spec.player.asset = ""
                        _pl = "detective"
                    _used = {_pl}
                    _sus = []
                    for r in _roles:
                        body = None
                        for cand in [_BODY_FOR.get(r)] + _POOL:
                            if cand and cand not in _used and (_myep(cand, verbose=False) or library.resolve(cand)):
                                body = cand
                                break
                        body = body or "courier"
                        _used.add(body)
                        _sus.append(EntitySpec(name=body, behavior="suspect", role="the " + r, count=1,
                                               speed=0.0, height_m=library.default_height(body), hp=3))
                    # the LLM's own suspects, and anyone it cast in a role now taken, give way
                    _rset = set(_roles)
                    _BYSTANDERS = {"man", "woman", "person", "people", "villager", "npc", "guest", "servant",
                                   "figure", "stranger", "suspect"}
                    spec.entities = [e for e in spec.entities
                                     if not (e.behavior in ("wander", "follow", "static")
                                             and (e.name or "").lower().rstrip("s") in _BYSTANDERS)
                                     and e.behavior != "suspect" and (e.name or "").lower().rstrip("s") != "suspect"
                                     and (e.name or "").lower().rstrip("s") not in _rset] + _sus
                    _clue_asset = None                # the runtime stands numbered evidence markers
                    spec.objectives = [ObjectiveSpec(kind="collect", label="clues", count=_nclue, asset=_clue_asset),
                                       ObjectiveSpec(kind="accuse", label=_crime, count=1)]
                    if not any(e.behavior == "hostile" for e in spec.entities):
                        spec.player.attack = "none"
                    job.setdefault("notes", []).append(
                        f"mystery: find {_nclue} clues, question {len(_sus)} suspects ("
                        + ", ".join("the " + r for r in _roles) + f"), and name {_crime}")
            except Exception as _mye:
                job.setdefault("notes", []).append(f"mystery rule skipped: {_mye}")
            # THE PLAYER IS THE CRAFT (2026-09-27). "Fly a fighter through an
            # asteroid field": the verb says what the player is, and it flies.
            _flown = False
            try:
                import re as _fre2
                from app.game_export.extractor import FLY_WORDS
                _fm = _fre2.search(FLY_WORDS, (req.prompt or "").lower())
                _space = bool(_fre2.search(r"\b(space|asteroids?|galaxy|stars?|orbit|planet|nebula|cosmic)\b", (req.prompt or "").lower()))
                _craft = " ".join(_fm.group(1).split()) if _fm else ""
                # a bare "ship" or "craft" flies only in space; on Earth it sails
                if _craft in ("ship", "craft") and not _space:
                    _fm = None
                # (2026-10-26) "a pilot flying the mail plane over snowy mountains" made the player the plane
                # and hovered it through a pine wood: a pilot named in the sentence flies it from the cockpit
                # (A PILOT FLIES THE PLANE, below, builds the biplane round them)
                if _fm and not _space and _fre2.search(r"plane|duster", _craft) and _fre2.search(
                        r"\b(pilots?|aviators?|aviatrix|airm[ae]n|postm[ae]n|mail ?carriers?|barnstormers?|flyers?|flying (?:doctor|vet)s?)\b", (req.prompt or "").lower()):
                    _fm = None
                if _fm and getattr(spec, "genre", "") != "factory":
                    if _craft == "fighter":                  # a bare word: say which kind
                        _craft = "space fighter" if _space else "fighter jet"
                    elif _craft in ("ship", "craft"):
                        _craft = "space" + _craft
                    if (spec.player.name or "").lower() != _craft:
                        job.setdefault("notes", []).append(f"you fly: the player is the {_craft}")
                    spec.player.name = _craft
                    spec.player.asset = ""
                    spec.player.mode = "fly"
                    if _space and spec.world.sky not in ("space",):
                        spec.world.sky = "space"
                    _flown = True
            except Exception as _fe:
                job.setdefault("notes", []).append(f"flying rule skipped: {_fe}")
            # THE PLAYER IS THE SHIP (2026-09-27). "Sail a pirate ship across the
            # ocean" cast a pirate on foot and gave him dry islands. A sentence
            # whose verb is sailing puts the player in the vessel it names; the
            # vessel is a swimmer, the swim rule gives the world its sea, and
            # the surface-vessel rule keeps the hull on the waterline.
            try:
                import re as _sre
                from app.game_export.extractor import SAIL_WORDS
                _sm = _sre.search(SAIL_WORDS, (req.prompt or "").lower())
                if _sm and not _flown and getattr(spec, "genre", "") != "factory":
                    _vessel = " ".join(_sm.group(1).split())
                    if (spec.player.name or "").lower() != _vessel:
                        job.setdefault("notes", []).append(
                            f"you sail: the player is the {_vessel}, not whoever is aboard")
                    spec.player.name = _vessel
                    spec.player.asset = ""
                    spec.player.mode = "swim"
                    spec.player.buoyant = True
                    # a hull does not swing a blade: it fires only if the
                    # sentence gave it guns, otherwise it outsails what hunts it
                    spec.player.attack = ("ranged" if _sre.search(
                        r"\b(cannons?|guns?|broadsides?|fire|shoot|battle|fight|war|navy|naval)\b",
                        (req.prompt or "").lower()) else "none")
            except Exception as _se:
                job.setdefault("notes", []).append(f"sailing rule skipped: {_se}")
            if _doc:
                try:
                    import re as _re2
                    # narrative intro: WORLD flavor + FEEL line from the doc
                    mW = _re2.search(r"WORLD:\s*(.+?)(?:\n[A-Z]{2,}|$)", _doc, _re2.S)
                    mF = _re2.search(r"FEEL:\s*(.+?)(?:\n[A-Z]{2,}|$)", _doc, _re2.S)
                    intro = " ".join(s.strip().replace("\n", " ")
                                     for s in ((mW.group(1) if mW else ""),
                                               (mF.group(1) if mF else "")) if s.strip())
                    # NO MARKDOWN ON THE CARD (2026-10-10): the design doc
                    # bolds its names, and a jungle's card read "the island
                    # of **Aethel**" to the player
                    intro = _re2.sub(r"(\*\*|__)(.+?)\1", r"\2", intro)
                    intro = _re2.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", intro)
                    intro = _re2.sub(r"`([^`]*)`", r"\1", intro).replace("**", "").strip()
                    if intro and not getattr(spec, "intro", None):
                        # WHOLE SENTENCES (2026-10-02): a hard cut at 280
                        # characters ended a castaway's card on "Lush jungle
                        # fringes the b". The intro keeps every sentence that
                        # fits; a first sentence too long alone ends on a word.
                        if len(intro) > 280:
                            sents = _re2.findall(r"[^.!?]+[.!?]+", intro)
                            kept = ""
                            for snt in sents:
                                if len(kept) + len(snt) > 280:
                                    break
                                kept += snt
                            intro = kept.strip() or (intro[:279].rsplit(" ", 1)[0] + "…")
                        spec.intro = intro
                except Exception:
                    pass
        # ── ABILITY VFX (2026-07-29): element aura inferred from the THEME —
        # deterministic keywords, and gated so it only fires when the
        # character concept is actually magical/elemental (a waterbender, a
        # fire dragon, a storm mage) — never bolted onto a plain knight.
        try:
            spec.player.vfx = _infer_vfx(
                (getattr(spec, "prompt", "") or "") + " " + req.prompt, spec.player.name or "")
        except Exception:
            pass
        # SWIM-MODE GUARD (2026-07-29): 'water bender' made the LLM cast
        # mode=swim — a no-collision hover that walks through mountains.
        # Swim is only legal when the prompt actually puts us IN water.
        try:
            _pl = req.prompt.lower()
            if spec.player.mode == "swim" and not any(
                    w in _pl for w in ("ocean", "underwater", "sea", "dive",
                                       "reef", "lake", "swim", "whale",
                                       "fish", "dolphin", "shark")):
                spec.player.mode = "walk"
        except Exception:
            pass
            job["title"] = spec.title
        # STYLE IS THE USER'S CHOICE (Phase 44): the studio's style chips set
        # it explicitly — the LLM never guesses it, so it's never wrong
        # ART DIRECTION IS NOW PROMPT-DRIVEN (2026-08-30). Style used to come
        # only from the studio dropdown, which defaults to Photoreal — so every
        # game built without touching that control shipped identical art
        # direction, and "they all look the same" was structurally true. The
        # extractor now picks one; an explicit user choice below still wins.
        # THE LOOK THE SENTENCE NAMES (2026-10-06): "a kawaii candy land" had
        # its planner's "cartoon" refused as unasked and fell to photoreal,
        # though the sentence asked for a look in so many words. When the
        # planner's pick is not the one asked for, the asked one is used.
        if not req.style and spec.style != "default" and not _style_asked(spec.style or "", req.prompt):
            _asked = next((st for st in ("kawaii", "anime", "pixel", "lowpoly", "sketch", "watercolor", "claymation",
                                         "noir", "storybook", "comic", "papercraft", "synthwave", "illustrated", "cartoon")
                           if _style_asked(st, req.prompt)), None)
            if _asked:
                job.setdefault("notes", []).append(f"art direction: {_asked} (the sentence asked for it)")
                spec.style = _asked
        if (not req.style and spec.style and spec.style != "default"
                and not _style_asked(spec.style, req.prompt)):
            job.setdefault("notes", []).append(
                f"art direction: photoreal (the planner suggested {spec.style}, but "
                f"the prompt did not ask for a look; pick a style in the studio to choose one)")
            spec.style = "default"
        if not req.style and spec.style and spec.style != "default":
            job.setdefault("notes", []).append(
                f"art direction: {spec.style} (your prompt asked for it. "
                f"Pick a style in the studio to override)")
        # THE SENTENCE OUTRANKS THE CHIP (2026-10-02). A style chip clicked
        # once stays selected for the session and rode every later build, so
        # "a dark horror forest" built after a cartoon game came out a cartoon
        # town. When a new prompt names a look itself (or asks for realism),
        # the prompt wins and the chip stands down for that build; a chip
        # still decides every prompt that names no look.
        _chip = req.style
        # THE SENTENCE'S OWN LOOK WINS THE PLANNER TOO (2026-10-07): "a
        # claymation snail races..." was built photoreal; the planner had said
        # default and nothing promoted the look the sentence named.
        if not _chip and base_spec is None:
            try:
                _said0 = _prompt_names_style(req.prompt)
                if _said0 and _said0 != "horror" and _said0 != (spec.style or "default"):   # a mood word is not a named look
                    job.setdefault("notes", []).append(
                        f"art direction: {'photoreal' if _said0 == 'default' else _said0} (your prompt names it; the planner said {spec.style or 'default'})")
                    spec.style = _said0
            except Exception:
                pass
        if _chip and base_spec is None:
            _said = _prompt_names_style(req.prompt)
            if _said and _said != _chip:
                job.setdefault("notes", []).append(
                    f"art direction: {'photoreal' if _said == 'default' else _said} (your prompt names it; "
                    f"the {_chip} chip stands down for this build)")
                _chip = None
                try:
                    spec.style = _said
                except Exception:
                    pass
        if _chip:
            try:
                spec.style = _chip            # pydantic validates the literal
            except Exception:
                job.setdefault("notes", []).append(
                    f"unknown style '{_chip}': kept {spec.style}")
        # A STYLE IS A GAME, NOT A COAT OF PAINT (2026-09-05). Every world we
        # made was a heightfield seen from a third-person follow camera, so
        # seventeen styles were seventeen paint jobs on ONE game — "always on
        # the same plane", exactly as the user put it. The games these looks
        # are named after are not all third-person: Limbo is a side-scroller,
        # Alto's Odyssey is a side-scroller, Tengami is a side-on pop-up book,
        # Monument Valley and the 2D-Zelda pixel lineage are overhead. Binding
        # a default CAMERA to the look changes what the game IS, not merely
        # how it is lit, and it costs nothing because the view presets have
        # existed all along and no style ever reached for one.
        #
        # Only a default: an explicit pick from the studio still wins below.
        _STYLE_VIEW = {
            "noir": "side",        # Limbo
            "comic": "side",       # panels read across
            "papercraft": "side",  # Tengami's folding pages
            "dunescape": "side",   # Alto's Odyssey
            # pixel no longer binds to overhead (2026-12-16): from above a castle, a town and a bamboo forest were
            # each fourteen metres of bare ground with the thing the sentence named out of frame. "top-down",
            # "overhead" and "2d" in the sentence still ask for it.
            # storybook no longer binds to overhead (2026-09-16): a "forest walk"
            # asked for storybook and got a top-down field of inked leaves
        }
        # A PAPER LOOK OWNS ITS SKY (2026-09-16). The illustration looks paint a
        # paper daylight over the world; on a prompt that asked for night
        # light they erase the one thing the prompt was about. The extractor
        # is told so; when it still picks one, the night wins.
        _PAPER = {"illustrated", "storybook", "watercolor", "dunescape", "papercraft"}
        _sky = str(getattr(spec.world, "sky", "") or "").lower()
        _wx = str(getattr(spec.world, "weather", "") or "").lower()
        # 2026-09-28: the same for a storm. "A lighthouse keeper on a stormy
        # island" asked for overcast and rain and got paper daylight over an
        # orange desert; the weather the sentence asked for outranks a look
        # the extractor chose on its own.
        # (2026-10-28) and a sunset: "a caravan ... to an oasis at sunset" was played in paper noon haze
        if not req.style and spec.style in _PAPER and (_sky in ("night", "dusk", "overcast", "sunset", "dawn", "sunrise") or _wx in ("rain", "storm", "snow")):
            _why = _sky if _sky in ("night", "dusk", "overcast", "sunset", "dawn", "sunrise") else _wx
            job.setdefault("notes", []).append(
                f"art direction: {spec.style} would paint daylight over {_why}; kept the weather with 'default' "
                "(pick a style in the studio to override)")
            spec.style = "default"
        _sv = _STYLE_VIEW.get(spec.style or "default")
        if (spec.style or "") == "pixel":
            import re as _pxre
            if _pxre.search(r"\b(top[- ]?down|overhead (?:view|camera)|bird'?s[- ]eye|2d|zelda[- ]?like|from above)\b", (req.prompt or "").lower()):
                _sv = "topdown"
        if _sv and not req.view:
            spec.view = _sv
            job.setdefault("notes", []).append(
                f"{spec.style} plays as a {_sv} game. This look's camera is "
                f"part of it (pick a view in the studio to override)")
        # A PLATFORMER PLAYS SIDE-ON, ON LEDGES (2026-09-27). "A 2D platformer
        # where a fox jumps between floating islands" came out as a third-person
        # walk over flat grass. The genre fixes the camera and the level: side
        # view, and floating islands along the lane with the pickups on them.
        try:
            import re as _pfre
            from app.game_export.extractor import PLATFORMER_WORDS
            if _pfre.search(PLATFORMER_WORDS, (req.prompt or "").lower()):
                spec.world.platforms = True
                # (2026-11-05) the lane is capped at 0.42 of the world: a 120 m world gave 50 m, and on some seeds
                # five islands and a level over in moments. 170 m is the 70 m lane the runtime asks for.
                spec.world.size_m = max(float(spec.world.size_m or 0), 170.0)
                if not req.view:
                    spec.view = "side"
                job.setdefault("notes", []).append(
                    "platformer: side view, floating islands along the lane, the pickups on them")
        except Exception as _pfe:
            job.setdefault("notes", []).append(f"platformer rule skipped: {_pfe}")
        if req.view:
            try:
                spec.view = req.view
            except Exception:
                job.setdefault("notes", []).append(
                    f"unknown view '{req.view}': kept {spec.view}")
        if req.grade:
            try:
                spec.grade = req.grade        # pydantic validates the literal
            except Exception:
                job.setdefault("notes", []).append(
                    f"unknown grade '{req.grade}': kept {spec.grade}")
        if req.locked is not None and base_spec is None:
            spec.locked = req.locked          # fresh build with locks pre-set
        # "a cat with 9 lives" → 9 HP: numbers the user wrote are game facts
        import re as _re9
        _m9 = _re9.search(r"(\d+)\s*lives\b", req.prompt.lower())
        if _m9:
            spec.player.hp = max(1, min(20, int(_m9.group(1))))
            job.setdefault("notes", []).append(
                f"{_m9.group(1)} lives → {spec.player.hp} HP")
        # SNOW IS BRIGHT: snowy scenes must have snow-colored ground — that's
        # what reflects the moonlight and makes winter nights luminous. The
        # LLM often picks a dark ground for "snowy night" and the whole scene
        # drowns (the too-dark Foxfire Quest, 2026-07-07).
        _snowy = (spec.world.weather == "snow"
                  or any(w in (spec.world.name or "").lower()
                         for w in ("arctic", "snow", "tundra", "winter")))
        if _snowy:
            g = spec.world.ground_color
            spec.world.ground_color = [g[0] + (0.78 - g[0]) * 0.8,
                                       g[1] + (0.80 - g[1]) * 0.8,
                                       g[2] + (0.86 - g[2]) * 0.8]
        # READABILITY FLOOR: no edit or extraction may produce a near-black
        # ground — "make it darker" should darken the MOOD (sky palette does
        # that), never drown the world. Applies to fresh builds AND edits.
        g = spec.world.ground_color
        _lum = 0.299 * g[0] + 0.587 * g[1] + 0.114 * g[2]
        if _lum < 0.14:
            k = 0.14 / max(_lum, 1e-3)
            spec.world.ground_color = [min(c * k, 1.0) for c in g]

        # LEVEL VARIETY: every FRESH build gets a new world layout (edits
        # keep their world). Pass an explicit seed to reproduce a level.
        # (2026-10-12: since 0508f77 this sat inside the dark-ground floor
        # above, so only a near-black ground drew a seed; every other game
        # was built on seed 7, the same trees, rocks and camps every time.)
        if base_spec is None:
            import random as _random
            spec.seed = req.seed if req.seed is not None else (locals().get("_build_seed") or _random.randint(1, 999_999))
        job["seed"] = spec.seed

        # THE HERO WEARS THE COLOUR THE SENTENCE GAVE (2026-12-30). "An astronaut in an orange spacesuit", "a wizard in
        # a purple robe", "a samurai in black armour": of twenty stated looks the detail benchmark found six, and
        # those by luck of the library's model. One garment that covers the body, with one colour, is worn: the
        # hero's cloth takes the colour and its skin and hair are left (armour: its metal only). A hat, a sash or a
        # coat over other clothes has no colour of its own yet and is left alone.
        if base_spec is None and req.player is None and not spec.player.tint:
            try:
                _hl = _fre.split(r"(?<=[.!?])\s+", (req.prompt or "").strip().lower(), maxsplit=1)[0]
                _cols = "|".join(sorted(_EDIT_COLOURS, key=len, reverse=True))
                _lk = _fre.findall(rf"\b(?:in|wearing|wears|dressed in|clad in)\s+(?:an?\s+|his\s+|her\s+|their\s+)?(?:(bright|dark|light|deep|pale)\s+)?({_cols})\s+"
                                   r"(space ?suit|wet ?suit|diving suit|flight suit|jump ?suit|suit|parka|robes?|armou?r|overalls|dungarees|dress|gown|uniform|kimono|tunic"
                                   r"|rain ?coat|trench ?coat|coat|jacket|hoodie|sweater|jumper|shirt|vest|poncho|trousers|pants|jeans|shorts|skirt|boots)\b", _hl)
                # (2026-12-31) a garment covers its own part of the body: blue overalls made the girl blue from her
                # boots to the top of her hair. Two garments named: the first is worn, the second is left.
                # (2027-01-02) what the model already wears in that colour is worn already: a chef "in a white coat" had the
                # white laid over his whites again, and it ran down one trouser leg
                if len(_lk) >= 1 and {"chef": "white"}.get((spec.player.name or "").lower()) == _lk[0][1] and not _lk[0][0]:
                    job.setdefault("notes", []).append(f"the hero's own model wears the {_lk[0][1]} {_lk[0][2]} the sentence gave")
                    _lk = []
                if len(_lk) >= 1:
                    _sh, _cn, _gm = _lk[0]
                    _hx = _EDIT_COLOURS[_cn]
                    if _sh in ("dark", "deep", "light", "pale"):
                        _rgb = [int(_hx[i:i + 2], 16) for i in (1, 3, 5)]
                        _rgb = [int(v * 0.6) for v in _rgb] if _sh in ("dark", "deep") else [int(v + (255 - v) * 0.45) for v in _rgb]
                        _hx = "#%02x%02x%02x" % tuple(_rgb)
                    spec.player.tint, spec.player.tint_name = _hx, ((_sh + " ") if _sh else "") + _cn + " " + _gm
                    spec.player.tint_part = "grey" if _gm.startswith("armo") else (None if _gm == "boots" else "cloth")
                    _gk = _gm.replace(" ", "")
                    _bands = (("overalls|dungarees", [0.07, 0.74]), ("wetsuit|divingsuit|flightsuit|jumpsuit|suit|uniform", [0.0, 0.88]),
                              ("robes?|kimono|gown|dress", [0.03, 0.88]), ("parka", [0.40, 0.88, 1]), ("raincoat|trenchcoat|coat|poncho", [0.30, 0.88, 1]),
                              ("tunic|jacket|hoodie|sweater|jumper|shirt|vest", [0.46, 0.88]), ("trousers|pants|jeans", [0.04, 0.53]),
                              ("shorts", [0.30, 0.53]), ("skirt", [0.26, 0.55]), ("boots", [0.0, 0.14]))
                    if not _gk.startswith(("armo", "spacesuit")):
                        for _bp, _bv in _bands:
                            if _fre.fullmatch(_bp, _gk):
                                spec.player.tint_band = _bv
                                break
                    job.setdefault("notes", []).append(f"the hero wears the {spec.player.tint_name} the sentence gave")
            except Exception as _hle:
                job.setdefault("notes", []).append(f"hero's colour skipped ({type(_hle).__name__})")
            # WHAT THE HERO WEARS ON THEIR HEAD AND CARRIES (2027-01-01). "A pirate captain in a red coat and a black
            # tricorn hat", "a knight carrying a silver shield", "a wizard with a wooden staff": the coat was worn and the
            # rest was dropped, nine of the eleven looks the detail benchmark still lost. Each is built on the hero's
            # own bones by the runtime (a cloak is the cloth cape's, which was already made; a sash is not made yet: a
            # ring round the waist stood off wide sleeves and armour like a hoop). A model that already has the thing in the colour that was said keeps its own;
            # a model that has one in another colour, or wears a helmet, is left as it is and nothing is claimed.
            try:
                _hl = _fre.split(r"(?<=[.!?])\s+", (req.prompt or "").strip().lower(), maxsplit=1)[0]
                _pn = (spec.player.name or "").lower()
                _has = {"explorer": {"hat": "brown"}, "archaeologist": {"hat": "brown"}, "detective": {"hat": "grey"}}.get(_pn, {})
                _covered = bool(_fre.search(r"sheriff|cowboy|cowgirl|explorer|archaeolog|wizard|witch|knight|soldier|astronaut|diver|beekeeper|firefighter"
                                            r"|miner|police|chef|viking|ninja|mountaineer|canyoneer|samurai|robot|king|queen|pilgrim|ronin", _pn))
                _gdefs = ((r"tricorn(?: hat)?", "tricorn", "#1d1b1e"), (r"straw hat|sun ?hat", "strawhat", "#d8b66a"), (r"fedora", "fedora", "#3b3a3e"),
                          (r"(?:cowboy |wide[- ]brimmed |leather |felt )?hat", "hat", "#6b4a2a"), (r"cloak|cape", "cloak", "#5a1f22"),
                          (r"shield", "shield", "#c4c8cf"), (r"(?:wooden |oak |gnarled |long )?staff", "staff", "#3a2616"))
                _cols = "|".join(sorted(_EDIT_COLOURS, key=len, reverse=True))
                _seen = set()
                if (spec.player.mode or "walk") == "walk" and not spec.player.rider:
                    for _grx, _gk, _gdef in _gdefs:
                        _m = _fre.search(rf"\b(?:an?|his|her|their)\s+(?:(?:old|worn|tattered|long|big|large|wide|round|heavy|battered)\s+)?(?:({_cols})\s+)?({_grx})\b", _hl)
                        _slot = "hat" if _gk in ("tricorn", "strawhat", "fedora", "hat") else _gk
                        if not _m or _slot in _seen:
                            continue
                        _seen.add(_slot)
                        _cn = _m.group(1)
                        _nm = ((_cn + " ") if _cn else "") + _m.group(2)
                        if _slot in _has:
                            if not _cn or _cn.replace("gray", "grey") == _has[_slot]:
                                spec.player.gear.append({"kind": _gk, "name": _nm, "worn": True})
                                job.setdefault("notes", []).append(f"the hero's own model wears the {_nm} the sentence gave")
                            continue
                        if _slot == "hat" and _covered:
                            continue
                        if _gk == "staff" and _fre.search(r"wizard|mage|sorcer|witch|warlock|druid|shaman", _pn) and (spec.player.attack or "none") != "none":
                            spec.player.gear.append({"kind": _gk, "name": _nm, "worn": True})     # a wizard who fights already holds one
                            continue
                        spec.player.gear.append({"kind": _gk, "name": _nm, "color": _EDIT_COLOURS[_cn] if _cn else _gdef})
                        job.setdefault("notes", []).append(f"the hero {'carries' if _gk in ('shield', 'staff') else 'wears'} the {_nm} the sentence gave")
            except Exception as _hge:
                job.setdefault("notes", []).append(f"hero's gear skipped ({type(_hge).__name__})")
            # (2026-12-30) a thing the runtime builds itself is not cast as a character: the planner listed "a wagon,
            # three barrels, a water tower" as entities, which were then played by whatever model carried the word
            # (the wagon by a car on its side) or sent to be generated. They are stood as props after the level is laid.
            try:
                _goal_words = " ".join(str(o.label or "").lower() for o in spec.objectives)
                _keep_e = []
                for _e in spec.entities:
                    _en = " ".join(str(_e.name or "").lower().split())
                    _is_prop = any(_k != "ship" and _fre.fullmatch(rf"(?:[a-z\-]+ ){{0,2}}{_rx}", _en) for _rx, _k, _r, _n in _NAMED_PROPS)
                    if _is_prop and _singular(_en.split()[-1]) not in _goal_words and (_e.behavior or "") not in ("hostile", "follow", "guide"):
                        continue
                    _keep_e.append(_e)
                spec.entities = _keep_e
            except Exception:  # noqa: BLE001
                pass

        # A CLIMBER IS DRESSED FOR WHERE HE CLIMBS (2026-10-14): the extractor
        # names the hero "climber", which the library has no figure for, so the
        # trapped canyon climber was played by the generic man
        if base_spec is None and (spec.player.name or "").lower().strip() in ("climber", "rock climber", "hiker", "canyoneer"):
            _pc = (req.prompt or "").lower()
            if _fre.search(r"\b(canyons?|slot|desert|sandstone|mesa|gorge|arches|utah)\b", _pc):
                spec.player.name = "canyoneer"
            elif _fre.search(r"\b(snow\w*|ice|icy|glacier|summit|peaks?|everest|alpine|mountain\w*|blizzard)\b", _pc):
                spec.player.name = "mountaineer"
        # A CANYON IS A GORGE (2026-10-03): "a red desert canyon" was read as
        # mesa country, stepped plateaus with no walls to walk between. The
        # word decides it, as with the volcano below.
        if (base_spec is None and _fre.search(r"\b(canyon|gorge|ravine)s?\b", (req.prompt or "").lower())
                and getattr(spec.world, "archetype", "plain") in ("plain", "mesa", "dunes", "peaks", "basin")):
            spec.world.archetype = "canyon"
        # A FROZEN LAKE IS THERE TO BE CROSSED (2026-10-03). "A penguin sliding
        # across a frozen lake" had no lake at all: water only came from a
        # layout region the model did not draw. A frozen lake or pond fills
        # the low ground with ice just over the path (the runtime draws it as
        # ice, proc/water.js), and the hills stand out of it as snowy banks.
        _frozen_ice = False
        if (base_spec is None and spec.world.water_level is None and spec.player.mode != "swim"
                and _fre.search(r"\b(frozen|icy|iced|ice)[ -](lake|pond|river|lagoon|bay|sea)s?\b|\bice rink\b",
                                (req.prompt or "").lower())):
            spec.world.water_level = 0.04
            _frozen_ice = True              # ice is ground: nothing swims on it (see below)
        # A VOLCANO IS A LANDFORM, NOT A PROP (2026-10-03). "Climb a smoking
        # volcano and escape the lava flows" came back as night-black alpine
        # peaks with a generated 'lava flow' statue standing on the ground.
        # The prompt's own words decide the landform here (the model reached
        # for peaks), and the runtime draws the lava, the cone, the smoke and
        # the ash itself (proc/volcano.js), so nothing is generated for them.
        _volc_words = r"\b(volcan\w*|lava|magma|erupt\w*|caldera)\b"
        _sea_words = r"\b(underwater|ocean|sea|reef|diving|island)\b"
        _ptl = (req.prompt or "").lower()
        if (base_spec is None and _fre.search(_volc_words, _ptl)
                and spec.world.sky != "space" and not _fre.search(_sea_words, _ptl)):
            spec.world.archetype = "volcano"
            _drawn = _fre.compile(r"\b(lava|magma|smoke|plume|erupt\w*|ember\w*|ash|volcano)\b", _fre.I)
            _gone = [e.name for e in spec.entities if _drawn.search(e.name or "")]
            if _gone:
                spec.entities = [e for e in spec.entities if not _drawn.search(e.name or "")]
                for ev in spec.events:
                    ev.then = [a for a in ev.then
                               if not (a.startswith("spawn:") and _drawn.search(a))]
                spec.events = [ev for ev in spec.events if ev.then]
            spec.world.scatter = [sc for sc in spec.world.scatter
                                  if not _drawn.search(Path(sc.asset).stem.replace("_", " "))]
            # under an ash sky: the low sun through smoke, never a black night
            spec.world.sky = "sunset"
            from app.game_export.spec import PaletteSpec as _PS
            _pv = spec.world.palette or _PS()
            if isinstance(_pv, dict):
                _pv = _PS(**_pv)
            _pv.sky, _pv.fog, _pv.sun_color = "#5e4a42", "#5e4a42", "#ffb27e"
            _pv.ambient = 0.28            # the lava lights the rock; the sky barely does
            spec.world.palette = _pv
            spec.world.ground_color = [0.19, 0.165, 0.15]    # basalt
            if spec.world.weather in ("snow", "rain"):
                spec.world.weather = "none"
            job.setdefault("notes", []).append(
                "volcano: lava runs in channels across your route, the cone smokes "
                "past the goal" + (f" (drawn by the world, not generated: {', '.join(_gone)})" if _gone else ""))
        # A CAVE THE SENTENCE NEVER NAMED IS NOT ONE (2026-10-22): "a florist explores a jungle
        # temple to find a hidden garden" came back with the planner's own archetype "cave", and
        # the jungle was a stone hall of crystals with the temple standing outside it
        # UNDER THE SEA IS UNDER THE SEA (2026-10-22). "A glowing jellyfish drifts
        # through an underwater cave" was planned as an archipelago named "cave":
        # a grass spit between two seas with lamp posts, the jellyfish nowhere,
        # because nothing downstream reads "underwater" out of the sentence unless
        # the world is named for it. A sentence set beneath the water, or about an
        # animal that only lives there, is the sea floor: the world is named
        # underwater (the water plane, the reef biome and the fog all key on it),
        # the landform a seabed, the hero swims.
        _undersea = bool(_fre.search(
            r"\b(underwater|undersea|under ?the ?(?:sea|ocean|waves)|beneath the (?:sea|ocean|waves|surface)|ocean floor|sea ?floor|sea ?bed"
            r"|coral reefs?|deep[- ]sea|kelp forests?|scuba|abyss\w*|sunlit shallows)\b", _ptl)
            or (_fre.search(r"\b(jellyfish|octop(?:us|i|uses)|squids?|seahorses?|sea horses?|stingrays?|manta rays?|clownfish|anglerfish|sea turtles?|narwhals?)\b", _ptl)
                and not _fre.search(r"\b(beach\w*|shore\w*|boat|ship|aquarium|island|on the surface|shallows|tide ?pools?|rock ?pools?|seaside|coast\w*|sand\w*|dunes?)\b", _ptl)))   # (2026-12-19) a beachcomber's jellyfish drifts in the shallows; the beachcomber is on the sand
        if (base_spec is None and _undersea and not getattr(spec.world, "platforms", False)
                # (the planner's own sky is no guide: it called the jellyfish's sea "space")
                and not _fre.search(r"\b(submarine base|space|planet|moon|mars)\b", _ptl)):
            if "underwater" not in (spec.world.name or "").lower():
                spec.world.name = ("underwater " + (spec.world.name or "reef")).strip()[:60]
            if getattr(spec.world, "archetype", "plain") in ("archipelago", "cave", "peaks", "volcano", "mesa"):
                spec.world.archetype = "basin"
            if spec.player.mode not in ("drive", "fly") or _fre.search(r"\b(submarine|sub)\b", _ptl):
                spec.player.mode = "swim"
            # (2026-10-25) a diver who WALKS the bottom walks it: "a deep sea diver walking on the ocean
            # floor" swam laps over the sand. Weighted boots, the floor under him, slow heavy steps
            if (_fre.search(r"\b(walk\w*|stroll\w*|trudg\w*|plod\w*|wad\w*|stomp\w*|step\w*)\b(?:\s+\w+){0,3}\s+(?:on|along|across|over)\s+the\s+(?:ocean|sea)[- ]?(?:floor|bed|bottom)|\b(?:sea|ocean)[- ]?(?:floor|bed|bottom)\b.{0,20}\bon foot\b|\b(diving helmet|brass helmet|hard[- ]hat diver|lead boots|weighted boots)\b", _ptl)
                    and spec.player.mode == "swim" and not _fre.search(r"\b(submarine|sub)\b", _ptl)):
                spec.player.mode = "walk"
                spec.player.walk_speed, spec.player.run_speed = 1.1, 1.7
                job["_seawalk"] = True
                job.setdefault("notes", []).append("on the sea floor: the diver walks the bottom in weighted boots, not swimming")
            if spec.world.sky in ("night", "space", "mars") and not _fre.search(r"\b(night|midnight|moonlit|dark|abyss\w*|deep[- ]sea)\b", _ptl):
                spec.world.sky = "day"
            # (2026-10-25) the creatures a sentence goes to see are there: one build of "a cave of glowing
            # jellyfish" came back from the planner with fifteen jellyfish, the next with none at all
            try:
                _seen = _fre.search(r"\b(jellyfish|octop(?:us|i|uses)|squids?|seahorses?|sea horses?|stingrays?|manta rays?|clownfish|anglerfish|sea turtles?|turtles?|dolphins?|whales?|sharks?|seals?|eels?)\b", _ptl)
                if _seen and not any(_fre.search(_seen.group(1).rstrip("s")[:6], (e.name or "").lower()) for e in spec.entities):
                    from app.game_export.spec import EntitySpec as _UES
                    _sk = _seen.group(1).lower()
                    _sk = {"octopi": "octopus", "octopuses": "octopus", "sea horses": "seahorse", "manta rays": "manta ray"}.get(_sk, _sk)
                    _sk = _sk if _sk.endswith("fish") or _sk in ("octopus",) else _sk.rstrip("s")
                    _many = _sk in ("jellyfish", "clownfish", "seahorse", "squid", "eel", "anglerfish")
                    spec.entities.append(_UES(name=_sk, behavior="wander", count=12 if _many else 3, speed=0.6 if _many else 1.4,
                                              height_m=library.default_height(_sk)))
                    job.setdefault("notes", []).append(f"the {_sk} the sentence came to see are in the water ({12 if _many else 3})")
            except Exception as _see:
                job.setdefault("notes", []).append(f"sea-creature rule skipped: {_see}")
            # (2026-10-25) the deep is dark: "a deep sea diver discovering a cave of glowing jellyfish" swam a
            # sunlit reef. Where the sentence goes deep, into the abyss, or to things that glow, the sunlight
            # is gone and what is seen is lit by the creatures themselves
            if _fre.search(r"\b(deep[- ]sea|deep ocean|abyss\w*|trench|midnight zone|twilight zone|biolumin\w*|glow\w*|luminous|luminescent|anglerfish)\b", _ptl):
                spec.world.sky = "night"
                spec.world.weather = "none"
                job.setdefault("notes", []).append("the deep: no sunlight comes down here; the creatures light it")
            job.setdefault("notes", []).append("under the sea: a seabed under the water, the hero swims")
        # A TOMB YOU GO DOWN INTO IS UNDERGROUND (2026-12-10): "an archaeologist descends into an egyptian
        # tomb by torchlight to find the golden sarcophagus past three traps" was open dunes at night with
        # a well where the sarcophagus should be. The tomb was only built when the sentence also said cave
        # or underground; a pharaoh's tomb, a burial chamber or the inside of a pyramid is under the ground
        _etomb = bool(_fre.search(r"\b(egypt\w*|pharaoh\w*|hieroglyph\w*|mumm(?:y|ies)|nile|sarcophag\w*|valley of the kings|tutankhamun|anubis)\b", _ptl)
                      and _fre.search(r"\b(tombs?|burial chambers?|sarcophag\w*|(?:inside|into|within|under|beneath)\s+(?:a\s+|an\s+|the\s+)?(?:great\s+|ancient\s+)?pyramid)\b", _ptl)
                      and not _fre.search(r"\b(outside|in front of|entrance to|at the foot of|museum|exhibit\w*)\b", _ptl))
        # (2026-12-19) "an archaeologist explores a desert tomb and finds four golden idols" was open dunes with a
        # wooden arch at the end: a tomb in the desert that somebody explores, enters or robs is that tomb too
        if not _etomb and _fre.search(r"\b(desert|dunes?|sands?|sahara|archaeolog\w*)\b", _ptl) \
                and _fre.search(r"\b(?:explor\w+|enters?|entering|inside|into|descends?|descending|raids?|robs?|loots?|delv\w+|search\w+|through)\b[^.]{0,40}\btombs?\b", _ptl) \
                and not _fre.search(r"\b(outside|in front of|entrance to|at the foot of|museum|exhibit\w*)\b", _ptl):
            _etomb = True
        if (getattr(spec.world, "archetype", "plain") == "cave" and not _etomb
                and not _fre.search(r"\b(caves?|caverns?|grottos?|grottoes|underground|subterranean|catacombs?|mines?|tunnels?|crypts?|lairs?|dens?)\b", _ptl)):
            spec.world.archetype = "plain"
            job.setdefault("notes", []).append("not a cave: the sentence names none")
        # A CAVE IS UNDERGROUND (2026-10-03). "Explore a glowing crystal cave
        # deep underground" built an open field at night under the stars. A
        # cave is its own landform: a tunnel through rock opening into
        # chambers, under a roof, lit by its crystals and the hero's lamp
        # (level.py carves it, proc/cave.js roofs and lights it).
        if (base_spec is None and getattr(spec.world, "archetype", "plain") not in ("volcano", "archipelago")
                and spec.world.sky != "space" and "underwater" not in (spec.world.name or "").lower()
                # (2026-12-14) a mine is underground too: "an abandoned gold mine" kept the planner's cave but none
                # of what makes it one here (a green floor under the roof)
                and (_etomb or _fre.search(r"\b(caves?|caverns?|grottos?|grottoes|underground|subterranean|catacombs?|"
                                           r"(?:gold|silver|coal|copper|iron|diamond|salt|tin|gem|crystal|abandoned|old|deep|dwarven|haunted|flooded|collapsing|lost)\s+mines?|"
                                           r"mine ?shafts?|mineshafts?|mine ?carts?|minecarts?|goldmines?)\b", _ptl))):
            spec.world.archetype = "cave"
            spec.world.sky = "night"
            spec.world.weather = "none"
            spec.world.water_level = None
            from app.game_export.spec import PaletteSpec as _PS2
            _pc = spec.world.palette or _PS2()
            if isinstance(_pc, dict):
                _pc = _PS2(**_pc)
            _pc.sky, _pc.fog, _pc.sun_intensity, _pc.ambient = "#05060a", "#080a10", 0.2, 0.12
            spec.world.palette = _pc
            spec.world.ground_color = [0.25, 0.24, 0.26]     # wet dark stone
            _rockish = _fre.compile(r"\b(stalactites?|stalagmites?|cave|cavern|rock wall)\b", _fre.I)
            spec.entities = [e for e in spec.entities
                             if not (e.behavior == "static" and _rockish.search(e.name or ""))]
            job.setdefault("notes", []).append(
                "cave: a tunnel through rock opening into chambers, under a roof, lit by its crystals")
        # THE LAND IS NOT A CAST MEMBER (2026-10-22): "a mars rover drives across red dunes"
        # spent minutes of image-to-3D on a 'dune' because the planner listed it as an
        # entity and the sentence names dunes. Landforms, weather and buildings are drawn
        # by the world itself; as entities they are dropped before anything is made
        try:
            import re as _lre
            _LAND = r"(dunes?|hills?|mountains?|peaks?|rivers?|lakes?|seas?|oceans?|waves?|clouds?|sky|skies|valleys?|canyons?|cliffs?|ridges?|buildings?|streets?|roads?|floors?|walls?|ground|islands?|forests?|woods|snow|ice|water|sand|rain|storms?|fog|mist|puddles?|debris|terrain|landscape|horizon|sun|moon|stars?|grass|meadows?|fields?|caves?|tunnels?)"
            _drop = [e.name for e in spec.entities if _lre.fullmatch(r"(?:\w+\s+)?" + _LAND, (e.name or "").lower().strip())
                     and e.behavior not in ("hostile", "guard", "vehicle", "suspect", "customer")]
            if _drop and "entities" not in (spec.locked or []):
                spec.entities = [e for e in spec.entities if e.name not in _drop]
                job.setdefault("notes", []).append("the land draws itself: " + ", ".join(sorted(set(_drop))) + " left to the world, not made as props")
        except Exception as _le:
            job.setdefault("notes", []).append(f"land rule skipped: {_le}")
        # (2026-12-12) a roof robbery's loot is something the library has, settled here before anything is made:
        # "pieces of gold" had a lump of gold generated on the spot by the fallback engine (the rule after the
        # planner's props, "A ROBBERY ON THE ROOFS", sets the rest)
        try:
            _rp0 = (req.prompt or "").lower()
            if (base_spec is None and _fre.search(r"\b(trains?|locomotives?|railways?|railroads?|steam engines?)\b", _rp0)
                    and _fre.search(r"\b(robb\w*|heists?|hold-?ups?|bandits?|outlaws?)\b", _rp0)):
                for _o0 in spec.objectives:
                    if _o0.kind == "collect" and not library.resolve((_o0.label or "").rstrip("s")):
                        _o0.label = "gold chests"
                spec.entities = [e for e in spec.entities if not _fre.search(r"\b(satchels?|strongbox\w*|safes?|loot|gold|chests?|money ?bags?)\b", (e.name or "").lower())]
        except Exception:
            pass
        # A TRAVERSE HAS ITS WORK (2026-12-12): "an astronaut drives a rover across the moon" came back as one
        # step, "reach the beacon", sixty metres off. Who drives a rover across the Moon is out to bring
        # stone home: three samples lie out on the plain (the library's own, nothing made), and the drive ends
        # back at the lander
        try:
            _mp = (req.prompt or "").lower()
            if (base_spec is None and "objectives" not in (spec.locked or []) and getattr(spec, "genre", "") not in ("factory", "racing", "towerdefense", "citybuilder")
                    and _fre.search(r"\b(moon|lunar)\b", _mp) and not _fre.search(r"\b(moon ?base|lunar base|orbit\w*|station|honeymoon|moonl\w+|full moon|mars)\b", _mp)
                    and _fre.search(r"\b(rovers?|moon ?bugg(?:y|ies)|lunar bugg(?:y|ies)|lunar roving vehicles?)\b", _mp)
                    and not any(o.kind in ("collect", "defeat", "escort", "deliver", "race", "photograph") for o in spec.objectives)
                    and library.resolve("rock sample")):
                from app.game_export.spec import ObjectiveSpec as _MNO
                spec.objectives = [_MNO(kind="collect", label="rock samples", count=3), _MNO(kind="reach", label="the lander", count=1)]
                job.setdefault("notes", []).append("a traverse across the Moon: three rock samples on the way, then back to the lander")
        except Exception as _mne:
            job.setdefault("notes", []).append(f"moon traverse rule skipped: {_mne}")
        # A CASTLE STORMED (2026-12-12): the fight is the guards the sentence counts, two on the bridge's end
        # and the rest in the ward; whoever is to be freed waits behind bars in the gaol at the keep, played by
        # the nearest person the library has (a king by the prince, named as the king over his head)
        try:
            _scp = (req.prompt or "").lower()
            if _fre.search(_STORM_CASTLE_RE, _scp) and base_spec is None and getattr(spec, "genre", "") not in ("factory", "towerdefense"):
                from app.game_export.spec import EntitySpec as _SCE, ObjectiveSpec as _SCO
                _wn2 = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
                # (2026-12-17) the count is the sentence's, whoever holds the castle: "storms a castle at night and
                # defeats three skeletons" fought four, called guards, because only guards and soldiers were counted
                _hos = [e for e in spec.entities if e.behavior == "hostile"]
                _fw = (_hos[0].name or "").lower().strip().replace("_", " ") if _hos else ""
                _fw = _fw[:-1] if _fw.endswith("s") and not _fw.endswith("ss") else _fw
                _fown = bool(_fw) and _fw not in ("guard", "soldier", "knight", "man", "person", "enemy", "sentry", "defender") \
                    and bool(_fre.search(r"\b" + _fre.escape(_fw), _scp))
                _gm = _fre.search(r"\b(\d+|two|three|four|five|six)\s+(?:[a-z-]+\s+)?(guards?|soldiers?|knights?|sentr(?:y|ies)|men-at-arms|defenders?"
                                  + (("|" + _fre.escape(_fw) + r"\w*") if _fown else "") + r")\b", _scp)
                _gn = max(1 if (_gm and _fown) else 2, min(6, (int(_gm.group(1)) if _gm and _gm.group(1).isdigit() else _wn2.get(_gm.group(1), 4)) if _gm else 4))
                if _hos:
                    _hos[0].count = _gn
                    spec.entities = [e for e in spec.entities if e.behavior != "hostile" or e is _hos[0]]
                else:
                    spec.entities.append(_SCE(name="knight", behavior="hostile", count=_gn, hp=3))
                _held = _fre.search(r"\b(?:free[sd]?|freeing|rescu\w+|sav(?:e|es|ing)|releas\w+|liberat\w+)\s+(?:the|a|an|his|her|their)\s+(?:[a-z-]+\s+)?(king|queen|princess|prince|prisoners?|captives?|hostages?|lord|lady|knight|wizard)\b", _scp)
                _lab = "the keep"
                if _held:
                    _who = _held.group(1).rstrip("s")
                    _body = {"king": "prince", "queen": "princess", "princess": "princess", "prince": "prince", "lord": "prince", "lady": "princess",
                             "knight": "knight", "wizard": "wizard"}.get(_who, "man")
                    if not library.resolve(_body):
                        _body = "man"
                    spec.entities = [e for e in spec.entities if not _fre.search(r"\b(king|queen|princess|prince|prisoners?|captives?|hostages?)\b", (e.name or "").lower()) or e.behavior == "hostile"]
                    spec.entities.append(_SCE(name=_body, behavior="static", count=1, role=f"the {_who}"))
                    _lab = f"the {_who} in the gaol"
                _fl = (_fw + ("s" if not _fw.endswith("s") else "")) if _fown else "guards"
                spec.objectives = [_SCO(kind="defeat", label=_fl, count=_gn), _SCO(kind="reach", label=_lab, count=1)]
                job.setdefault("notes", []).append(f"a castle stormed: over the drawbridge, {_gn} {_fl} at the gate and in the ward, " + (f"{_lab} to free" if _held else "the keep to take"))
        except Exception as _sce:
            job.setdefault("notes", []).append(f"storm rule skipped: {_sce}")
        # A SUMO WRESTLER IS A SUMO WRESTLER (2026-10-27): "a sumo wrestler pushes rivals out of the ring at
        # a tokyo tournament" was played by the explorer against five men in street clothes. The hero and
        # the rivals are rikishi, made once and shared; the runtime builds the ring (SUMO) and the bouts
        try:
            if _fre.search(r"\b(sumo|rikishi|yokozuna|dohyo)\b", (req.prompt or "").lower()) and base_spec is None and req.player is None:
                spec.player.name = "sumo wrestler"
                _hs = [e for e in spec.entities if e.behavior == "hostile"]
                for e in _hs:
                    e.name = "sumo wrestler"
                    e.count = max(1, min(int(e.count or 4), 5))
                if not _hs:
                    from app.game_export.spec import EntitySpec as _SES
                    spec.entities.append(_SES(name="sumo wrestler", behavior="hostile", count=4))
                job.setdefault("notes", []).append("sumo: the hero and the rivals are rikishi; bouts in a ring under its roof")
        except Exception as _sue:
            job.setdefault("notes", []).append(f"sumo rule skipped: {_sue}")
        stage("resolving assets")
        # SUBJECT IS THE HERO (2026-07-08): the prompt's own words outrank
        # the LLM's cast — "a wolf roaming the mountains" once played as a
        # FOX with a wandering wolf NPC. If the extracted player noun never
        # appears in the prompt, promote the first prompt noun that resolves
        # in the library (and drop its duplicate non-hostile entity).
        if base_spec is None and req.player is None and spec.player.name:
            _pl = spec.player.name.lower()
            # (2026-10-25) a food is not a creature: "a hot dog vendor" was played by a dog
            _ptext = _fre.sub(r"\b(hot|corn|chili) ?dogs?\b", "hotdogs", req.prompt.lower())
            _ptext = _fre.sub(r"\b(gummy|jelly) ?(bears?|worms?)\b", "sweets", _ptext)
            # A PROP IS NOT A HERO EITHER (2026-10-03): "explore a glowing
            # crystal cave" came back with the crystal as the player, a word
            # the prompt does contain, so the check above let it through and
            # the build failed with nothing to rig. A walking hero that is a
            # static thing is recast the same way.
            from app.game_export.generate import guess_pattern as _gp_hero
            _prop_hero = (spec.player.mode or "walk") == "walk" and _gp_hero(_pl) == "static"
            # (2026-10-07) a hero whose head noun is in the sentence is its subject:
            # "buddhist monk" for "a monk climbs a himalayan monastery" was recast to "monk"
            _head_in = bool(_pl.split()) and _pl.split()[-1] in _ptext.replace(",", " ").replace(".", " ").split()
            # (2026-10-25) the served are not the hero: "a hot dog vendor serving customers" was played by
            # a customer. When the sentence's people include someone who serves them, they are the subject
            _served = _pl.split()[-1].rstrip("s") in ("customer", "client", "patron", "shopper", "diner", "passenger", "guest") \
                and bool(_fre.search(r"\b(vendors?|sellers?|hawkers?|waiters?|waitress\w*|bartenders?|barista\w*|chefs?|cooks?|drivers?|clerks?|cashiers?|shopkeepers?|servers?|serv(?:e|es|ing))\b", _ptext))
            if (_pl not in _ptext and not _head_in) or _prop_hero or _served:
                _skip = {"firefly", "fireflies", "snowflake", "snowflakes",
                         "beacon", "beacons", "star", "stars",
                         "planet", "planets", "moon", "moons", "sun", "sky",
                         "customer", "client", "patron", "shopper", "diner", "passenger", "guest"}
                # WHAT YOU ESCAPE IS NOT YOU (2026-10-06): "escape a hungry t-rex
                # through a prehistoric jungle" promoted the t-rex, the prompt's
                # first body, to hero. The thing escaped, fled, outrun, hidden
                # from or chased by is the hunter; its words are not candidates.
                import re as _pre
                for _pm in _pre.finditer(r"\b(?:escape|escaping|escapes|flee|flees|fleeing|run from|running from|runs from|outrun|outrunning|"
                                         r"evade|evading|avoid|avoiding|hide from|hiding from|chased by|hunted by|pursued by|stalked by)\s+"
                                         r"(?:(?:a|an|the|from)\s+)?((?:[\w-]+\s+){0,2}[\w-]+)", _ptext):
                    for _pw in _pm.group(1).split():
                        _skip.add(_pw); _skip.add(_pw.rstrip("s"))
                cand = None
                # (2026-12-12) WHO WORKS OR ROBS A THING IS NOT THE THING: "a train robber leaps between the
                # carriages" came back one time in four with the hero 'player', and the first noun that
                # resolved was the train: you drove the locomotive. A noun that only says whose robber,
                # driver or guard it is, is not a candidate; the person is
                _ptoks = _ptext.replace(",", " ").replace(".", " ").split()
                _agent = r"^(?:robbers?|bandits?|thie(?:f|ves)|drivers?|conductors?|guards?|porters?|engineers?|firem[ae]n|inspectors?|stationmasters?|hoppers?|spotters?|captains?|pilots?|riders?)$"
                for _ti in range(len(_ptoks) - 1):
                    if _fre.match(_agent, _ptoks[_ti + 1]):
                        _skip.add(_ptoks[_ti]); _skip.add(_ptoks[_ti].rstrip("s"))
                        if _fre.match(r"^(?:robbers?|bandits?)$", _ptoks[_ti + 1]) and cand is None:
                            cand = "robber"
                for wd in ([] if cand else _ptoks):
                    w = (wd[:-3] + "y") if wd.endswith("ies") else \
                        (wd[:-1] if wd.endswith("s") and not wd.endswith("ss") else wd)
                    if w.endswith("'s"):
                        w = w[:-2]
                    if w in _skip or len(w) < 3:
                        continue
                    # A SUBJECT IS SOMETHING THAT CAN PLAY (2026-10-03): "a
                    # glowing crystal cave" cast the crystal, a prop, as the
                    # hero; nothing could rig it and the build failed. Only a
                    # body (a person, an animal, a vehicle) can be promoted.
                    from app.game_export.generate import guess_pattern as _gp_subj
                    # (2026-10-07) a crawler is a creature, though it has no legs to rig
                    if _gp_subj(w) == "static" and w not in ("snail", "slug", "worm", "caterpillar", "leech"):
                        continue
                    # (2026-12-14) or someone the thesaurus can cast: "an alchemist ... guarded by two skeletons" took the
                    # skeleton for its subject, the first noun the library knew by name
                    if library.resolve(w) or library.stand_in(w):
                        cand = w
                        break
                # A CREATURE THE SENTENCE NAMES IS MADE (2026-10-07): "a little bee
                # collects nectar" was played by the explorer: no bee in the library,
                # so the first noun that resolved won, and nothing did. An animal the
                # sentence is about is generated (once) rather than swapped for a man.
                if cand is None:
                    import re as _bre
                    for wd in _ptext.replace(",", " ").replace(".", " ").split():
                        w = wd[:-1] if wd.endswith("s") and not wd.endswith("ss") else wd
                        if w in _skip or len(w) < 3 or not _bre.match(r"^[a-z-]+$", w):
                            continue
                        # a verb is never the subject: "a snail races" cast a creature called "race"
                        if w in ("race", "run", "walk", "fly", "flie", "swim", "hunt", "climb", "collect", "chase", "find", "explore",
                                 "escape", "jump", "dive", "glide", "crawl", "hop", "sprint", "dash", "rescue", "save", "deliver"):
                            continue
                        # only an animal the lists name: the LLM's guess called "three" a beast
                        from app.game_export.generate import known_creature as _kc_subj
                        if _kc_subj(w):
                            cand = w
                            break
                # A PERSON THE SENTENCE NAMES IS MADE TOO (2026-10-24): "a jazz saxophonist playing on a
                # rainy new orleans street" was played by the explorer: no saxophonist in the library yet,
                # so the hero fell to "man". A word for a person by what they do is generated (once)
                if cand is None:
                    import re as _pre2
                    for wd in _ptext.replace(",", " ").replace(".", " ").split():
                        w = wd[:-1] if wd.endswith("s") and not wd.endswith(("ss", "ists")) else wd
                        w = w[:-1] if w.endswith("ists") else w
                        if w in _skip or len(w) < 5 or not _pre2.match(r"^[a-z-]+$", w):
                            continue
                        if (_pre2.search(r"(?:ist|ian|man|woman|keeper|maker|smith|monger|player|singer|dancer|drummer|fiddler|piper|busker|trumpeter|bugler|conductor|sailor|painter|chef|baker|tailor|cobbler|potter|weaver|vendor|seller|hawker|peddler|merchant|acrobat|juggler|clown|wrestler|boxer|fencer|gymnast|jockey|sprinter|skater|surfer|skier|runner|archer|golfer|matador|lifter)$", w)
                                # (a trade word is a person whatever the pattern guess: "vendor" read as a vending machine)
                                and (_gp_subj(w) == "biped" or _pre2.search(r"(?:vendor|seller|hawker|peddler|merchant|acrobat|juggler|clown|busker|monger)$", w))
                                and w not in ("christian", "guardian", "human", "woman", "man", "gentleman")):
                            cand = w
                            break
                if cand is None and _prop_hero:
                    cand = "explorer" if ("explor" in _ptext and library.resolve("explorer")) else "man"
                if cand and cand != _pl:
                    job.setdefault("notes", []).append(
                        f"hero cast corrected: '{cand}' is your prompt's subject "
                        f"(the AI said '{_pl}')")
                    spec.player.name = cand
                    spec.entities = [e for e in spec.entities
                                     if not (e.name.lower() == cand
                                             and e.behavior in ("wander", "follow"))]
        # A CARAVAN IS LED (2026-10-28): "a desert caravan leads camels across the dunes to an oasis" was
        # played by one camel walking alone. A caravan is a man in desert robes on foot with a string of
        # laden camels roped head to tail behind him; the runtime ties the string (CARAVAN)
        try:
            if base_spec is None and req.player is None and _fre.search(r"\b(caravans?|camel trains?)\b", (req.prompt or "").lower()) \
                    and _fre.search(r"\b(camels?|dromedar\w+)\b", (req.prompt or "").lower()):
                spec.player.name = "caravan leader"
                spec.entities = [e for e in spec.entities if (e.name or "").lower().rstrip("s") != "camel"]
                from app.game_export.spec import EntitySpec as _CES
                spec.entities.append(_CES(name="camel", behavior="follow", count=5))
                job.setdefault("notes", []).append("caravan: a robed leader on foot, five laden camels roped behind")
        except Exception as _cve:
            job.setdefault("notes", []).append(f"caravan rule skipped: {_cve}")
        # PLAYER CASTING (accuracy-first, like the video hero): explicit
        # override > the prompt's extracted subject > man. Falls through the
        # ladder with a visible note whenever the cast changes.
        want = (req.player or spec.player.name or "man").strip().lower()
        # (2026-11-04) a cat burglar is a thief: "a cat burglar escapes from a moon base" was played by a
        # half-metre house cat, and the bench's judge rightly found no burglar in it
        if not req.player and _fre.search(r"\bcat[- ]burglars?\b", (req.prompt or "").lower()):
            want = "burglar"
            spec.player.name = "burglar"
            spec.player.height_m = 1.75
        # THE HERO IS NOT THE MONSTER (2026-10-10): "zombie survival in an
        # abandoned shopping mall" made the player a zombie among the zombies
        # it was meant to hold out against. When the hero is the same kind as
        # a hostile in the world and the sentence does not ask to play as one,
        # the hero is a survivor: an ordinary person.
        try:
            _hostile = {(e.name or "").strip().lower() for e in spec.entities if e.behavior in ("hostile", "guard")}
            # (2026-10-22) a snowball fight is kids against kids: the other side is your own kind
            # (2026-10-25) and a duel, a joust or a showdown is between two of a kind: "a samurai duel in a
            # bamboo forest" made the samurai the enemy and the ranger the hero
            _duel = bool(_fre.search(r"\b(duels?|duell?ing|showdowns?|jousts?|jousting|rivals?|rivalry|sparring|spars?|one[- ]on[- ]one|face[- ]off|versus|vs\.?)\b", (req.prompt or "").lower()))
            if not req.player and want in _hostile and not job.get("_snowfight") and not _duel:
                import re as _re5
                _p5 = (req.prompt or "").lower()
                if not _re5.search(r"\b(play|playing) as an? " + _re5.escape(want) + r"|\byou are an? " + _re5.escape(want)
                                   + r"|\bas an? " + _re5.escape(want) + r"\b", _p5):
                    job.setdefault("notes", []).append(
                        f"hero cast: the {want}s are the enemy here, so the hero is a survivor")
                    want = "man"
                    spec.player.name = "man"
            # WHO YOU PLAY AGAINST IS NOT WHO YOU PLAY (2026-10-11): "score three
            # goals against a robot goalkeeper" made the player the robot. A hero
            # named only after "against" is the opponent; the hero is cast from
            # the sentence's other words (a match casts the soccer player).
            from app.game_export.generate import guess_pattern as _gp6
            if not req.player and want and _gp6(want) in ("biped", "quadruped"):   # a car racing other cars is still the car
                import re as _re6
                _p6 = (req.prompt or "").lower()
                _w6 = _re6.escape(want.split()[-1])
                if (_re6.search(r"\bagainst (?:a|an|the|some|two|three|four|\d+)?\s*(?:\w+\s+){0,2}" + _w6 + r"s?\b", _p6)
                        and not _re6.search(r"\b(?:play|playing) as an? (?:\w+\s+){0,2}" + _w6 + r"\b|\byou are an? (?:\w+\s+){0,2}" + _w6 + r"\b", _p6)):
                    job.setdefault("notes", []).append(f"hero cast: the {want} is the opponent, not the hero")
                    want = "man"
                    spec.player.name = "man"
        except Exception:  # noqa: BLE001
            pass
        from app.game_export.bake import ensure_playable
        from app.game_export.generate import guess_pattern
        # THE CAST HAS TO MATCH THE ART DIRECTION (2026-09-05). A photoreal
        # scanned human standing in a flat illustrated world is the same clash
        # that put low-poly trees in a photoreal one, and no material trick
        # fixes a silhouette. For the FLAT looks, a generic human is recast
        # from the blocky roster, which is drawn in the same language as the
        # scenery.
        #
        # Deliberately narrow. Only bare, interchangeable nouns are recast: a
        # "wizard", "samurai" or "detective" is a specific character the user
        # asked for by name and keeps its own mesh, because losing that
        # identity would be a worse bug than the style clash. Photoreal styles
        # are never touched.
        _FLAT_LOOKS = {"cartoon", "illustrated", "watercolor", "storybook",
                       "kawaii", "comic", "papercraft", "lowpoly"}
        _GENERIC_HUMAN = {"man", "woman", "person", "human", "guy", "girl",
                          "boy", "villager", "farmer", "traveller", "traveler",
                          "adventurer", "hiker", "settler", "trader", "guard",
                          "scout", "worker", "miner", "sailor", "wanderer",
                          "climber", "camper", "kid", "child"}
        _BLOCKY = ["blocky villager", "blocky adventurer", "blocky traveller",
                   "blocky farmer", "blocky scout", "blocky settler",
                   "blocky trader", "blocky worker", "blocky hiker"]
        try:
            # (2026-10-07) "a watercolor painting of a little girl" played a blocky
            # worker: a person with an outfit written for them is drawn in the
            # game's own look below ("toon girl"), where the look has one; the
            # blocky roster is for the faceted looks and for a bare "man"
            try:
                from app.asset_gen.reference import has_wardrobe as _hw2
                _drawn = spec.style in ("cartoon", "kawaii", "comic", "storybook", "watercolor") \
                    and _hw2((want or "").strip().lower()) and (want or "").strip().lower() not in ("man", "person", "human", "guy")
            except Exception:
                _drawn = False
            if (spec.style in _FLAT_LOOKS and not _drawn
                    and (want or "").strip().lower() in _GENERIC_HUMAN):
                _pick = _BLOCKY[int(spec.seed or 0) % len(_BLOCKY)]
                if library.resolve(_pick):
                    want = _pick
                    spec.player.anims = {
                        "idle": "idle", "walk": "walk", "run": "sprint",
                        "attack": "attack-melee-right", "die": "die",
                    }
                    job.setdefault("notes", []).append(
                        f"cast recast to the blocky {spec.style} look. A "
                        f"scanned human in a flat world is a style clash "
                        f"(name a specific character to keep a detailed one)")
        except Exception:  # noqa: BLE001
            pass
        # DRESSED FOR THE PROMPT (2026-09-16). The bare default bake ("man")
        # stands in briefs; a generic human in a photoreal world is recast to
        # a dressed character from the roster by the prompt's own words. A
        # named character keeps its name.
        try:
            # AN UNKNOWN HUMAN ROLE IS PLAYED BY THE ROSTER (2026-09-20). "a
            # moonlit forest walk" made the hero a "walker": not a generic
            # human, so this recast never fired, the library had no walker, and
            # the build went to image-to-3D generation and hung for an hour. A
            # human role the library cannot resolve is recast like a generic
            # one; generation stays for what it is for, a new creature.
            _w = (want or "").strip().lower()
            # (2026-10-25) a monarch, an admiral or a painted lady named with its butterfly is the insect, not a
            # king: "a monarch butterfly migrating across a field of milkweed" was played by the explorer
            _bf = _fre.search(r"\b(monarch|swallowtail|red admiral|admiral|painted lady|morpho|cabbage white|peacock|emperor)\s+(butterfl(?:y|ies)|moths?)\b", (req.prompt or "").lower())
            if _bf and (_w in (_bf.group(1), _bf.group(0), "explorer", "man", "person") or "butterfl" in _w or "moth" in _w):
                _w = "butterfly" if "butterfl" in _bf.group(2) else "moth"; want = _w; spec.player.name = _w
                spec.player.mode = "fly"
                job.setdefault("notes", []).append(f"hero: the {_bf.group(0)} is the insect, not a {_bf.group(1)}: a {_w}, flying")
            # (2026-10-25) the sentence's own words for its hero: "a tightrope walker" came back from the
            # planner as "walker" and was played by the ranger. A compound role the sentence names with
            # the planner's word as its head is that role
            # (2026-11-15) "a pirate captain" came back as "captain" and was the explorer in safari khaki
            _cm = _fre.search(r"\b((?:tightrope|high[- ]wire|street|hot dog|food|fruit|flower|ice cream|newspaper|market|fish|rope|wire|sword|fire|pirate)\s+" + _fre.escape(_w) + r")\b", (req.prompt or "").lower()) if _w and " " not in _w else None
            if _cm and not req.player and not library.resolve(_w):   # a "vendor" already made plays the hot dog vendor
                _w = _cm.group(1); want = _w; spec.player.name = _w
                job.setdefault("notes", []).append(f"hero: '{_w}', as the sentence names them")
            # (2026-09-30) "a samurai crossing a bamboo forest" was played by
            # the ranger: the samurai's static model is marked poor, so the
            # samurai counted as unknown, and "forest" matched before
            # "samurai" did. A character with a playable rig is known.
            _unknown_human = (bool(_w) and library.resolve(_w) is None
                              and not ensure_playable(_w, verbose=False)
                              and guess_pattern(_w) == "biped")
            # A ROLE WITH ITS OWN OUTFIT IS MADE (2026-10-06): "a superhero"
            # was recast as the explorer in safari khaki because no superhero
            # was in the library; a role the reference generator can dress is
            # generated (once) instead of handed a stand-in.
            _dressable = _w in ("superhero", "barista", "gardener", "chef", "nurse", "farmer", "pilot",
                                "waiter", "waitress", "bartender", "baker",
                                "sheriff", "marshal", "deputy", "cowboy", "cowgirl", "gunslinger", "outlaw",
                                # (2026-10-06) a child in a candy land was recast as the safari explorer
                                "child", "kid", "girl", "boy", "snowboarder", "skier", "surfer", "skateboarder",
                                "firefighter", "fireman", "firewoman",
                                "sailor", "fisherman", "miner", "mechanic", "astronaut", "pirate", "ninja",
                                # (2026-10-11) a blacksmith was the postman, a lifeguard the explorer
                                "blacksmith", "smith", "lifeguard", "gondolier", "gladiator", "conductor",
                                # (2026-10-24) "a jazz saxophonist" was the explorer in safari khaki: a musician is made
                                "saxophonist", "trumpeter", "violinist", "guitarist", "drummer", "pianist", "busker",
                                "musician", "singer", "fiddler", "cellist", "bagpiper", "accordionist", "harpist",
                                # (2026-10-25) a street vendor and a tightrope walker were the explorer and the ranger
                                "vendor", "street vendor", "hot dog vendor", "hawker", "acrobat", "tightrope walker", "funambulist", "juggler")
            try:                       # and any role the reference generator has an outfit for (2026-10-07)
                from app.asset_gen.reference import has_wardrobe as _hw
                _dressable = _dressable or (_hw(_w) and _w not in ("man", "woman", "person", "human", "guy", "boy", "girl", "walker"))
            except Exception:
                pass
            if (_w in _GENERIC_HUMAN | {"hero", "protagonist", "player", "you", "someone", "stranger", "visitor"} or _unknown_human) \
                    and spec.style not in _FLAT_LOOKS and not _dressable:
                _pw = (req.prompt or "").lower()
                _ROLES = [
                    # a sports sentence is about its sport: "score three goals against a
                    # robot goalkeeper" cast an engineer because of the robot (2026-09-27)
                    (r"\b(soccer|football|goals?|goalkeeper|goalie|pitch|striker|penalty|penalties|kick-?off)", "soccer player"),
                    # (2026-10-26) a craftsman at the bench is in their own clothes: a potter was the explorer in a
                    # safari hat, a bookbinder the lighthouse keeper in oilskins
                    (r"\b(potters?|pottery|ceramicists?|bookbinders?|bookbinding|printers?|weavers?|cobblers?|clockmakers?|watchmakers?|luthiers?|woodcarvers?|carpenters?|cabinetmakers?)\b", "man"),
                    # (2026-10-13) a canyon climber, a street racer and a paranormal
                    # investigator were the generic man, the hoodie and the detective
                    (r"\b(paranormal|ghost ?hunters?|demonologists?|haunting investigat\w*|investigators? of the (?:occult|supernatural))\b", "paranormal investigator"),
                    (r"\b(street rac\w*|racers?|drift\w*|tuner|car meet|getaway driver)\b", "street racer"),
                    (r"\b(canyoneer\w*|slot canyons?|rock climb\w*|lone climber|climber trapped|trapped climber)\b", "canyoneer"),
                    # a heist is played by a thief, not an explorer (2026-10-10)
                    # (2026-12-11) "a train robber leaps between the carriages of a steam train" was the explorer in
                    # a safari hat: whoever robs a train, a stagecoach or a frontier bank is the outlaw
                    (r"\b(train robber\w*|rob(?:s|bing)? (?:a |the )?(?:train|stagecoach)|stagecoach robber\w*|outlaws?|desperados?|bandits?|highwaym[ae]n)\b", "outlaw"),
                    (r"\b(heist|steal|stealing|thief|burglar|burgle|robbery|safecracker|sneak in|break in)", "burglar"),
                    # a cyberpunk runner wears a dark hoodie, not safari khaki (2026-10-11)
                    (r"\b(hacker|hacking|cyberpunk|netrunner|cyber ?city|neon city|dystopian city)\b", "thug"),
                    # a round of deliveries is the postman's; snow and winter dress the
                    # hero for the cold: a christmas delivery was the explorer in
                    # shorts in the snow (2026-10-10)
                    (r"\b(deliver\w*|parcels?|mail|letters?|presents|post ?office|postman|courier)\b", "postman"),
                    (r"\b(snow|snowy|snowfall|snowstorm|winter|wintry|christmas|xmas|arctic|alpine|ski|skiing|skier|blizzard|frozen|glacier|tundra|icy)\b", "mountaineer"),
                    # holding out against the dead is an ordinary person's game, in
                    # ordinary clothes, not the safari explorer's (2026-10-10)
                    (r"\b(zombies?|undead|apocalypse|outbreak|infected|survive|survival|survivor|shopping mall|mall)", "man"),
                    # magic is the wizard's: "a wizard's apprentice" was the lighthouse keeper (2026-10-11)
                    (r"\b(wizard\w*|sorcer\w*|apprentice|mage|magic\w*|spell ?books?|spells?|warlock|enchant\w*)\b", "wizard"),
                    (r"\b(haunt|ghost|manor|mansion|murder|mystery|detective|noir|crime|clue|relic|cursed|asylum)", "detective"),
                    (r"\b(vault|museum|jewel|diamond|loot|bank)", "burglar"),
                    # (2026-10-14) "a pilgrim walks through a misty bamboo forest to a
                    # hidden shrine" and "a wanderer crossing a red desert canyon" both
                    # hit "walk"/"wander" below and were the park ranger in a lime shirt
                    (r"\b(pilgrim\w*)\b", "pilgrim"),
                    # (the nomad was never committed: library.json names a file no clone has)
                    (r"(?=.*\b(desert|dunes?|sands?|sahara|canyon|oasis|caravan|wastelands?|badlands)\b).*\b(wander\w*|nomads?|drifters?|travell?ers?)\b", "wanderer"),
                    (r"\b(forest|wood|moor|wild|ranger|trail|mountain|hike|hunt|deer|elk|track|walk|walker|stroll|wander|gather|firefl)", "ranger"),
                    (r"\b(lab|laboratory|science|scientist|space|station|reactor|research|specimen)", "scientist"),
                    (r"\b(engine|machine|factory|robot|mech|repair|wrench|mine)", "engineer"),
                    # a period names its warrior before any battle word does: "a viking
                    # warrior" matched "war" and was the soldier with a pistol (2026-10-11)
                    (r"\b(viking|norse|fjord|longship|raid)", "viking"),
                    (r"\b(samurai|shogun|dojo|ronin)", "samurai"),
                    (r"\b(castle|kingdom|knight|medieval|dragon|sword|siege|joust)", "knight"),
                    (r"\b(war|battle|soldier|trench|army|enemy lines|patrol)", "soldier"),
                    (r"\b(lighthouse|harbour|harbor|coast|shore|storm|sea|island|lantern|beacon)", "keeper"),   # 2026-09-28: generated once, cast by the sea's words since
                    # a cafe's barista, a diner's waitress: not an explorer in safari khaki (2026-10-06)
                    (r"\b(barista|caf[eé]|coffee|diner|bistro|restaurant|waiter|waitress|bartender|baker|bakery)", "woman"),
                ]
                import re as _re4                      # _re3 is imported further down
                # a role the sentence names outright is that role, whatever
                # scenery words come first
                # (a plain "man" is the table's ordinary-clothes answer, not a role the
                # sentence named: counting it made every "man" hero un-recastable)
                _named_role = next((r for _, r in _ROLES if r == _w and r not in ("man", "woman")), None)
                _role = _named_role or next((r for pat, r in _ROLES if _re4.search(pat, _pw)), "explorer")
                # (2026-12-14) the nearest person to the word itself comes before the scenery's guess: an alchemist
                # in a haunted library was the detective and a doctor in the Andes the postman, with the wizard
                # and the scientist standing on the shelf
                if not _named_role:
                    _tk = library.stand_in(want) or (library.canonical(want) if library.canonical(want) != (want or "").lower().strip() else None)
                    if _tk and guess_pattern(_tk) == "biped":
                        _role = _tk
                        _said = (want or "").lower().strip()
                if library.resolve(_role) and _role != want:
                    job.setdefault("notes", []).append(
                        f"hero cast: '{want}' is played by the {_role}, dressed for this world "
                        f"(name a character in the prompt to choose)")
                    want = _role
                    spec.player.name = _role
        except Exception:  # noqa: BLE001
            pass
        # A LOG DRIVER IS A RIVERMAN (2026-10-24): "driver" in "a log driver riding timber down
        # a wild canadian river" was cast as a car and driven through the woods. The one who
        # rides the drive is a lumberjack on foot; the log rule below puts them on the log
        if _LOG_RIDE_RE.search((req.prompt or "").lower()) and library.resolve("lumberjack"):
            if want != "lumberjack":
                job.setdefault("notes", []).append(f"hero cast: '{want}' is played by the lumberjack: a log driver rides the logs, not a car")
            want = "lumberjack"
            spec.player.name = "lumberjack"
            spec.player.mode = "walk"
            spec.player.car_params = None
        cast = want
        pattern = guess_pattern(want)
        # A DOLPHIN IS A DOLPHIN'S LENGTH (2026-10-10): the planner sized the
        # reef's dolphin at 1.5 m, smaller than the reef fish that swam over it
        # and hid it from the camera. A swimmer the planner made much smaller
        # than its kind is sized by its kind (library.default_height: length).
        try:
            if pattern == "aquatic" and not req.player:
                _true = library.default_height(want)
                if _true > 1.0 and (spec.player.height_m or 0) < _true * 0.75:
                    spec.player.height_m = _true
        except Exception:  # noqa: BLE001
            pass
        # A DRAWN WORLD HAS A DRAWN HERO (2026-10-06): "a cute cartoon gardener
        # (not photorealistic)" played a photographed gardener in a cartoon
        # garden. In a toon, anime or clay game a person is made in that look,
        # once, under its own name ("toon gardener"); the role the runtime reads
        # (weapons, flight, the guide's lines) stays the plain one.
        # THE HERO IS THE SENTENCE'S WHOLE NAME FOR THEM (2026-12-10): "a mail carrier delivers five letters"
        # came back from the planner as a hero called "carrier", which the library does not know, so one
        # was made: a silver lump shaped like a van, lying on its side in the snow. Where the planner kept
        # only the last word of a two-word role the sentence uses, and the library knows the two-word role,
        # that is who is cast. And a mail carrier is the postman (his own model's head has no sides)
        try:
            _wl0 = (want or "").lower().strip()
            if _wl0 and " " not in _wl0:
                _cw = _fre.search(r"\b([a-z]+)[ -]" + _fre.escape(_wl0) + r"s?\b", (req.prompt or "").lower())
                if _cw and library.resolve(f"{_cw.group(1)} {_wl0}") and not (BACKEND_ROOT / "assets" / "library" / f"{_wl0}_anim.glb").exists():
                    want = f"{_cw.group(1)} {_wl0}"
                    spec.player.name = want
                    cast = want
                    pattern = guess_pattern(want)
                    job.setdefault("notes", []).append(f"hero named in full: '{want}' (the planner had kept only '{_wl0}')")
            _STANDIN = {"mail carrier": "postman", "letter carrier": "postman", "mailman": "postman", "postal worker": "postman", "postwoman": "postman"}
            # (2026-12-14) a hero the library lacks, with someone close to them on the shelf, is played by that one
            # (library.stand_in: a miner by the engineer in the hard hat, a pirate by the pirate captain), not
            # made on the spot by the fallback engine; the day the real one is in the library, they play themselves
            _wk = (want or "").lower().strip()
            if _wk and _wk not in _STANDIN and not (req.player_asset if hasattr(req, "player_asset") else None):
                _sk = library.stand_in(_wk) or (library.canonical(_wk) if library.canonical(_wk) != _wk else None)
                if _sk:
                    _STANDIN[_wk] = _sk
            if (want or "").lower().strip() in _STANDIN:
                job.setdefault("notes", []).append(f"'{want}' is played by the library's {_STANDIN[(want or '').lower().strip()]}")
                _stood_for = (want or "").lower().strip()
                want = _STANDIN[(want or "").lower().strip()]
                cast = want
                pattern = guess_pattern(want)
        except Exception as _hne:
            job.setdefault("notes", []).append(f"hero name rule skipped: {_hne}")
        _LOOK = {"cartoon": "toon", "kawaii": "toon", "comic": "toon", "storybook": "toon",
                 "watercolor": "toon", "anime": "anime", "claymation": "clay"}.get(spec.style or "")
        if (_LOOK and pattern == "biped" and want and not want.startswith(_LOOK + " ")
                and not want.startswith("blocky ")                     # the blocky roster is already drawn in a flat look
                and getattr(spec, "genre", "adventure") != "factory" and not (req.player_asset if hasattr(req, "player_asset") else None)):
            want = f"{_LOOK} {want}"
            job.setdefault("notes", []).append(f"hero drawn in the game's look: '{want}'")
        # vehicles DRIVE, flyers FLY, swimmers SWIM — all play as static
        # meshes (no rig); everything else needs the rigged+animated bake
        # A NAMED ROLE IS NOT ITS HEAD NOUN (2026-10-07): "buddhist monk", a role
        # with its own outfit written, resolved to the library's "monk" and was
        # baked under the new name: a friar's (and a broken) body in a
        # Himalayan monastery. A role with its own wardrobe and no mesh of its
        # own is made, not borrowed.
        _own_missing = False
        try:
            from app.asset_gen.reference import has_wardrobe as _hw3
            _lk = want.lower().strip().replace(" ", "_")
            _ld = BACKEND_ROOT / "assets" / "library"
            _own_missing = (" " in want.strip() and _hw3(want)
                            and not (_ld / f"{_lk}.glb").exists() and not (_ld / f"{_lk}_anim.glb").exists())
        except Exception:
            pass
        if _own_missing and pattern not in ("vehicle", "flying", "aquatic", "static"):
            player_glb = None
        elif pattern in ("vehicle", "flying", "aquatic", "static"):
            player_glb = library.resolve(want)
        else:
            # proc modules are code, not meshes — no rig bake to run
            _pre = library.resolve(want)
            player_glb = _pre if (_pre or "").startswith("proc:") \
                else ensure_playable(want, verbose=False)
        if (player_glb or "").startswith("proc:") and not library.proc_vehicle(want or ""):
            # sculpted module: authored in metres with named drive pivots.
            # The roadster is 1.135m tall; the camera band derives from this.
            spec.player.asset = player_glb
            spec.player.height_m = 4.4 if player_glb == "proc:locomotive" else 1.15   # a locomotive to its chimney top
            spec.player.mode = spec.player.mode or "drive"
            job.setdefault("notes", []).append(
                f"hero is a sculpted proc module ({player_glb}). Wheels steer "
                "and spin on real pivots (img2threejs lane)")
        # A FACTORY HAS NO HERO TO GENERATE (2026-09-08). Its player is a
        # first-person projector rig drawn by the runtime; the spec's player
        # asset is never loaded. The vision path below is 25-30 minutes on CPU
        # per unfamiliar subject — measured on "a rusted mining outpost on a
        # dead red moon", which sat at 9/28 sampler steps for a character it
        # would never show. Factories skip it and take the library stand-in,
        # which the exporter accepts and the verifier already exempts.
        _factory_genre = getattr(spec, "genre", "adventure") == "factory"
        if not player_glb and _factory_genre:
            job.setdefault("notes", []).append(
                f"factory: '{want}' is not generated. A factory draws its own "
                "machines and its player is the camera")
        if not player_glb and not _factory_genre:
            # THE VISION PATH (primary): unknown hero → SDXL image → 3D mesh →
            # library → playable. This is how the pipeline is MEANT to work and
            # it runs on CPU too (~25-30 min once, then cached forever — the cat
            # and fox were both born this way). We ALWAYS attempt it; a GPU just
            # makes it faster/better. Only a genuine generation FAILURE falls
            # through to the honest same-species stand-in below (never a
            # man-with-a-sword). FS_CPU_CHARGEN=0 disables CPU generation.
            try:
                from app.game_export.generate import ensure_asset, gpu_available
                _eta = ("~6 min on your GPU" if gpu_available()
                        else "~25-30 min on CPU")
                stage(f"creating '{want}': image → 3D mesh "
                      f"(first time only; {_eta}, then cached forever)")
                if not _ensure_asset_limited(want, 8 * 60, verbose=False):
                    job.setdefault("notes", []).append(
                        f"'{want}' is still being created in the background (it took longer than eight minutes); "
                        f"this build uses a stand-in, the next one gets the real thing")
                player_glb = (library.resolve(want)
                              if pattern in ("vehicle", "flying", "aquatic", "static")
                              else ensure_playable(want, verbose=False))
                if player_glb:
                    job.setdefault("notes", []).append(
                        f"'{want}' was CREATED for this game and saved to your library")
            except Exception as ge:
                job.setdefault("notes", []).append(
                    f"player '{want}' generation failed ({type(ge).__name__}). "
                    f"Using a stand-in for now; re-run to try again")
        # A RACE PUTS YOU IN A CAR (2026-08-25): "a courier races 5 rivals"
        # cast a human, so the player stood at the start line on foot while
        # the rivals drove past (user report: "i wasnt even in the car??").
        # A race objective implies a seat: a walk-mode hero in a racing game
        # is promoted to pattern "vehicle" so the whole hardened branch below
        # (drive mode, speed floors, parametric car, metric height) applies
        # unchanged. The hero's NAME survives for the HUD and intro.
        # A SNOWBOARDER RIDES A BOARD, NOT A SEDAN (2026-10-06): "snowboard down
        # a snowy mountain slope through the gates" put the snowboarder in a
        # parametric red car and the rivals in go-karts. A rider keeps the
        # car's arcade physics (carving is steering, a slide is a drift) and
        # stands on the board the runtime draws under them.
        try:
            import re as _rdre
            _rdm = _rdre.search(r"\b(snowboard\w*|ski(?:s|er|ers|ing)?|skateboard\w*|skater|skating|surf(?:er|ers|ing|board)?|"
                                r"sled(?:s|ding|der)?|sledge|toboggan\w*)\b", (req.prompt or "").lower())
            if _rdm and player_glb and pattern == "biped" and getattr(spec, "genre", "adventure") != "factory":
                _w0 = _rdm.group(1)
                spec.player.ride = ("snowboard" if _w0.startswith("snowboard") else "skis" if _w0.startswith("ski") and not _w0.startswith("skat")
                                    else "skateboard" if _w0.startswith("skat") else "surfboard" if _w0.startswith("surf") else "sled")
                # (2026-10-26) skating on ice is skates, not a board: "a girl skating across a frozen pond in a Dutch village"
                if spec.player.ride == "skateboard" and _rdre.search(r"\b(ice|frozen|pond|rink|canal|lake|winter|snow\w*|figure skat\w*|ice skat\w*)\b", (req.prompt or "").lower())                         and not _rdre.search(r"\bskate ?(?:board|park)\w*\b", (req.prompt or "").lower()):
                    spec.player.ride = "iceskates"
                    spec.player.walk_speed, spec.player.run_speed = 6.0, 10.0
                    if spec.world.weather == "none" and _rdre.search(r"\b(snow\w*|winter|frozen)\b", (req.prompt or "").lower()):
                        spec.world.weather = "snow"
                spec.player.mode = "drive"
                spec.player.car_params = None
                spec.player.walk_speed = max(spec.player.walk_speed, 9.0)
                spec.player.run_speed = max(spec.player.run_speed, 16.0)
                for _o in spec.objectives:      # "through 20 gates" is a course, not twenty rivals
                    if _o.kind == "race" and _rdre.search(r"\b(gates?|flags?|checkpoints?|rings?|laps?|poles?)\b", (_o.label or "").lower()):
                        _o.count = min(_o.count, 5)
                        _o.label = "rivals"
                job.setdefault("notes", []).append(f"'{spec.player.name}' " + ("goes on " if (spec.player.ride or "").endswith("s") else "rides a ") + f"{spec.player.ride}")
                # (2026-10-22) "a skier races down a steep black run through the trees" skied a summer
                # meadow of flowers: a board or skis on snow is a snow slope, pines on it, no grass
                # (2026-10-23) not where the sentence names other ground: "a snowboarder patrols a salt marsh" got snow
                if spec.player.ride in ("snowboard", "skis", "sled") and not _rdre.search(r"\b(sand ?board\w*|dunes?|desert|grass ?ski\w*|marsh\w*|swamps?|bogs?|beach\w*|sand|jungle|savann?ah?|reef|city|streets?|meadow|prairie|canyon)\b", (req.prompt or "").lower()):
                    spec.world.ground_color = [0.9, 0.92, 0.95]
                    spec.world.grass = False
                    if getattr(spec.world, "archetype", "plain") in ("plain", "basin", "mesa", "dunes"):
                        spec.world.archetype = "peaks"
                    if spec.world.sky in ("space", "mars"):
                        spec.world.sky = "day"
                    job.setdefault("notes", []).append("a snow slope: white ground, pines, nothing green poking through")
                # (2026-10-22) a surfer on a surfing beach rides the waves the runtime rolls in (SURF):
                # the point is catching them, not racing a 'wave' to a flag
                if spec.player.ride == "surfboard" and _rdre.search(r"\b(waves?|surf|surfing|swells?|breaks?|beach|pipeline|reef break)\b", (req.prompt or "").lower()):
                    from app.game_export.spec import ObjectiveSpec as _RO
                    spec.objectives = [_RO(kind="ride", label="waves", count=5)]
                    spec.entities = [e for e in spec.entities if e.behavior != "vehicle" and not _rdre.search(r"\bwaves?\b", (e.name or "").lower())]
                    job.setdefault("notes", []).append("surfing: swells roll in from the deep and break on the shallows; paddle out and ride five in")
        except Exception as _rde:
            job.setdefault("notes", []).append(f"ride rule skipped: {_rde}")
        # A BALLOON PILOT FLIES A BALLOON (2026-10-22): "a hot air balloon pilot floats over
        # cappadocia at sunrise" walked a desert on foot beside a generated balloon. The
        # runtime builds the craft (buildBalloon) and flies it: burner to climb, vent to
        # sink, a slow drift on the wind; the planner's balloon entity is the craft itself
        try:
            import re as _blre
            if (_blre.search(r"\b(hot[- ]air balloons?|balloon (?:pilot|ride|flight|race|trip)|balloonists?|ballooning)\b", (req.prompt or "").lower())
                    and player_glb and pattern == "biped" and getattr(spec, "genre", "adventure") != "factory"):
                spec.player.ride = "balloon"
                spec.player.mode = "fly"
                spec.player.car_params = None
                spec.player.walk_speed, spec.player.run_speed = 3.5, 6.0
                spec.entities = [e for e in spec.entities if not _blre.search(r"\bballoons?\b", (e.name or "").lower())]
                job.setdefault("notes", []).append(f"'{spec.player.name}' flies a hot air balloon: the burner climbs, the vent sinks, the wind carries it")
        except Exception as _ble:
            job.setdefault("notes", []).append(f"balloon rule skipped: {_ble}")
        # A PILOT FLIES THE PLANE (2026-10-24): "a mail plane pilot flying over the snowy
        # peaks of the andes" walked a snowfield on foot. The runtime builds a biplane round
        # the pilot (buildPlane) and flies it on its wings: it cruises where the nose points,
        # banks to turn, climbs and dives; the planner's plane entity is the craft itself
        try:
            import re as _plre
            _plw = (req.prompt or "").lower()
            if (_plre.search(r"\b(mail ?planes?|bi-?planes?|bush ?planes?|sea ?planes?|float ?planes?|crop[- ]?dust(?:er|ers|ing)|barnstorm\w*|aviators?|aviatrix|(?:air)?plane pilots?|pilots? (?:flies|flying|fly)|pilot(?:s|ing)? (?:an? |the |his |her |their )(?:\w+ )?(?:air)?planes?|fl(?:y|ies|ying|ew) (?:an? |the |his |her |their )?(?:old |little |small |red |yellow |vintage |rickety )?(?:air)?planes?)\b", _plw)
                    and player_glb and pattern == "biped" and getattr(spec, "genre", "adventure") != "factory"
                    and (spec.player.ride or "") != "balloon"):
                spec.player.ride = "plane"
                spec.player.mode = "fly"
                spec.player.car_params = None
                spec.player.walk_speed, spec.player.run_speed = 18.0, 34.0
                spec.entities = [e for e in spec.entities if not _plre.search(r"\b(?:air)?planes?\b|\baircraft\b|\bbiplanes?\b", (e.name or "").lower())]
                job.setdefault("notes", []).append(f"'{spec.player.name}' flies a biplane: it cruises where the nose points, banks to turn, climbs and dives")
                # (2026-10-26) a mail plane's round: the sacks dropped on the villages' fields from the air
                # (the runtime's AIRSTRIP lays the villages out along the route), then home to the strip
                if _plre.search(r"\b(mail|post|letters?|parcels?|deliver\w*)\b", _plw):
                    from app.game_export.spec import ObjectiveSpec as _MOS
                    spec.objectives = [_MOS(kind="repair", label="mail sacks", count=3), _MOS(kind="reach", label="the airstrip", count=1)]
                    job.setdefault("notes", []).append("mail run: drop a sack on each of three villages' fields, then land back at the strip")
        except Exception as _ple:
            job.setdefault("notes", []).append(f"plane rule skipped: {_ple}")
        # A LOG DRIVER RIDES THE DRIVE (2026-10-24): "a log driver riding timber down a wild
        # canadian river" drove an SUV through a pine wood. A log driver stands on a log in
        # the current with a pike pole, among the rest of the drive, down the river to the
        # mill: the runtime puts the hero on a log in the river's channel (LOGRIDE)
        try:
            import re as _lgre
            _lgw = (req.prompt or "").lower()
            if (_LOG_RIDE_RE.search(_lgw)
                    and player_glb and pattern == "biped" and getattr(spec, "genre", "adventure") != "factory"):
                spec.player.ride = "log"
                spec.player.mode = "drive"
                spec.player.car_params = None
                spec.player.walk_speed, spec.player.run_speed = 3.0, 6.0
                spec.entities = [e for e in spec.entities if not _lgre.search(r"\b(logs?|timber|rapids?|trucks?|cars?)\b", (e.name or "").lower())]
                # the woods' animals watch from the banks: two hostile bears waded down the
                # river after the log, and nothing on a log can fight
                for e in spec.entities:
                    if e.behavior in ("hostile", "follow"):
                        e.behavior = "wander"
                job.setdefault("notes", []).append(f"'{spec.player.name}' rides a log down the river with a pike pole: the current carries it, W poles on, A and D work across the channel")
        except Exception as _lge:
            job.setdefault("notes", []).append(f"log rule skipped: {_lge}")
        # A ROWER ROWS (2026-10-24): "a lighthouse keeper rowing supplies across a stormy bay at
        # night" walked along the shore. Rowing is a boat on the water: the runtime puts the hero
        # standing at the oars of a clinker dory laden with crates (RIDE 'rowboat'), afloat on the
        # bay, the river or the lake, grounding where the water gives out
        try:
            _rww = (req.prompt or "").lower()
            # (2026-12-30) a boat named as a wreck or as one thing in a list is scenery: "there are palm trees, a wrecked
            # rowboat, a treasure chest" put the captain at the oars, and "a tent, a flag, a rowboat" a walker in a meadow
            _rbw = r"(?:rowboats?|row ?boats?|rowing boats?|dinghy|dinghies|dory|dories|skiffs?)"
            _rww = _fre.sub(rf"\b(?:wrecked|beached|broken|abandoned|sunken|old|rotting|overturned|upturned)\s+{_rbw}\b", " ", _rww)
            _rww = _fre.sub(rf"(?:,|\band|\bthere (?:is|are)|\bstands?|\blies?)\s+(?:a|an|two|three|some)\s+(?:[a-z]+\s+)?{_rbw}\b", " ", _rww)
            # (2026-10-26) a gondolier is a rower who stands: "a gondolier singing on a Venice canal at sunset"
            # walked the quay past moored gondolas. The runtime draws the boat as a gondola from the sentence
            _gond = bool(_fre.search(r"\bgondol(?:a|as|ier|iers)\b", _rww))
            if ((_ROW_RE.search(_rww) or _gond) and _fre.search(r"\b(bay|sea|ocean|lake|loch|river|harbou?r|across|island|isle|fjord|pond|cove|lagoon|strait|channel|waters?|canals?|venice|venetian|lighthouses?|wreck\w*|shipwrecks?|reefs?|shoals?|drowning|overboard)\b", _rww)
                    and player_glb and pattern == "biped" and (spec.player.ride or "") == "" and getattr(spec, "genre", "adventure") != "factory"
                    and not job.get("_land_raid")):            # (2026-12-18) a raider gets out of the boat: the raid is on foot
                spec.player.ride = "rowboat"
                spec.player.mode = "drive"
                spec.player.car_params = None
                spec.player.walk_speed, spec.player.run_speed = 2.6, 4.0
                spec.entities = [e for e in spec.entities if not _fre.search(r"\b(boats?|rowboats?|dinghy|oars?|ships?|cars?|trucks?|gondol(?:a|as))\b", (e.name or "").lower())]
                job.setdefault("notes", []).append(f"'{spec.player.name}' rows a {'gondola' if _gond else 'dory'}: W pulls, S backs water, A and D turn her")
        except Exception as _rwe:
            job.setdefault("notes", []).append(f"row rule skipped: {_rwe}")
        # A PAPER BOAT IN THE GUTTER (2026-10-25): "a paper boat sailing down a rainy gutter in paris"
        # was a six-metre rowing boat stranded on the asphalt. A paper boat is the hero itself, a hand
        # long, carried by the rainwater running along the kerb (the runtime's RIDE 'paperboat')
        try:
            _pbw = (req.prompt or "").lower()
            if (_fre.search(r"\b(paper|origami|toy|newspaper) (?:boats?|ships?|sailboats?)\b", _pbw)
                    and _fre.search(r"\b(gutters?|kerbs?|curbs?|drains?|puddles?|rain\w*|streets?|storm ?drains?)\b", _pbw)):
                spec.player.name = "paper boat"
                spec.player.mode = "drive"
                spec.player.ride = "paperboat"
                spec.player.buoyant = False
                spec.player.car_params = None
                spec.player.height_m = 0.22
                spec.player.walk_speed, spec.player.run_speed = 1.4, 2.4
                spec.entities = [e for e in spec.entities if not _fre.search(r"\b(boats?|ships?|paper)\b", (e.name or "").lower())]
                job.setdefault("notes", []).append("a paper boat in the gutter: the rainwater along the kerb carries it, A and D steer it past what floats there, the storm drain at the end")
        except Exception as _pbe:
            job.setdefault("notes", []).append(f"paper boat rule skipped: {_pbe}")
        _race_seated = False
        # (2026-10-07) only a person takes a driver's seat: "a claymation snail
        # races three other snails" put the snail in a sedan. An animal races
        # as itself, against its own kind (the rivals below)
        if (any(o.kind == "race" for o in spec.objectives)
                and pattern == "biped"
                and pattern != "vehicle"
                # (2026-10-22) a penguin walks on two legs and was seated in a sedan:
                # nothing under a metre tall takes a driver's seat
                and library.default_height(spec.player.name or "man") >= 1.0
                # (2026-10-22) "a viking longship raids a foggy coast" was planned as a race and the viking
                # was put in a sedan: a seat needs the sentence to race
                and _fre.search(r"\b(race[sd]?|racing|racers?|rally|grand prix|derby|time trial|laps?|speedway|circuit|drag strip)\b", (req.prompt or "").lower())
                and (spec.player.mode or "walk") == "walk"
                and player_glb):
            pattern = "vehicle"
            _race_seated = True
            job.setdefault("notes", []).append(
                f"'{spec.player.name}' races on wheels. A race objective "
                "implies a driver's seat, so the hero starts in a car")
        # WHO DRIVES A ROVER SITS IN IT (2026-12-12): "an astronaut drives a rover across the moon to
        # collect four rock samples" walked beside a parked rover. A person the sentence has driving
        # a rover or a moon buggy takes its seat: the runtime builds the crewed buggy round them
        _crew_rover = False
        if (pattern == "biped" and player_glb and (spec.player.mode or "walk") == "walk"
                and getattr(spec, "genre", "adventure") != "factory"
                and library.default_height(spec.player.name or "man") >= 1.0
                and _fre.search(r"\b(?:driv(?:es?|ing)|steers?|steering|pilots?|piloting|rides?|riding|races?|racing)\s+(?:(?:a|an|the|his|her|their)\s+)?(?:[a-z-]+\s+){0,2}?"
                                r"(?:rovers?|moon ?bugg(?:y|ies)|lunar bugg(?:y|ies)|lunar roving vehicles?)\b", (req.prompt or "").lower())):
            pattern = "vehicle"
            _race_seated = True
            _crew_rover = True
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(rovers?|bugg(?:y|ies))\b", (e.name or "").lower())]
            job.setdefault("notes", []).append(
                f"'{spec.player.name}' drives the rover: a crewed moon buggy, the driver in its seat")
        # WHO RIDES A MOTORBIKE SITS ON IT (2026-12-14): "a courier on a motorbike outruns two police cars
        # through a rainy cyberpunk city" walked down the avenue with a sword. A person the sentence puts
        # on a motorbike rides one: the runtime builds the bike and its rider (makeMotorbike)
        _crew_bike = False
        if (pattern in ("biped", "vehicle") and player_glb and (spec.player.mode or "walk") in ("walk", "drive")
                and getattr(spec, "genre", "adventure") != "factory"
                # (2026-12-19) and so does "a hoverbike rider": "a synthwave hoverbike rider collects six neon orbs on a
                # sunset highway" walked. A hoverbike, a speeder or a light cycle is played by the motorbike, and
                # "a motorbike rider" rides as surely as someone "on a motorbike"
                and (_fre.search(r"\b(?:on|astride|rid(?:es?|ing)|driv(?:es?|ing)|rac(?:es?|ing))\s+(?:(?:a|an|the|his|her|their)\s+)?(?:[a-z-]+\s+){0,2}?"
                                 r"(?:motor ?bikes?|motor ?cycles?|dirt ?bikes?|sports? ?bikes?|scooters?|mopeds?|choppers?|superbikes?|hover ?bikes?|speeder ?bikes?|light ?cycles?)\b", (req.prompt or "").lower())
                     or _fre.search(r"\b(?:motor ?bike|motor ?cycle|dirt ?bike|sports? ?bike|scooter|moped|superbike|hover ?bike|speeder ?bike|light ?cycle)\s+(?:riders?|racers?|couriers?|gangs?)\b|\bbikers?\b", (req.prompt or "").lower()))):
            pattern = "vehicle"
            _race_seated = True
            _crew_bike = True
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(motor ?bikes?|motor ?cycles?|bikes?|scooters?|mopeds?)\b", (e.name or "").lower())]
            job.setdefault("notes", []).append(
                f"'{spec.player.name}' rides the motorbike: built in code with its rider on it")
        # (2026-12-14) police you outrun are after you: one build of "outruns two police cars" planned them as
        # followers, which trail the hero like pets
        if _fre.search(r"\b(outrun\w*|outruns|escap\w+|evad\w+|flee\w*|fled|chas\w+|pursu\w+|getaway|on the run)\b", (req.prompt or "").lower()):
            for _pe in spec.entities:
                if _fre.search(r"\b(police|cops?|patrol|squad|cruisers?)\b", (_pe.name or "").lower()) and _pe.behavior != "hostile":
                    _pe.behavior = "hostile"
        # WHO RIDES A MINE CART RIDES IN IT (2026-12-14): the runtime builds the tub with the miner in it
        _crew_cart = False
        if (pattern in ("biped", "vehicle") and player_glb and (spec.player.mode or "walk") in ("walk", "drive")
                and getattr(spec, "genre", "adventure") != "factory"
                and _fre.search(r"\b(?:in|aboard|rid(?:es?|ing)|driv(?:es?|ing)|steers?|steering)\s+(?:(?:a|an|the|his|her|their)\s+)?(?:[a-z-]+\s+){0,2}?"
                                r"(?:mine ?carts?|minecarts?|ore carts?|mine ?cars?|mine trolleys?)\b", (req.prompt or "").lower())):
            pattern = "vehicle"
            _race_seated = True
            _crew_cart = True
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(carts?|minecarts?|trolleys?|rails?|tracks?)\b", (e.name or "").lower().replace("_", " "))]
            job.setdefault("notes", []).append(
                f"'{spec.player.name}' rides the mine cart: built in code with the miner in it")
        # VEHICLES BUILT IN CODE (2026-12-15): a bicycle, a bus, a tank, a helicopter, a rocket, a flying saucer
        # and a submarine are built by the runtime (proc/vehicles.js). The hero is one when the hero IS one
        # ("a helicopter rescues...", "a yellow submarine explores..."), when their trade says so (a cyclist,
        # a bus driver, a helicopter pilot), or when the sentence puts them on or in one ("a girl rides her
        # bicycle", "a soldier drives a tank", "an alien in a flying saucer")
        _pv_kind = None
        try:
            _pvp = (req.prompt or "").lower()
            _pvn = (spec.player.name or "").lower().replace("_", " ").strip()
            _pv_kind = library.proc_vehicle(_pvn)
            _pv_person = False
            if (not _pv_kind and pattern in ("biped", "vehicle") and getattr(spec, "genre", "adventure") != "factory"
                    and not (_crew_rover or _crew_bike or _crew_cart) and library.default_height(spec.player.name or "man") >= 1.0):
                _pvw = (r"(bicycles?|bikes?|bmx|pushbikes?|bus|buses|minibus(?:es)?|double[- ]deckers?|tanks?|panzers?|helicopters?|gunships?"
                        r"|rockets?|rocket ?ships?|ufos?|flying saucers?|submarines?|submersibles?|u-?boats?|mini-?subs?|tractors?)")
                _pvm = _fre.search(r"\b(?:rid(?:es?|ing)|driv(?:es?|ing)|pilot(?:s|ing)?|fl(?:y|ies|ying)|steer(?:s|ing)?|command(?:s|ing)?|cycl(?:es?|ing)|pedal(?:s|ing|ling)?|launch(?:es|ing)?|on|in|aboard|inside)"
                                   r"\s+(?:a|an|the|his|her|their|its)\s+(?:[a-z-]+\s+){0,2}?" + _pvw + r"\b", _pvp)
                if _pvm:
                    _k2 = library.proc_vehicle(_pvm.group(1))
                    _prep = _pvm.group(0).split()[0]
                    # "on" a bicycle only; nobody is the bus for being in or on it
                    if _k2 and not (_prep == "on" and _k2 not in ("bicycle", "tractor")) and not (_prep in ("in", "inside", "aboard", "on") and _k2 == "bus"):
                        _pv_kind, _pv_person = _k2, True
                if not _pv_kind:
                    for _trade, _k3 in ((r"\b(cyclists?|bike (?:messenger|courier)s?|paper ?(?:boy|girl)s?)\b", "bicycle"), (r"\bbus drivers?\b", "bus"),
                                        (r"\btank (?:commander|driver|crew)s?\b", "tank"), (r"\bhelicopter pilots?\b", "helicopter"), (r"\bsubmariners?\b", "submarine")):
                        if _fre.search(_trade, _pvn) or _fre.search(_trade, _pvp):
                            _pv_kind, _pv_person = _k3, True
                            break
            if _pv_kind:
                pattern = library.PROC_VEHICLE_SIZE[_pv_kind][2]
                player_glb = "proc:" + _pv_kind
                _race_seated = False
                if _pv_person:
                    # their own machine is not also parked beside them
                    spec.entities = [e for e in spec.entities if not (library.proc_vehicle(e.name or "") == _pv_kind and e.behavior != "hostile")]
        except Exception as _pve:
            _pv_kind = None
            job.setdefault("notes", []).append(f"built-vehicle rule skipped: {_pve}")
        if player_glb and pattern == "vehicle":
            spec.player.mode = "drive"
            # A DRIVE-MODE CAR'S NO-SHIFT TOP SPEED *IS* walk_speed
            # (2026-08-06). These tests used to fire only when the model had
            # left the schema default untouched, so an unlucky roll of
            # walk_speed 0.1 shipped a racing demo you could outwalk — same
            # prompt, same code, dead car, and nothing in the job notes to say
            # why. Below a jogging pace is not a car, so the floor is enforced
            # whatever the model asked for.
            if spec.player.walk_speed < 7.0:
                spec.player.walk_speed = 9.0                 # cruise
            if spec.player.run_speed < 14.0:
                spec.player.run_speed = 19.0                 # boost
            # PARAMETRIC CARS (2026-08-04): a car is a HARD-SURFACE
            # parametric object — image-to-3D melts rooflines and smears
            # wheels on every single one. Vehicles are now BUILT IN CODE
            # (research: this is what the good three.js GTA demos do);
            # the prompt picks class + paint. Animals keep the mesh path.
            try:
                # a promoted racer HAS no vehicle mesh — without the
                # parametric car he would drive his own body laid on its
                # side, so the seat promotion overrides the procedural opt-in
                _cp = _infer_car_params(req.prompt, spec.player.name or "") \
                    if ((req.procedural or _race_seated) and not _pv_kind) else None
                # A NAMED CAR IS THE LIBRARY'S MODEL WHEN IT IS GOOD (2026-09-23).
                # The parametric car has a ceiling; a generated corvette does
                # not, when it is a real corvette. assetmeta.py measured every
                # model; a named car kind whose model is 'good' is driven as
                # that model, nose the way the measurement found it.
                import re as _re6
                _named_car = None if _pv_kind else next((k for k in ("corvette", "ferrari", "taxi", "truck", "sedan", "coupe", "van", "pickup", "car")
                                   if _re6.search(r"\b" + k + r"s?\b", (req.prompt or "").lower())), None)
                if _named_car and library.verdict(_named_car) == "good":
                    _mglb = library.resolve(_named_car)
                    if _mglb:
                        _cp = None
                        player_glb = _mglb
                        spec.player.asset = _mglb
                        spec.player.mode = "drive"
                        # the sentence's paint still applies: the model is tinted in the runtime
                        _pc2 = _infer_car_params(req.prompt, spec.player.name or "") or {}
                        spec.player.car_params = {"library": True, "paint": _pc2.get("paint", 0xb5202a)}
                        try:
                            _rec = library._manifest().get(Path(_mglb).name.lower(), {})
                            _nose = (_rec.get("mesh") or {}).get("nose")
                            if _nose in ("-x", "-z"):
                                spec.player.yaw_offset_deg = 180.0
                        except Exception:
                            pass
                        job.setdefault("notes", []).append(
                            f"the {_named_car} is the library's own model, measured good; the parametric car stands down")
                # The fallback fires for BOTH failure paths: the promoted
                # racer (human hero, race objective) AND the misclassified
                # one — 'courier' classifies as a vehicle (courier van), takes
                # this branch naturally, and would drive his own body laid on
                # its side. If there is a race and the subject's NAME carries
                # no car word, he gets the sedan's full geometry — the height
                # line below reads bodyY/bodyH, so a partial dict would throw.
                if not _cp and not _pv_kind and (
                        _race_seated
                        or (any(o.kind == "race" for o in spec.objectives)
                            and _infer_car_params(spec.player.name or "", "")
                            is None)):
                    _cp = _infer_car_params("car", "car")
                # A KART IS A KART (2026-10-07): "kids race go-karts around a
                # seaside track" put the kid in a 4.7 m sedan and five
                # generated karts wandering the beach. The runtime builds a
                # go-kart with its helmeted driver for the hero and every rival.
                import re as _kre
                if _cp is not None and _kre.search(r"\b(go-?karts?|karts?|karting)\b", (req.prompt or "").lower()):
                    _cp = {"_class": "go-kart", "type": "kart", "length": 1.9, "width": 1.25, "bodyH": 0.3, "bodyY": 0.2,
                           "cabinLen": 0.3, "cabinH": 0.6, "cabinX": 0.0, "wheelR": 0.14, "wheelBase": 0.6,
                           "paint": _cp.get("paint", 0xd83a2a)}
                    spec.entities = [e for e in spec.entities
                                     if not (_kre.search(r"kart", (e.name or "").lower()) and e.behavior != "vehicle")]
                # A SOAPBOX IS A SOAPBOX (2026-10-29): "kids race soapbox carts down a steep village
                # hill" put the kid in a red roadster, and three hay wagons wandered the green as the
                # "soapbox carts". A soapbox is a plank and a crate on four pram wheels, steered by a
                # rope, with no engine: the runtime builds it for the hero and every rival, and the
                # hill drives it (a descent, design.py)
                if _cp is not None and _kre.search(r"\b(soap ?box\w*|gravity racers?|billy ?carts?|box ?carts?|go-?carts?)\b", (req.prompt or "").lower()):
                    _cp = {"_class": "soapbox", "type": "soapbox", "length": 1.9, "width": 0.95, "bodyH": 0.32, "bodyY": 0.22,
                           "cabinLen": 0.3, "cabinH": 0.62, "cabinX": 0.0, "wheelR": 0.2, "wheelBase": 1.3,
                           "paint": _cp.get("paint", 0xc8402a)}
                    spec.entities = [e for e in spec.entities
                                     if not (_kre.search(r"\b(soap ?box\w*|carts?|racers?)\b", (e.name or "").lower()) and e.behavior != "vehicle")]
                    # the field: three other carts on the line
                    _riv = [e for e in spec.entities if e.behavior == "vehicle"]
                    if _riv:
                        _riv[0].count = max(3, _riv[0].count or 1)
                    elif "entities" not in (spec.locked or []):
                        from app.game_export.spec import EntitySpec as _SBE
                        spec.entities.append(_SBE(name="kid", behavior="vehicle", count=3, speed=8.0,
                                                  height_m=library.default_height("kid"), hp=3))
                    spec.player.walk_speed, spec.player.run_speed = 9.0, 13.0
                # A ROVER IS A ROVER (2026-10-22): "a mars rover drives across red dunes" drove a
                # generated green saloon lying on its side. The runtime builds a six-wheeled
                # rover on a rocker-bogie, with its mast, dish and power unit (makeRover)
                if _kre.search(r"\b(rovers?|moon ?buggy|lunar roving vehicle|lunar buggy|curiosity|perseverance|sojourner|lunokhod)\b", (req.prompt or "").lower()) \
                        and (_cp is not None or _kre.search(r"\b(rover|buggy)\b", (spec.player.name or "").lower())):
                    _cp = {"_class": "planetary rover", "type": "rover", "length": 3.3, "width": 2.5, "bodyH": 0.5, "bodyY": 0.75,
                           "cabinLen": 0.3, "cabinH": 0.82, "cabinX": 0.0, "wheelR": 0.32, "wheelBase": 1.9, "paint": 0xe8e4da}
                    spec.player.walk_speed, spec.player.run_speed = min(max(spec.player.walk_speed, 4.0), 6.0), min(max(spec.player.run_speed, 8.0), 11.0)
                    if _crew_rover:
                        _cp.update({"_class": "crewed moon buggy", "type": "buggy", "length": 3.1, "width": 2.1, "bodyH": 0.4, "bodyY": 0.52,
                                    "cabinH": 1.48, "wheelR": 0.41, "wheelBase": 2.3})   # 2.3 m to the top of the dish
                if _crew_cart:
                    _cp = {"_class": "mine cart", "type": "minecart", "length": 1.5, "width": 1.05, "bodyH": 0.62, "bodyY": 0.36,
                           "cabinLen": 0.3, "cabinH": 0.9, "cabinX": 0.0, "wheelR": 0.17, "wheelBase": 0.84, "paint": 0x6e4e30}
                    spec.player.walk_speed, spec.player.run_speed = 6.5, 11.0
                if _crew_bike:
                    _cp = {"_class": "motorbike", "type": "motorbike", "length": 2.1, "width": 0.8, "bodyH": 0.5, "bodyY": 0.45,
                           "cabinLen": 0.3, "cabinH": 0.95, "cabinX": 0.0, "wheelR": 0.31, "wheelBase": 1.44,
                           "paint": (_cp or {}).get("paint", 0xc8281e)}
                    spec.player.walk_speed, spec.player.run_speed = 11.0, 21.0
                if _cp:
                    _cls = _cp.pop("_class", "sedan")
                    spec.player.car_params = _cp
                    spec.player.yaw_offset_deg = 0.0   # built nose +X
                    # TRUE SCALE: the runtime scales any model to height_m,
                    # so a 1.5m default inflated the metric-built car (it
                    # towered over the rivals, verified). Height comes from
                    # the params themselves now — real car proportions.
                    spec.player.height_m = round(
                        _cp["bodyY"] + _cp["bodyH"] * 0.75 + _cp["cabinH"], 2)
                    job.setdefault("notes", []).append(
                        f"parametric {_cls} built in code. Crisp panels, "
                        f"round wheels, real glass (no mesh generation)")
            except Exception:
                pass
        if _pv_kind:
            try:
                _pvh, _pvl, _pvpat, _pvw1, _pvw2 = library.PROC_VEHICLE_SIZE[_pv_kind]
                _pvp = (req.prompt or "").lower()
                _pvpaint = None
                if _pv_kind != "tank":
                    for _cn, _hx in _CAR_PAINT.items():
                        if _fre.search(rf"\b{_cn}\b", _pvp):
                            _pvpaint = _hx
                            break
                _pvvar = None
                if _pv_kind == "bus":
                    _pvvar = "school" if _fre.search(r"\bschool\b", _pvp) else "double" if _fre.search(r"double[- ]deck|\blondon\b", _pvp) else None
                elif _pv_kind == "helicopter":
                    _pvvar = "police" if _fre.search(r"\b(police|cops?)\b", _pvp) else "military" if _fre.search(r"\b(army|military|war|soldiers?|gunships?|attack|battle\w*|commandos?|marines?)\b", _pvp) else None
                elif _pv_kind == "submarine":
                    _pvvar = "navy" if _fre.search(r"\b(navy|naval|war\w*|military|u-?boats?|torpedo\w*|attack|enemy|destroyers?|fleet)\b", _pvp) else None
                elif _pv_kind == "tank":
                    _pvvar = "desert" if _fre.search(r"\b(desert|dunes?|sahara|sand\w*)\b", _pvp) else None
                spec.player.car_params = {"type": _pv_kind, "proc": True, "paint": _pvpaint, "variant": _pvvar}
                # (2026-12-15) a helicopter or a submarine with something to fight carries rockets or torpedoes;
                # one sent to rescue or explore keeps its searchlight, its arms and its basket
                if _pv_kind in ("helicopter", "submarine"):
                    _pvfoes = [e for e in spec.entities if e.behavior in ("hostile", "guard")]
                    _pvfight = bool(_pvfoes) or bool(_fre.search(r"\b(destroy\w*|shoots?|hunts?|sinks?|attacks?|fights?|torpedo\w*|battles?|bombs?|defeats?|blows? up)\b", _pvp))
                    spec.player.car_params["armed"] = True if (_pvfight or _pvvar in ("military", "navy")) else False
                    if _pvfight:
                        spec.player.attack = "ranged"
                    # "a submarine hunts three enemy submarines" names what to sink and no other aim: sinking them is the game
                    if _pvfoes and not spec.objectives and _fre.search(r"\b(hunts?|sinks?|destroys?|shoots? down|attacks?|torpedo\w*|fights?)\b", _pvp):
                        _pvn0 = (_pvfoes[0].name or "enemy").strip()
                        from app.game_export.spec import ObjectiveSpec as _PVOS
                        spec.objectives = [_PVOS(kind="defeat", label=_pvn0 if _pvn0.endswith("s") else _pvn0 + "s",
                                                         count=max(1, sum(int(getattr(e, "count", 1) or 1) for e in _pvfoes)))]
                        job.setdefault("notes", []).append(f"no aim was named but what to sink: the game is to defeat the {_pvn0}s")
                spec.player.asset = "proc:" + _pv_kind
                spec.player.ride = None
                spec.player.yaw_offset_deg = 0.0
                spec.player.mode = {"vehicle": "drive", "flying": "fly", "aquatic": "swim"}[_pvpat]
                # (2026-12-15) a craft that flies or dives is played from behind it: a look whose camera is side-on
                # (comic, noir, papercraft) keeps its colours and gives up its camera
                if _pvpat in ("flying", "aquatic") and not req.view and (spec.view or "3d") != "3d":
                    job.setdefault("notes", []).append(f"the {_pv_kind} is flown from behind: {spec.style} keeps its look, the camera is 3D")
                    spec.view = "3d"
                spec.player.height_m = _pvh if _pvpat == "vehicle" else _pvl
                spec.player.walk_speed, spec.player.run_speed = _pvw1, _pvw2
                job.setdefault("notes", []).append(
                    f"the {_pv_kind} is built in code by the runtime" + (f" ({_pvvar})" if _pvvar else "") + ": in metres, its moving parts on their own pivots (no mesh generation)")
            except Exception as _pve2:
                job.setdefault("notes", []).append(f"built-vehicle hero skipped: {_pve2}")
        # KIT CHARACTERS NAME THEIR CLIPS THEIR OWN WAY (2026-09-04). The
        # Kenney blocky cast ships 27 authored animations per character, but
        # calls the run "sprint" and the swing "attack-melee-right". The
        # runtime resolves clips through player.anims, so the mapping is all
        # that is needed — without it a blocky hero would sprint by playing
        # whatever clip happened to be first in the file.
        try:
            if player_glb and "kc_" in str(player_glb).replace("\\", "/"):
                spec.player.anims = {
                    "idle": "idle", "walk": "walk", "run": "sprint",
                    "attack": "attack-melee-right", "die": "die",
                }
                job.setdefault("notes", []).append(
                    "blocky cast: 27 authored clips, style-matched to the "
                    "low-poly scenery")
        except Exception:  # noqa: BLE001
            pass
        if player_glb and spec.player.mode == "walk":
            # BIPED SPEED CEILING (2026-08-30), the sibling of the drive/fly
            # floors below. Nothing bounded a WALKING hero, so the model was
            # free to roll walk_speed 2.5 m/s — jog pace — for a character
            # whose walk clip depicts 0.40, and the legs could never catch up.
            # The bound scales with leg length (height is the proxy we have),
            # because a 1.2m fox and a 2.4m ogre do not walk at one speed.
            _h = max(0.4, float(spec.player.height_m or 1.8))
            _k = _h / 1.8
            # (2026-12-17) a small animal is not slow in proportion to its size: speed at a given gait goes with the
            # square root of the leg (the Froude number), so a half-metre fox trots at 1.2 m/s and runs at 3.5,
            # not 0.6 and 1.75; the legs turn over faster, as a small animal's do
            if pattern == "quadruped" and _h < 1.8:
                _k = (_h / 1.8) ** 0.5
            # A WALK IS A WALK (2026-10-07): 2.4 m/s is a jog (people break into
            # a run near 2 m/s), and the motion-matching database's walks sit
            # at 1.4-1.75 m/s, so a 2.4 "walk" played a squashed jog: the hips
            # rode 9-14 cm (a walk rides 3-5) and the planted feet skated at
            # half the body's speed. A person walks at 1.75 m/s at most.
            _wmax, _rmax = round((1.75 if pattern == "biped" else 2.4) * _k, 2), round(7.0 * _k, 2)
            if spec.player.walk_speed > _wmax:
                job.setdefault("notes", []).append(
                    f"walk speed {spec.player.walk_speed:.1f} -> {_wmax:.1f} m/s "
                    f"(anatomical ceiling for a {_h:.1f}m cast; the legs have to "
                    f"keep up)")
                spec.player.walk_speed = _wmax
            if spec.player.run_speed > _rmax:
                spec.player.run_speed = _rmax
        # A PLATFORMER RUNS (2026-09-27). The anatomical ceiling above held a
        # half-metre fox to 1.9 m/s flat out, and a running jump at that pace
        # clears under three metres: the islands were out of reach. A
        # platformer hero moves at the genre's pace, not a nature film's; the
        # clip rate follows the speed, so the legs keep up.
        if player_glb and spec.player.mode == "walk" and getattr(spec.world, "platforms", False):
            spec.player.walk_speed = max(spec.player.walk_speed, 3.2)
            spec.player.run_speed = max(spec.player.run_speed, 6.0)
        if player_glb and pattern == "flying":
            spec.player.mode = "fly"
            if spec.player.walk_speed < 4.5:                 # floor, see 'drive'
                spec.player.walk_speed = 6.0                 # glide
            if spec.player.run_speed < 11.0:
                spec.player.run_speed = 15.0                 # dive/boost
        if player_glb and pattern == "aquatic" and not job.get("_seawalk"):   # a diver walking the bottom keeps walking
            spec.player.mode = "swim"
            if spec.player.walk_speed < 4.5:                 # floor, see 'drive'
                spec.player.walk_speed = 6.0                 # cruise (whales MOVE)
            if spec.player.run_speed < 10.0:
                spec.player.run_speed = 14.0                 # burst
        if not player_glb:
            # HONEST STAND-IN — never cross species. A hero we can't build yet
            # degrades to the CLOSEST asset of the SAME kind: a polar bear plays
            # as a wolf, NEVER a man-with-a-sword. Loud, self-healing note.
            stand_in = library.nearest(want, pattern)
            # the reason is already in the notes above (a timeout or a failed
            # generation); this line says only what happened as a result. A
            # factory has no hero to stand in for, so it says nothing.
            if stand_in != want and not _factory_genre:
                job.setdefault("notes", []).append(
                    f"'{want}' is not in your library yet, so the closest match, "
                    f"'{stand_in}', plays this build; building the same prompt "
                    f"again uses the real '{want}' once it has been made.")
            player_glb = library.resolve(stand_in)
            if stand_in != want:
                _stood_for = want
            cast = stand_in
        if not player_glb:
            raise RuntimeError("no player asset in library (assets/library.json)")
        # PNG-EMBEDDED CHARACTERS RENDER UNTEXTURED (2026-08-07). detective_anim
        # and man_anim embed PNG and both showed up as white/grey mannequins;
        # walker.glb embeds JPEG and was always fine — same loader, same rig,
        # same clips, the codec is the only difference. scripts/_bake_hero.py
        # re-encodes to JPEG keeping full geometry and 2048px maps, so the hero
        # loses no detail. Applied at the ONE point the asset is finally set:
        # player_glb is assigned down several branches and patching them
        # individually already missed one.
        if player_glb and str(player_glb).endswith("_anim.glb"):
            _hero = Path(str(player_glb)[:-len("_anim.glb")] + "_hero.glb")
            # (2026-10-07) only while it is the newer file: the detective's hero
            # bake was a week older than its rebaked rig and played the ghost
            # hunter in a grey t-shirt instead of the trench coat
            if _hero.exists() and _hero.stat().st_mtime >= Path(str(player_glb)).stat().st_mtime:
                player_glb = str(_hero)
                job.setdefault("notes", []).append(
                    f"hero uses the JPEG bake ({_hero.name}). PNG-embedded "
                    f"characters render untextured in the web runtime")
        spec.player.asset = player_glb
        spec.player.name = cast
        # CALLED WHAT YOU CALLED THEM (2026-12-31): a zookeeper played by the ranger was named "ranger" when clicked.
        # The model's name stays for the rules that read it; the word that was said is what the hero is called
        try:
            _cw = locals().get("_said") or (locals().get("_stood_for") if pattern == "biped" else None)
            if isinstance(_cw, str) and _cw.strip() and _cw.strip().lower() != (cast or "").lower() and len(_cw) <= 40:
                spec.player.called = _cw.strip().lower()
        except Exception:  # noqa: BLE001
            pass
        # what the finished-character judge said of this hero (bake.ensure_playable)
        try:
            import json as _qj
            _qv = _qj.loads((BACKEND_ROOT / "renders" / "_char_qa.json").read_text(encoding="utf-8")).get((cast or "").strip().lower())
            if _qv and _qv.get("score") is not None:
                job.setdefault("notes", []).append(
                    f"character check: the {cast} scored {_qv['score']:.2f}"
                    + (" and passed" if _qv.get("pass") else ", under the bar; it was painted again and the best kept")
                    + (" (after a second painting)" if _qv.get("retried") and _qv.get("pass") else ""))
        except Exception:
            pass
        if abs(spec.player.height_m - 1.75) < 1e-6:      # untouched default -> species height
            spec.player.height_m = library.default_height(cast)
        else:
            # THE MESH DECIDES SCALE, NOT THE NOUN PHRASE (2026-08-05):
            # "a cat burglar" made the LLM read a person and set 1.7 m, so
            # the game rendered a house-cat scaled to human height. The cast
            # resolved to a CAT mesh, and a cat is 0.6 m whatever the job
            # title says. Deliberate variation still survives (a "giant
            # wolf" at 1.5x reads as intended); only physically absurd
            # values — past 1.8x or under 0.55x the species — snap back.
            _sp_h = library.default_height(cast)
            # (2026-10-22) "a giant robot stomps through tokyo" was cut from 10 m to 1 m:
            # a hero the sentence calls giant is as big as it was asked to be
            import re as _gre9
            _last9 = ((cast or "").lower().split() or [""])[-1]
            if _last9 and _gre9.search(r"\b(giant|gigantic|huge|colossal|towering|enormous|massive|titanic|kaiju|skyscraper-sized|mountain-sized|fifty-foot|100-foot)\s+(?:\w+\s+)?"
                                        + _gre9.escape(_last9) + r"s?\b", (req.prompt or "").lower()):
                _sp_h = max(_sp_h, min(10.0, max(spec.player.height_m, _sp_h * 5.0)))
                spec.player.height_m = _sp_h
            if job.get("_ridden_flyer_h"):              # (2026-12-19) big enough to carry its rider
                _sp_h = max(_sp_h, float(job["_ridden_flyer_h"]))
                spec.player.height_m = _sp_h
                job.setdefault("notes", []).append(f"the {cast} carries a rider: {_sp_h:.1f} m, big enough to bear one")
            if _sp_h > 0 and not (_sp_h * 0.55 <= spec.player.height_m <= _sp_h * 1.8):
                job.setdefault("notes", []).append(
                    f"{cast} height {spec.player.height_m:.2f}m → {_sp_h:.2f}m "
                    f"(species scale; the mesh decides, not the name)")
                spec.player.height_m = _sp_h
        # (2026-12-17) a stand-in is drawn at the size of the animal it stands for, as far as its own shape allows:
        # the fox that plays a squirrel is a small fox, not a fox
        if locals().get("_stood_for") and pattern == "quadruped":
            _wh, _sh = library._true_height(_stood_for), library.default_height(cast)
            if _wh and _sh > 0:
                spec.player.height_m = round(min(_sh * 1.8, max(_sh * 0.56, _wh)), 2)
        # CAMERA SCALED TO THE HERO: a 0.6 m fox filmed from person-distance
        # is a speck on screen. Whatever the extractor picked, CLAMP distance
        # and height into a band derived from the cast's actual size — the
        # LLM's choice survives inside the band, absurd framing doesn't.
        h = spec.player.height_m
        spec.camera.distance_m = max(2.0 * h + 0.8,
                                     min(spec.camera.distance_m, 4.2 * h + 2.0))
        spec.camera.height_m = max(0.9 * h,
                                   min(spec.camera.height_m, 2.2 * h + 0.6))
        # (2026-10-07) an insect is filmed from close: a 12 cm bee at 2.5 m
        # behind and 1.5 m up was a dark speck over the grass
        if h < 0.35:
            spec.camera.distance_m = min(spec.camera.distance_m, 0.45 + 2.5 * h)
            spec.camera.height_m = min(spec.camera.height_m, 0.15 + 1.0 * h)
        # a balloon is sixteen metres of envelope over the pilot: the camera stands
        # back far enough to see the whole craft and the land it drifts over
        if (spec.player.ride or "") == "balloon":
            spec.camera.distance_m, spec.camera.height_m = 17.0, 7.0
        if (spec.player.ride or "") == "plane":
            spec.camera.distance_m, spec.camera.height_m = 13.0, 3.6   # behind the tail, the wings in frame
        if (spec.player.ride or "") == "log":
            spec.camera.distance_m, spec.camera.height_m = 7.5, 3.0    # the log and the water ahead of it
        if (spec.player.ride or "") == "rowboat":
            spec.camera.distance_m, spec.camera.height_m = 8.5, 3.4    # the boat, its oars and the water ahead
        if (spec.player.ride or "") == "paperboat":
            # the casting after the rule made it a six-metre swimming "boat" again: a paper boat is held here
            spec.player.name, spec.player.mode, spec.player.buoyant, spec.player.height_m = "paper boat", "drive", False, 0.22
            spec.player.walk_speed, spec.player.run_speed = 1.4, 2.4
            spec.camera.distance_m, spec.camera.height_m = 1.5, 0.55   # down at the kerb, the street towering over it
        # (2026-12-15) a vehicle built in code is filmed from far enough back to see all of it and the ground ahead:
        # the car's distance put the camera on a tank's engine deck
        _pvc = (spec.player.car_params or {}) if isinstance(spec.player.car_params, dict) else {}
        if _pvc.get("proc"):
            _cd = {"bicycle": (5.0, 2.2), "bus": (17.0, 6.5), "tank": (15.0, 6.0), "helicopter": (19.0, 6.0),
                   "rocket": (24.0, 6.0), "ufo": (14.0, 5.0), "submarine": (15.0, 5.0), "tractor": (8.5, 3.6)}.get(_pvc.get("type"))
            if _cd:
                spec.camera.distance_m, spec.camera.height_m = _cd
        # THE SENTENCE'S HOUR AND AIR (2026-10-07): "a fox hunts in a misty
        # autumn forest at dawn" was built under a plain midday sky with no
        # mist. A time of day the sentence names sets the sky; misty, foggy
        # and hazy thicken the air.
        try:
            import re as _hre
            _hp = (req.prompt or "").lower()
            if not req.pano and not (spec.world.level or {}).get("interior"):
                for _hw, _hs in (("dawn", "sunset"), ("sunrise", "sunset"), ("daybreak", "sunset"), ("golden hour", "sunset"),
                                 ("sunset", "sunset"), ("dusk", "dusk"), ("twilight", "dusk"), ("midnight", "night"),
                                 ("night", "night"), ("moonlit", "night"), ("starry", "night"), ("noon", "day"), ("midday", "day")):
                    if _hre.search(r"\b(at|by|during|before|after|in the)\s+" + _hw + r"\b|\b" + _hw + r"\s+(sky|light)\b", _hp) \
                            or (_hw in ("moonlit", "starry") and _hw in _hp):
                        if spec.world.sky != _hs and spec.world.sky not in ("space", "mars"):
                            job.setdefault("notes", []).append(f"sky {spec.world.sky} -> {_hs} (the sentence says {_hw})")
                            spec.world.sky = _hs
                        break
                if _hre.search(r"\b(misty|mist|foggy|fog|hazy|haze)\b", _hp) and (spec.world.fog_density or 0) < 0.7:
                    spec.world.fog_density = 0.7
                    spec.world.fog = True
                # (2026-11-15) FOG IS DAYTIME AIR: "a pirate captain explores a sunken city to find a hidden
                # tomb in the fog" was planned at night, a navy starry sky over a grey fog bank with the far
                # pines standing black above it. Fog the sentence names, with no hour and nothing of the
                # dark, is a grey day
                if (spec.world.sky == "night" and _hre.search(r"\b(fog\w*|mist\w*)\b", _hp)
                        and not _hre.search(r"\b(night\w*|midnight|moon\w*|stars?|starry|dark\w*|dusk|twilight|evening|haunt\w*|ghosts?|spooky|horror|graveyard|cemetery|vampires?|halloween|werewol\w*|zombies?|witching|lanterns?|lamps?)\b", _hp)):
                    job.setdefault("notes", []).append("sky night -> overcast (fog is daytime air; the sentence names no dark)")
                    spec.world.sky = "overcast"
                    _greyday = True
                # and a day of thick fog has no blue in it: the same sentence by day stood a fog bank under
                # a clear blue sky of fair-weather clouds, the far pines cut out flat at its top edge
                elif (spec.world.sky == "day" and _hre.search(r"\b(fog|foggy|fogbound|thick mist|pea soup)\b", _hp)
                        and not _hre.search(r"\b(sun\w*|clear|blue sky|bright|noon|midday|summer)\b", _hp)):
                    job.setdefault("notes", []).append("sky day -> overcast (a foggy day is grey)")
                    spec.world.sky = "overcast"
                    _greyday = True
                else:
                    _greyday = False
                if _greyday:
                    # the planner's palette came with the old sky (a navy sky, a low blue moon, exposure
                    # 0.7), and the knight's drowned city stood under stars with the sky named overcast
                    try:
                        from app.game_export.spec import PaletteSpec as _PSf
                        _pf = spec.world.palette
                        if _pf is not None:
                            _pf = _PSf(**_pf) if isinstance(_pf, dict) else _pf
                            _pf.sky, _pf.fog, _pf.sun_color = "#939ca2", "#a3aaaf", "#f2efe6"   # (under 0.62 lightness: paler is "deepened" to blue below)
                            _pf.ambient = max(_pf.ambient or 0, 0.5)
                            _pf.exposure = max(_pf.exposure or 0, 0.95)
                            _pf.sun_elevation_deg = max(_pf.sun_elevation_deg or 0, 35.0)
                            spec.world.palette = _pf
                    except Exception as _pfe:
                        job.setdefault("notes", []).append(f"fog palette left: {_pfe}")
                # (2026-10-21) fog is not haze: "in the fog" at 0.7 was clear for the first
                # 35 m; fog, foggy and a thick mist close the world in (the runtime reads 0.9+)
                if _hre.search(r"\b(fog|foggy|fogbound|thick mist|pea soup|whiteout)\b", _hp) and not _hre.search(r"\bfog(?:horn|lights?)\b", _hp):
                    spec.world.fog_density = max(spec.world.fog_density or 0, 0.9)
                    spec.world.fog = True
                # (2026-10-21) and the weather it names: "in the rain", "in a storm",
                # "under falling snow" were left to the model, and the benchmark's judge
                # found the jungle temple dry and the castle storm absent
                # (2026-11-04) a snowboarder is who, not the weather: "a snowboarder patrols a salt marsh" snowed;
                # "a snow leopard through a snowy peak" did not, because the leopard vetoed the whole sentence
                _hpw = _hre.sub(r"\bsnow[ -]?(?:board\w*|mobiles?|plou?ghs?|plows?|m[ae]n|shoes?|leopards?|owls?|globes?|white|drops?|cones?)\b", " ", _hp)
                _wx = ("snow" if _hre.search(r"\b(snow\w*|blizzard\w*|snowfall|falling snow|sleet)\b", _hpw)
                       # (2026-10-22) "keeps the light burning through a hurricane" stood in sunshine
                       # (2026-12-11) to storm a place is to take it, not weather: "a knight storms a castle gatehouse" rained
                       else "rain" if _hre.search(r"\b(rain\w*|storm\w*|downpour|drizzl\w*|thunder\w*|monsoon|showers?|hurricanes?|typhoons?|cyclones?|tempest\w*|gales?|squalls?)\b",
                                                  _hre.sub(r"\bstorm(?:s|ed|ing)?\s+(?:in(?:to)?\s+|through\s+|up\s+|out\s+|off\s+)?(?:a|an|the|his|her|their|its)\s+(?!storm)", " ", _hp))
                       else None)
                if _wx and spec.world.weather != _wx and spec.world.sky not in ("space", "mars"):
                    job.setdefault("notes", []).append(f"weather {spec.world.weather} -> {_wx} (the sentence says so)")
                    spec.world.weather = _wx
                # (2026-12-15) "an astronaut ... takes off before the sandstorm" rained on a red planet: the planner
                # read storm as rain. Nothing falls from a sky with no water in it
                if spec.world.sky in ("space", "mars") and spec.world.weather in ("rain", "snow"):
                    job.setdefault("notes", []).append(f"weather {spec.world.weather} -> none (no rain falls under a {spec.world.sky} sky)")
                    spec.world.weather = "none"
                # (2026-10-23) "a viking longship raids a foggy coast at dawn" came out in a downpour:
                # fog is still air. A sentence that names fog or mist and no weather gets none
                elif (not _wx and spec.world.weather in ("rain", "snow")
                        and _hre.search(r"\b(fog\w*|mist\w*|haze|hazy)\b", _hp)
                        and not _hre.search(r"\b(wet|winter\w*|frozen|icy|arctic|snowy)\b", _hp)):
                    job.setdefault("notes", []).append(f"weather {spec.world.weather} -> none (fog, not rain)")
                    spec.world.weather = "none"
                # (2026-10-24) "an archaeologist digging up dinosaur bones in the badlands" was rained
                # on: dry country is dry unless the sentence brings the weather
                elif (not _wx and spec.world.weather in ("rain", "snow")
                        and _hre.search(r"\b(badlands?|deserts?|dunes?|sahara|gobi|mojave|outback|mesas?|buttes?|canyons?|savann?ah?s?|arid|drought|dust ?bowl|wasteland|oasis|scrubland)\b", _hp)):
                    job.setdefault("notes", []).append(f"weather {spec.world.weather} -> none (dry country)")
                    spec.world.weather = "none"
                if _hre.search(r"\b(storm\w*|gales?|thunder\w*|tempest\w*|hurricanes?|blizzard\w*)\b", _hp):
                    spec.world.wind = max(float(getattr(spec.world, "wind", 0.5) or 0.5), 0.95)
                    if spec.world.sky == "day":
                        spec.world.sky = "overcast"           # a storm is not under a clear noon sky
                    job.setdefault("notes", []).append("the air is misty: the sentence says so")
        except Exception as _hwe:
            job.setdefault("notes", []).append(f"hour and air skipped: {_hwe}")
        # FOG SANITY (2026-07-15): the LLM loves dramatic fog — unless the
        # prompt actually says fog/mist/haze, cap density so photoreal scenes
        # stay crisp (words-beat-AI, same rule as sky/hunt).
        try:
            if not any(w in req.prompt.lower() for w in ("fog", "mist", "haze", "smoke")):
                if spec.world.fog_density is None or spec.world.fog_density > 0.35:
                    spec.world.fog_density = 0.3
        except Exception:
            pass
        # CITY GROUND SANITY (2026-07-27 London was PURPLE): the LLM picks
        # mood colors; real streets are asphalt. Any OSM-city world gets a
        # neutral urban gray — the painted road/crosswalk layer stays on top.
        try:
            from app.game_export.level import detect_place as _dp
            if _dp(req.prompt):
                spec.world.ground_color = [0.40, 0.40, 0.43]
                spec.world.grass = False
        except Exception:
            pass
        # per-asset heading facts (play-verified): a generated mesh's nose sign
        # is ambiguous — side-profile refs face either way — so the correction
        # lives as DATA in assets/library_heading.json, never a runtime guess.
        try:
            import json as _json
            _headings = _json.loads((BACKEND_ROOT / "assets" / "library_heading.json")
                                    .read_text(encoding="utf-8"))
            # FACING REGRESSION FIX (2026-08-04): the lookup was EXACT-match
            # only, so a cast of 'red fox' or 'the knight' silently missed a
            # 'fox'/'knight' override and the character walked backwards
            # again. Match on the resolved ASSET FILE too (the ground truth
            # that heading data is really keyed to), then on word overlap.
            _ck = (cast or "").strip().lower()
            _hit = _headings.get(_ck)
            if _hit is None:
                _stem = Path(spec.player.asset or "").stem.lower() \
                    .replace("_anim", "").replace("_", " ")
                _hit = _headings.get(_stem)
            if _hit is None:
                _words = set(_ck.split()) | set(
                    Path(spec.player.asset or "").stem.lower()
                    .replace("_anim", "").split("_"))
                for _k, _v in _headings.items():
                    if set(_k.split()) & _words:
                        _hit = _v
                        break
            if _hit is not None:
                spec.player.yaw_offset_deg = float(_hit)
                job.setdefault("notes", []).append(
                    f"heading data applied: {_hit:+.0f}deg")
        except Exception:
            pass
        if req.pano:
            spec.world.pano = req.pano
            job.setdefault("notes", []).append("scene-image panorama world attached")
            # RULES-CONTAMINATION FIX (2026-08-04): the caption used to join
            # the extraction prompt — and the LLM derived OBJECTIVES from
            # scenery words ('woodcutter's stash' on a beach, playtest). The
            # caption now patches APPEARANCE fields only, deterministically:
            # sky + weather word tables, nothing else. Objectives, entities
            # and rules come from the user's words alone; terrain color and
            # horizon come from the photo itself (ground bake + pano).
            try:
                _cap_p = (BACKEND_ROOT / req.pano).with_suffix(".txt")
                _cap = _cap_p.read_text(encoding="utf-8").lower() if _cap_p.exists() else ""
                import re as _re3
                for w, sky in (("sunset", "sunset"), ("dusk", "dusk"),
                               ("twilight", "dusk"), ("dawn", "sunset"),
                               ("night", "night"), ("overcast", "overcast"),
                               ("cloudy", "overcast"), ("noon", "day"),
                               ("midday", "day"), ("daytime", "day")):
                    if _re3.search(rf"\b{w}\b", _cap):
                        spec.world.sky = sky
                        break
                for w, wx in (("snow", "snow"), ("blizzard", "snow"),
                              ("rain", "rain"), ("storm", "rain")):
                    if _re3.search(rf"\b{w}\b", _cap):
                        spec.world.weather = wx
                        break
            except Exception:
                pass
        if req.splat:
            spec.world.splat = req.splat
            job.setdefault("notes", []).append(
                "Gaussian-splat world attached. The splat is the scenery, "
                "the mesh terrain stays as the physics floor")
        job["player"] = cast
        _candy_land = bool(_fre.search(r"\b(candy ?land|candyland|candy (?:world|kingdom|island|forest|planet|village|meadow)|sugar ?land|"
                                       r"sweets? (?:land|world|kingdom)|gumdrops?|lollipops?|cupcakes?|gingerbread|cotton candy)\b",
                                       (req.prompt or "").lower()))
        if not spec.world.scatter and not _candy_land:      # a candy land's props are the runtime's own
            spec.world.scatter = [ScatterSpec(**s) for s in game_scatter(
                spec.world.name, getattr(spec.world, 'archetype', 'plain'),
                int(spec.seed or 0), spec.style, prompt=req.prompt)]
        # REAL-CITY DE-CLUTTER (Phase 126): OSM already builds the actual
        # blocks — the boxy prop buildings clash beside them. Trees/bushes
        # stay (parks); prop buildings + duplicate lamps go.
        try:
            from app.game_export.level import detect_place as _dp2
            if _dp2(req.prompt) or (spec.world.level or {}).get("osm"):
                spec.world.scatter = [sc for sc in spec.world.scatter
                                      if 'building' not in sc.asset and 'lamp' not in sc.asset]
        except Exception:
            pass
        # generic-human aliases resolve to the man rig instead of generating
        # a new "npc" species from scratch
        _HUMAN_ALIASES = {"npc", "npcs", "guy", "person", "people", "villager",
                          "enemy", "soldier", "guard", "human",
                          # (2026-10-11) "three opponents" in the colosseum went to image-to-3D as a prop
                          "opponent", "opponents", "challenger", "challengers", "foe", "foes", "combatant", "combatants"}
        # ambient phenomena are ATMOSPHERE, not assets — weather/sky systems
        # already render them; generating a "snowflake" mesh is 30 wasted
        # CPU-minutes (caught live 2026-07-07 on the snowy-fox prompt)
        _AMBIENT = {"snow", "snowflake", "snowflakes", "rain", "raindrop",
                    "raindrops", "wind", "fog", "mist", "cloud", "clouds",
                    "star", "stars", "sunlight", "moonlight", "sky", "dawn",
                    "dusk", "sunset", "sunrise", "shadow", "shadows"}
        # EVERY GAME EXPLAINS ITSELF (2026-08-05): a game should tell you what
        # to do through a PERSON standing in the world, the way Pokémon does,
        # not a HUD line nobody reads. Asking the LLM for an "informant" was
        # unreliable — it wrote the intro text and skipped the character. So
        # a guide is added deterministically whenever a game has a mission and
        # nobody to explain it. The LLM may still name one; this only fills a
        # gap it left. Locked entities and pano worlds are left alone.
        # (2026-09-27) only on foot: a guide is someone you walk up to, and a
        # sailing game put one standing in the open sea beside the ship
        if (spec.objectives and not spec.world.pano
                and (spec.player.mode or "walk") == "walk"
                and "entities" not in (spec.locked or [])
                and not any(e.behavior == "guide" for e in spec.entities)
                and len(spec.entities) < 8
                # (2026-10-22) an ant in a giant kitchen was greeted by a woman forty times its height
                and library.default_height(spec.player.name or "man") >= 0.4):
            from app.game_export.spec import EntitySpec as _GES
            _gname = ("man" if any(e.behavior == "guard" for e in spec.entities)
                      else "woman")
            # A GUIDE WHO BELONGS THERE (2026-10-07): a pumpkin farm's guide was
            # a courier in a blue cycling suit, standing between the beds. The
            # place picks who tells you what to do, from people the library
            # already has, never the hero's own trade.
            import re as _gre
            _gset = ((req.prompt or "") + " " + str(getattr(spec.world, "name", "") or "")).lower()
            _ghero = (spec.player.name or "").lower().strip()
            for _gpat, _groles in (
                                   # (2026-12-18) asked first: "a robot gardener waters four greenhouses on mars" was met by a gardener in shirt sleeves
                                   # no air out there: whoever explains it wears a suit, the hero's own if need be
                                   (r"\b(moons?|lunar|mars|martian|asteroids?|comet|planet|alien world|outer space|in space|crater)\b", ("astronaut*",)),
                                   (r"\b(farm\w*|garden\w*|harvest\w*|orchard|allotment|crops?|vegetables?|pumpkins?)\b", ("gardener", "farmer")),
                                   (r"\b(western|frontier|saloon|cowboys?|cowgirls?|outlaws?|ranch)\b", ("sheriff", "ranger")),
                                   # (2026-10-16) a samurai's temple was explained by the park ranger in a lime shirt
                                   (r"\b(samurai|shoguns?|ninjas?|feudal|japan\w*|kyoto|edo|ronin|torii|pagodas?|shrines?|cherry blossoms?|sakura|shaolin|kung fu)\b", ("buddhist monk", "pilgrim")),
                                   (r"\b(villages?|hamlet|cottages?|countryside|shire)\b", ("gardener", "farmer")),
                                   (r"\b(space ?station|spaceship|starship|laboratory|lab)\b", ("scientist", "engineer")),
                                   # (2026-10-14) a desert canyon's guide was the forest ranger in a lime shirt
                                   (r"\b(deserts?|dunes?|sahara|oasis|caravan|badlands|wastelands?|mesas?)\b", ("wanderer", "explorer")),
                                   (r"\b(forest|woods|woodland|wilderness|jungle|mountains?|canyon|national park)\b", ("ranger", "explorer"))):
                if _gre.search(_gpat, _gset):
                    for _gr in _groles:
                        _same_ok = _gr.endswith("*")
                        _gr = _gr.rstrip("*")
                        if (_gr != _ghero or _same_ok) and (BACKEND_ROOT / "assets" / "library" / f"{_gr}_anim.glb").exists():
                            _gname = _gr
                            break
                    break
            spec.entities.append(_GES(
                name=_gname, behavior="guide", count=1, speed=0.0,
                height_m=library.default_height(_gname), hp=3))
            job.setdefault("notes", []).append(
                "a guide was added. They greet you and explain each objective")

        # A HEIST WITH NO GUARDS IS AN EMPTY BLOCK (2026-08-06).
        # Casting is LLM-luck: one build cast a noun that was neither in the
        # library nor named in the prompt, so every guard was dropped by the
        # invited-nouns rule and the level shipped with nothing to sneak past —
        # a silent, total loss of the game's premise. Behaviours the DESIGN
        # depends on now fall back to a library humanoid instead of vanishing.
        # Ambience entities keep the old behaviour: they are meant to be
        # skippable, and substituting for them is how you get a crowd of
        # identical men standing in for birds.
        _STRUCTURAL = {"guard", "guide", "hostile", "vehicle", "suspect"}

        _KIN = {"crocodile": "snake", "alligator": "snake", "gator": "snake", "lizard": "snake", "komodo": "snake", "eel": "snake", "serpent": "snake",
                "hyena": "wolf", "jackal": "wolf", "coyote": "wolf", "dingo": "wolf", "hound": "dog", "puppy": "dog",
                # A BUNNY IS NOT A DEER (2026-10-06): the garden's bunny went to the
                # quadruped fallback and three deer grazed the carrot beds; a small
                # animal is stood in for by a small one
                "bunny": "cat", "rabbit": "cat", "hare": "cat", "squirrel": "cat", "hedgehog": "cat",
                "chipmunk": "cat", "raccoon": "cat", "ferret": "cat", "guinea pig": "cat", "hamster": "cat",
                "panther": "tiger", "leopard": "tiger", "jaguar": "tiger", "cougar": "tiger", "puma": "tiger", "lion": "tiger", "lynx": "cat", "kitten": "cat",
                "ape": "gorilla", "chimp": "monkey", "chimpanzee": "monkey", "baboon": "monkey", "lemur": "monkey",
                "bison": "moose", "buffalo": "moose", "ox": "moose", "yak": "moose", "stag": "deer", "doe": "deer", "reindeer": "elk", "caribou": "elk", "antelope": "gazelle",
                "pony": "horse", "mule": "horse", "donkey": "horse", "camel": "horse", "zebra": "horse",
                "orca": "whale", "dolphin": "whale", "piranha": "fish", "trout": "fish", "salmon": "fish", "barracuda": "shark",
                "hawk": "dragon", "eagle": "dragon", "bat": "firefly", "moth": "firefly", "butterfly": "firefly", "bee": "firefly", "wasp": "firefly",
                "ghoul": "shadow wraith", "wraith": "shadow wraith", "spectre": "shadow wraith", "specter": "shadow wraith",
                # A MACHINE IS PLAYED BY A MACHINE (2026-09-29): enemy drones in an
                # asteroid field were played by dragons, the flying pattern's kin
                "drone": "space fighter", "fighter": "space fighter", "spaceship": "space fighter",
                "starship": "space fighter", "ufo": "space fighter", "saucer": "space fighter",
                "jet": "space fighter", "plane": "space fighter", "helicopter": "space fighter",
                "gunship": "space fighter", "satellite": "space fighter",
                "galleon": "pirate ship", "warship": "pirate ship", "frigate": "pirate ship",
                "ship": "pirate ship", "boat": "sailboat", "raft": "sailboat", "canoe": "sailboat"}
        _KIN_BY_PATTERN = {"quadruped": ("wolf", "deer"), "aquatic": ("shark", "fish"), "flying": ("dragon", "firefly")}

        def _creature_kin(kind: str, behavior: str):
            """The nearest library creature for a noun the library lacks: by name
            first, then by movement pattern (a hostile gets the fiercer kin)."""
            k = (kind or "").lower().strip().replace("_", " ")
            import re as _kre
            # (2026-10-22) a spider in a giant kitchen was played by a wolf: nothing
            # with fur stands in for a thing with six or eight legs
            if _kre.search(r"\b(spiders?|tarantulas?|scorpions?|beetles?|cockroach\w*|roach\w*|centipedes?|millipedes?|ticks?|mites?|crickets?|grasshoppers?|locusts?|mantis\w*|ladybirds?|ladybugs?|pillbugs?|woodlice|woodlouse|earwigs?|termites?|ants?|crabs?|lobsters?)\b", k):
                return None
            for word, kin in _KIN.items():
                # whole words: "combat drone" is a drone, not a bat
                if _kre.search(r"\b" + _kre.escape(word) + r"\b", k) and (ensure_playable(kin, verbose=False) or library.resolve(kin)):
                    return kin
            pair = _KIN_BY_PATTERN.get(guess_pattern(k))
            if not pair:
                return None
            for kin in (pair if behavior == "hostile" else pair[::-1]):
                if ensure_playable(kin, verbose=False) or library.resolve(kin):
                    return kin
            return None

        def _understudy(behavior: str):
            """(kind, glb) for a structural role whose own noun could not be
            cast, or (None, None) if even the fallbacks are missing."""
            if behavior not in _STRUCTURAL:
                return None, None
            ladder = (("car", "van", "truck") if behavior == "vehicle"
                      else ("man", "soldier", "thug", "knight", "detective", "woman"))
            for cand in ladder:
                glb2 = ensure_playable(cand, verbose=False) or library.resolve(cand)
                if glb2:
                    return cand, glb2
            return None, None

        # A HAUNTING HAS GHOSTS (2026-09-16). The extractor cast four wolves
        # for a haunted manor. Where the prompt reads as a haunting, an
        # animal hostile the prompt never named becomes a ghost, and any
        # ghost-word entity is marked spectral so the runtime draws it so.
        import re as _re5
        _GHOST_WORDS = ("ghost", "spirit", "spectre", "specter", "phantom", "wraith", "apparition", "shade", "poltergeist")
        _haunting = bool(_re5.search(r"\b(haunt\w*|ghost\w*|spirit\w*|spectr\w*|phantom\w*|wraith\w*|cursed|undead|poltergeist|seance|apparition)\b", (req.prompt or "").lower()))
        _ANIMALS = {"wolf", "wolves", "bear", "bears", "boar", "tiger", "lion", "fox", "dog", "dogs", "hound", "hounds", "rat", "rats", "spider", "spiders", "snake", "snakes", "bat", "bats", "crow", "crows"}
        # A TEAM OF TWO IS TWO (2026-10-14): "a husband and wife team of
        # paranormal investigators" was one investigator alone. A sentence that
        # makes its hero a pair gets the other half beside them, following:
        # the other spouse, sibling or partner, in the same line of work.
        _pp = (req.prompt or "").lower()
        _pair = _re5.search(r"\b(husband and wife|wife and husband|married couple|a couple of|the couple|brother and sister|sister and brother|twins|partners?|duo|two (?:investigators|detectives|explorers|hunters|friends|siblings))\b", _pp)
        if base_spec is None and _pair and not any(e.behavior == "follow" for e in spec.entities):
            from app.game_export.spec import EntitySpec as _PES
            _hn = (spec.player.name or "").lower()
            _fem = bool(_re5.search(r"\b(woman|wife|girl|lady|sister|mother|she|her)\b", _hn))
            _mate = "man" if _fem else "woman"
            spec.entities.append(_PES(name=_mate, behavior="follow", count=1, speed=max(2.2, spec.player.walk_speed or 2.2)))
            job.setdefault("notes", []).append(f"the hero is one of a pair ('{_pair.group(1)}'): the other ({_mate}) walks beside them")
        _unasked = []
        for ent in spec.entities:
            _en = ent.name.lower().strip()
            if any(w in _en for w in _GHOST_WORDS) and not _haunting:
                # (2026-09-29) the planner cast a ghost for the fog of "a foggy
                # victorian manor": a ghost the sentence never asked for leaves
                _unasked.append(ent)
                job.setdefault("notes", []).append(
                    f"the {_en} was left out: the prompt asked for no haunting")
            elif any(w in _en for w in _GHOST_WORDS):
                ent.spectral = True
                ent.speed = min(float(ent.speed or 1.2), 1.2)
                if ent.count > 3 and not job.get("_hunt"):   # a haunting is two or three, arriving one at a time; eleven is a crowd (a hunt keeps its count)
                    job.setdefault("notes", []).append(f"{ent.count} {_en}s is a crowd: a haunting keeps three")
                    ent.count = 3
            elif getattr(ent, "spectral", False) and not _haunting:
                # (2026-09-29) "a detective mystery in a foggy victorian manor"
                # came with three white ghosts wandering the lawn: the planner
                # set the flag for the fog. No ghost word, no ghost.
                ent.spectral = False
                job.setdefault("notes", []).append(
                    f"the {_en} is a person, not a ghost: the prompt asked for no haunting")
            elif _haunting and ent.behavior == "hostile" and _en in _ANIMALS and _en not in (req.prompt or "").lower():
                job.setdefault("notes", []).append(
                    f"a haunting has ghosts: the {ent.count} {_en} the AI cast are played as ghosts")
                ent.name = "ghost"; ent.spectral = True; ent.speed = 1.0; ent.count = min(ent.count, 3)
        spec.entities = [e for e in spec.entities if e not in _unasked]
        kept = []
        _dress_i = 0
        _toon_made = 0               # drawn people made in this build (one; the rest are queued)
        for ent in spec.entities:
            if ent.name.lower().strip() in _AMBIENT:
                job.setdefault("notes", []).append(
                    f"'{ent.name}' is atmosphere: rendered by the weather/sky system")
                continue
            # (2026-10-07) scenery that is the thing to collect is the pickups
            # already: five static "kites" stood beside five kite pickups
            _stem = ent.name.lower().strip().rstrip("s")
            if ent.behavior == "static" and _stem and any(o.kind == "collect" and _stem in (o.label or "").lower() for o in spec.objectives):
                job.setdefault("notes", []).append(f"the {ent.name} scenery is left out: the pickups are the {ent.name}")
                continue
            ekind = "man" if (ent.name.lower() in _HUMAN_ALIASES or getattr(ent, "spectral", False)) else ent.name   # a ghost is played by the walker, drawn spectral
            # A ROLE IS NOT A BODY (2026-12-13). An audit of the library found meshes filed under
            # role words by old builds: "guide" is a car lying on its side, "rival" a purple
            # flower, "mice" a mouse on its back. A person named only by their part in the game
            # is the generic person, dressed by the setting below; a plural or a spaced spelling
            # is played by the rigged figure the library already has.
            if ent.behavior != "vehicle" and ekind.lower().strip() in ("guide", "guides", "rival", "rivals"):
                ekind = "man"
            _same = {"mice": "mouse", "water bender": "waterbender", "water_bender": "waterbender", "cat burglar": "burglar", "cat_burglar": "burglar", "lost cub": "cub", "lost_cub": "cub"}.get(ekind.lower().strip())
            if _same and (BACKEND_ROOT / "assets" / "library" / f"{_same}_anim.glb").exists():
                ekind = _same
            # A WOMAN IS NOT A THUG (2026-10-13): "woman" was folded into the
            # generic man, and the man is swapped for the light walkers (the
            # hoodie, the shirt and boots), so the lighthouse's guide, written
            # as a woman, was a man in a hoodie. She keeps the woman's figure.
            if ekind == "man" and not getattr(ent, "spectral", False) \
                    and _fre.search(r"\b(woman|women|girl|lady|ladies|mother|grandmother|granny|sister|wife|aunt|daughter|widow|matron|nun|she)\b", ent.name.lower()) \
                    and (BACKEND_ROOT / "assets" / "library" / "woman_anim.glb").exists():
                ekind = "woman"
            # A SHOGUN'S GUARDS ARE SAMURAI (2026-10-11): a ninja crept past six
            # men in jeans and hoodies in a feudal castle. In a period setting a
            # generic guard or foe wears the period, from a figure the library
            # has, never the hero's own.
            if ekind == "man" and ent.behavior in ("guard", "hostile") and not getattr(ent, "spectral", False):
                _era_s = ((req.prompt or "") + " " + str(getattr(spec.world, "name", "") or "") + " " + (spec.title or "")).lower()
                for _epat, _efig in ((r"\b(japan\w*|samurai|ninjas?|shogun\w*|feudal|edo|ronin|daimyo|kyoto)\b", ("samurai", "ninja")),
                                     # (2026-10-22) a viking hero's foes were men in hoodies: the raided coast's defenders
                                     (r"\b(vikings?|norse|longships?|fjords?)\b", ("viking", "knight")),
                                     # an arena's opponents are gladiators, the hero's own figure if need be
                                     (r"\b(roman|rome|colosseum|coliseum|gladiators?|legion\w*|centurions?)\b", ("gladiator", "gladiator*")),
                                     (r"\b(western|frontier|saloon|cowboys?|outlaws?|high noon|sheriff)\b", ("bandit", "cowboy")),
                                     (r"\b(medieval|knights?|castles?|kingdom|crusade\w*|palaces?|princes?|princess\w*|royal\w*)\b", ("knight", "knight*"))):   # the soldier is modern: camouflage and a rifle
                    if _fre.search(_epat, _era_s):
                        _hero_n = (spec.player.name or "").lower().strip()
                        for _ef in _efig:
                            _ef_same = _ef.endswith("*")
                            _ef = _ef.rstrip("*")
                            if (_ef != _hero_n or _ef_same) and (BACKEND_ROOT / "assets" / "library" / f"{_ef}_anim.glb").exists():
                                ekind = _ef; ent.name = _ef
                                job.setdefault("notes", []).append(f"the {ent.behavior}s are {_ef}s: they belong to the setting")
                                break
                        break
            # A KNIGHT'S GUIDE IS NOT IN JEANS (2026-10-12): the guards wore the
            # period, but the guide and the passers-by were still the modern man.
            # A generic person who is not a foe wears the period too: a civilian
            # of the setting the library has, picked by the seed.
            elif ekind in ("man", "woman") and ent.behavior in ("guide", "wander", "follow", "static", "flee") and not getattr(ent, "spectral", False):
                _era_s = ((req.prompt or "") + " " + str(getattr(spec.world, "name", "") or "") + " " + (spec.title or "")).lower()
                for _epat, _efig in ((r"\b(japan\w*|samurai|ninjas?|shogun\w*|feudal|edo|ronin|daimyo|kyoto)\b", ("buddhist_monk", "samurai")),
                                     (r"\b(vikings?|norse|longships?|fjords?)\b", ("viking", "fisherman", "shepherd", "blacksmith")),
                                     (r"\b(western|frontier|saloon|cowboys?|outlaws?|high noon|sheriff)\b", ("cowboy", "sheriff")),
                                     (r"\b(medieval|knights?|castles?|kingdom|crusade\w*|dragons?|princess)\b", ("shepherd", "blacksmith", "wizard"))):
                    if _fre.search(_epat, _era_s):
                        _hero_n = (spec.player.name or "").lower().strip()
                        _pool = [f for f in _efig if f != _hero_n and f != (spec.player.rider or "") and (BACKEND_ROOT / "assets" / "library" / f"{f}_anim.glb").exists()]
                        if _pool:
                            _ef = _pool[(spec.seed or 0) % len(_pool)]
                            ekind = _ef; ent.name = _ef
                            job.setdefault("notes", []).append(f"the {ent.behavior} is a {_ef.replace('_', ' ')}: they belong to the setting")
                        break
            # A DRAWN WORLD'S PEOPLE ARE DRAWN (2026-10-21). The hero of a cartoon game was made
            # in its look (2026-10-06) but the people round him were not: a photographed ranger
            # stood in a cartoon fox's forest, a man and a gardener among the candy cupcakes. A
            # person in a drawn world is played by the drawn version of their role: from the
            # library when it has one; otherwise the first is made now (once, then free) and
            # any others are queued and cast from the next build. The user approved the cost.
            _NLOOK = {"cartoon": "toon", "kawaii": "toon", "comic": "toon", "storybook": "toon",
                      "watercolor": "toon", "anime": "anime", "claymation": "clay"}.get(spec.style or "")
            if (_NLOOK and not getattr(ent, "spectral", False) and getattr(spec, "genre", "adventure") != "factory"
                    and not ekind.startswith(_NLOOK + " ") and guess_pattern(ekind) == "biped"):
                _tk = f"{_NLOOK} {ekind}"
                _tfile = BACKEND_ROOT / "assets" / "library" / f"{_tk.replace(' ', '_')}_anim.glb"
                if _tfile.exists():
                    ekind = _tk
                elif _toon_made < 1:
                    _toon_made += 1
                    try:
                        stage(f"drawing the {ent.name} in the game's look (first time only; {_gen_eta()})")
                        _ensure_asset_limited(_tk, 12 * 60, verbose=False)
                        if ensure_playable(_tk, verbose=False):
                            ekind = _tk
                            job.setdefault("notes", []).append(f"the {ent.name} is drawn in the game's look: '{_tk}' (made once, then free)")
                    except Exception as _te:
                        job.setdefault("notes", []).append(f"drawn {ent.name} skipped ({type(_te).__name__})")
                else:
                    try:
                        _ensure_asset_limited(_tk, 0.5, verbose=False)
                        job.setdefault("notes", []).append(f"the {ent.name} is being drawn in the game's look in the background; the next build casts it")
                    except Exception:
                        pass
            # A HEN IS A HEN (2026-12-17): "a farmer feeds five chickens" kept five fireflies, the nearest thing
            # that flies. The library has no bird of the yard, so the runtime draws the flock itself (FLOCK):
            # hens that scratch, peck and run from whoever walks at them
            if (_fre.fullmatch(r"(chickens?|hens?|roosters?|cockerels?|chicks?|poultry)", ekind.lower().strip())
                    and ent.behavior not in ("hostile", "guard", "vehicle")
                    and not (ensure_playable(ekind, verbose=False) or library.resolve(ekind))):
                ent.name = "chicken"; ent.asset = "proc:chicken"; ent.behavior = "wander"; ent.height_m = 0.42
                ent.count = max(1, min(12, int(ent.count or 1)))
                kept.append(ent)
                job.setdefault("notes", []).append(f"the chickens are drawn by the runtime: {ent.count} hens that scratch, peck and scatter")
                continue
            # A SQUID IS A SQUID (2026-12-18): "a deep sea diver ... escapes a giant squid" was chased by a shark, the
            # nearest thing that swims. The library has no squid and no octopus, and eight arms that curl are not
            # a stand-in's to play: the runtime builds one (proc/creatures.js). height_m is the mantle's length
            _ck = _fre.search(r"\b(squids?|krakens?|cuttlefish|octopus(?:es)?|octopi)$", ekind.lower().strip().replace("_", " "))
            if _ck and ent.behavior != "vehicle" and not (ensure_playable(ekind, verbose=False) or library.resolve(ekind)):
                _oct = _ck.group(1).startswith("octop")
                _big = bool(_fre.search(r"\b(giant|colossal|huge|enormous|monstrous|monster|krakens?)\b",
                                        ekind.lower() + " " + (req.prompt or "").lower()))
                ent.asset = "proc:octopus" if _oct else "proc:squid"
                ent.height_m = (1.1 if _oct else 2.0) if _big else (0.3 if _oct else 0.35)
                ent.count = max(1, min(12 if not _big else 3, int(ent.count or 1)))
                kept.append(ent)
                job.setdefault("notes", []).append(
                    f"the {ekind} is built by the runtime: a mantle, the great eyes and arms that curl"
                    + (", a giant" if _big else ""))
                continue
            # A CRAB IS A CRAB, A RAY A RAY (2026-12-19): "a diver photographs a jellyfish, a crab and a manta ray"
            # had no crab at all (the library has none, and it was skipped) and a plain fish for the ray. The
            # runtime builds both (proc/creatures.js). height_m is the shell's width, or the wingspan
            _ck2 = _fre.search(r"\b(crabs?|lobsters?|manta rays?|mantas?|sting ?rays?|devil rays?|rays?)$", ekind.lower().strip().replace("_", " "))
            if _ck2 and ent.behavior != "vehicle" and not (ensure_playable(ekind, verbose=False) or library.resolve(ekind)):
                _crab = _ck2.group(1).startswith(("crab", "lobster"))
                _big2 = bool(_fre.search(r"\b(giant|colossal|huge|enormous|monstrous|monster)\b", ekind.lower())
                             or _fre.search(r"\b(giant|colossal|huge|enormous|monstrous|monster)\s+(?:[a-z]+\s+)?" + _fre.escape(_ck2.group(1)), (req.prompt or "").lower()))
                _manta = "manta" in ekind.lower() or "devil" in ekind.lower()
                ent.asset = "proc:crab" if _crab else "proc:ray"
                ent.height_m = ((1.8 if _big2 else 0.3) if _crab else (5.5 if _big2 else 3.4 if _manta else 1.2))
                ent.count = max(1, min(3 if _big2 else (10 if _crab else 5), int(ent.count or 1)))
                kept.append(ent)
                job.setdefault("notes", []).append(
                    f"the {ekind} is built by the runtime: " + ("a shell, eight legs that step sideways, two claws" if _crab else "wings that beat from shoulder to tip, horns, a whip of a tail"))
                continue
            # prefer the ANIMATED variant (real gait — no gliding); static fallback
            glb = ensure_playable(ekind, verbose=False) or library.resolve(ekind)
            # A CREATURE TAKES ITS KIN (2026-09-21). A crocodile the library
            # lacked went to image-to-3D generation, which can hang a build for
            # an hour, and came out as a man. A creature is played by its
            # nearest kin in the library first (a crocodile by the snake, a
            # hyena by the wolf), with a note; generation is the last resort.
            if not glb and guess_pattern(ekind) != "biped":
                kin = library.stand_in(ekind) or _creature_kin(ekind, ent.behavior)   # (2026-12-14) the thesaurus first: a wyvern was played by a firefly
                # AN INVENTED CREATURE IS LEFT OUT, NOT STOOD IN FOR (2026-10-07):
                # the planner adds ambience the sentence never asked for, and the
                # kin rule then put five deer in a rainy city alley for its rats,
                # fireflies for its pigeons and a deer in a canyon for a scorpion.
                # Only a creature the sentence names, or one a mission needs, may
                # be played by a kin; the rest are dropped.
                _said = any(w and _fre.search(r"\b" + _fre.escape(w) + r"s?\b", (req.prompt or "").lower())
                            for w in ekind.lower().replace("_", " ").split() if len(w) > 2)
                _needed = ent.behavior in ("hostile", "flee", "guard", "follow", "suspect", "customer", "vehicle") \
                    or any(o.kind == "defeat" and (ekind.lower() in (o.label or "").lower()) for o in spec.objectives)
                if kin and not _said and not _needed:
                    job.setdefault("notes", []).append(
                        f"the {ekind} the planner added is left out: the sentence did not ask for one and the library has none")
                    continue
                if kin:
                    # THE PROMPT'S OWN CREATURE IS MADE (2026-09-29). A kin stands in
                    # for this build, but a creature the sentence named is queued
                    # for generation in the background, so the next build casts the
                    # real one instead of the dragon standing in for a drone.
                    _named = any(w and w in (req.prompt or "").lower()
                                 for w in ekind.lower().replace("_", " ").split())
                    _queued = False
                    if _named and (library.main_engine_ready() or __import__("os").environ.get("FS_FALLBACK_GEN", "1").strip() != "0"):
                        try:
                            _ensure_asset_limited(ekind, 0.5, verbose=False)
                            _queued = True
                        except Exception:
                            _queued = False
                    job.setdefault("notes", []).append(
                        f"the {ekind} is played by the {kin} in this build: your library has no {ekind}"
                        + (f"; the real {ekind} is being made in the background and the next build casts it"
                           if _queued else
                           f" (a prompt that names a {ekind} creates one, then it is free forever)"))
                    ekind = kin
                    glb = ensure_playable(ekind, verbose=False) or library.resolve(ekind)
            # (2026-09-27) a name the planner joined with underscores is still
            # the prompt's words: "robot_goalkeeper" was skipped as imagined in
            # a prompt that said "a robot goalkeeper" outright
            if not glb and not any(w and w in req.prompt.lower()
                                   for w in ekind.lower().replace("_", " ").replace("-", " ").split()):
                # INVITED NOUNS ONLY (2026-07-07): the LLM sometimes invents
                # ambience entities (an owl for a night forest). Lovely when
                # cached, but an uninvited noun must never cost 35 CPU-minutes
                # of generation. Skip with a note; prompt-named nouns still
                # generate like always.
                # (2026-10-22) a person stands in for a person, never for a creature: the
                # giant kitchen's invented spider was played by a man in a leather jacket
                _beast = (guess_pattern(ekind) != "biped" or library.default_height(ekind) < 0.6
                          or bool(_fre.search(r"\b(spiders?|scorpions?|beetles?|ants?|insects?|bugs?|roach\w*|cockroach\w*|centipedes?|worms?|snakes?|rats?|mice|mouse|bats?|crabs?|flies|fly|wasps?|bees?)\b", ekind.lower())))
                sub, glb = (None, None) if _beast else _understudy(ent.behavior)
                if not glb:
                    job.setdefault("notes", []).append(
                        f"the AI imagined '{ekind}' for this world. It's not in "
                        f"your library yet, so it was skipped. Mention '{ekind}' in "
                        f"a prompt or edit to create it once (then it's free forever)")
                    continue
                job.setdefault("notes", []).append(
                    f"'{ekind}' isn't in your library, so the {ent.behavior} is "
                    f"played by '{sub}': the level keeps its {ent.behavior}s")
                ekind = sub
            # (2026-12-14) the nearest thing on the shelf before anything is made on the spot
            if not glb and not _factory_genre:
                _sk = library.stand_in(ekind)
                if _sk:
                    glb = (ensure_playable(_sk, verbose=False) if guess_pattern(_sk) in ("biped", "quadruped") and ent.behavior != "static" else None) or library.resolve(_sk)
                    if glb:
                        job.setdefault("notes", []).append(f"'{ekind}' isn't in your library: played by its '{_sk}'")
                        ekind = _sk
            # a factory draws its own machines: nothing here is generated for it
            if not glb and not _factory_genre:
                # THE SAME PIPELINE FOR EVERY NOUN (2026-07-06): entities and
                # props generate exactly like the player does — a missing
                # monkey or bottle is created once, cached in the library
                # forever. This is what makes "anything at scale" true.
                try:
                    from app.game_export.generate import ensure_asset
                    stage(f"creating '{ekind}': image → 3D mesh "
                          f"(first time only; {_gen_eta()})")
                    if not _ensure_asset_limited(ekind, 4 * 60, verbose=True):
                        job.setdefault("notes", []).append(
                            f"'{ekind}' is still being created in the background (over four minutes); skipped in this build")
                    glb = ensure_playable(ekind, verbose=False) or library.resolve(ekind)
                    if glb:
                        job.setdefault("notes", []).append(
                            f"'{ekind}' was CREATED for this game and saved to your library")
                except Exception as ge:
                    job.setdefault("notes", []).append(
                        f"entity '{ekind}' generation failed ({type(ge).__name__}). Skipped")
            # NOBODY IS CAST AS A STATUE WITHOUT A WORD (2026-12-13). When the rig bake fails,
            # ensure_playable hands back the unrigged mesh, and three ronin stood in a T-pose
            # and slid at the hero with no note anywhere. A person who has to move and has no
            # skeleton is played by a rigged understudy, and the build says so; an animal keeps
            # its own mesh (a kin of another species is worse than a glide) and the build says so.
            if (glb and not str(glb).startswith("proc:") and not _factory_genre
                    and ent.behavior not in ("static", "vehicle")
                    and guess_pattern(ekind) in ("biped", "quadruped")
                    and str(glb).lower().endswith(".glb") and not _glb_rigged(glb)):
                # only a known human trade takes a human understudy: a robot or a snowman
                # that could not be rigged is not a man in a hoodie
                from app.game_export.generate import _BIPED as _HUMANS
                _is_person = (ekind.lower().replace("_", " ").split() or [""])[-1] in _HUMANS
                if guess_pattern(ekind) == "biped":
                    _us = None
                    for _uc in (("man", "woman") if _is_person else ()):
                        _ug = ensure_playable(_uc, verbose=False)
                        if _ug and _glb_rigged(_ug):
                            _us = (_uc, _ug); break
                    if _us:
                        job.setdefault("notes", []).append(
                            f"the {ekind} has no skeleton yet (the rig bake did not finish), so a {_us[0]} plays the part in this build")
                        ekind, glb = _us
                    else:
                        job.setdefault("notes", []).append(f"the {ekind} has no skeleton yet: it stands still in this build")
                else:
                    job.setdefault("notes", []).append(f"the {ekind} has no skeleton yet: it glides without a gait in this build")
            if glb:
                ent.name = ekind
                # NPCs GET THE LIGHT BAKE (2026-08-07). man_anim.glb is 49MB:
                # 478,407 triangles and 4K textures. As a background NPC its
                # texture never finished landing, so the informant and the
                # guards rendered as untextured grey mannequins while the
                # crowd — which already uses the light bake — looked right.
                # walker.glb is that same rig decimated with 512px maps and
                # the identical idle/walk/run/attack clip set, which is
                # exactly what scripts/_bake_walker.py exists to produce. The
                # PLAYER keeps the full-resolution asset; it is the one
                # character the camera ever gets close to.
                _light = BACKEND_ROOT / "assets" / "library" / "walker.glb"
                if Path(str(glb)).name == "man_anim.glb" and _light.exists():   # (2026-10-14) "woman_anim.glb" ends with "man_anim.glb" too: every woman became the hoodie walker
                    # DRESSED (2026-09-29): walker.glb is the base body in its
                    # underwear, and it was every guide, guard and villager in
                    # every game. The clothed walkers are the same rig and the
                    # same clips; a background person takes one of those, in
                    # turn, and never the one the player is wearing.
                    _wl = BACKEND_ROOT / "assets" / "library"
                    # (2026-10-11) the courier walker is a white cycling suit that reads
                    # as a figure undressed, and stood as the guide in a candlelit
                    # library; background people are the hoodie and the shirt-and-boots
                    # (2026-10-30) the everyday walkers first (baked from the HD people); the
                    # hoodie with its bat only when nothing else was baked
                    _pn = (spec.player.name or "").lower().strip()
                    _dressed = ([w for w in ("walker_man.glb", "walker_woman.glb", "walker_detective.glb", "walker_photographer.glb")
                                 if (_wl / w).exists() and w[len("walker_"):-4] != _pn]
                                or [w for w in ("walker_thug.glb", "walker_detective.glb")
                                    if (_wl / w).exists() and w[len("walker_"):-4] != _pn])
                    if _dressed:
                        glb = str(_wl / _dressed[_dress_i % len(_dressed)])
                        _dress_i += 1
                    else:
                        glb = str(_light)
                    job.setdefault("notes", []).append(
                        f"{ent.behavior} uses a light walker bake, {Path(glb).stem} "
                        f"(man_anim is 49MB. Too heavy for a background NPC)")
                ent.asset = glb
                if ent.height_m == 1.0:
                    ent.height_m = library.default_height(ekind)
                    if ent.height_m == 1.0 and guess_pattern(ekind) == "static":
                        ent.height_m = 0.5   # unknown props default small, not person-sized
                else:
                    # A CAT IS A CAT'S HEIGHT (2026-10-24): "a firefighter rescuing a cat"
                    # was planned with a 1.7 m cat, a lynx on the window sill as tall as
                    # the firefighter. A small animal the planner sized more than twice
                    # its kind is sized by its kind, unless the sentence made it giant
                    try:
                        _th = library._true_height(ekind.lower())
                        if (_th is not None and _th < 1.0 and ent.height_m > _th * 2.2
                                and not _fre.search(r"\b(giant|huge|enormous|colossal|gigantic|kaiju|titan\w*|mega)\b", (req.prompt or "").lower())):
                            job.setdefault("notes", []).append(f"{ekind}: planned at {ent.height_m} m, sized to its kind ({_th} m)")
                            ent.height_m = _th
                    except Exception:  # noqa: BLE001 - a size check never loses an entity
                        pass
                kept.append(ent)
            else:
                sub, glb2 = _understudy(ent.behavior)
                if glb2:
                    ent.name = sub
                    ent.asset = glb2
                    if ent.height_m == 1.0:
                        ent.height_m = library.default_height(sub)
                    kept.append(ent)
                    job.setdefault("notes", []).append(
                        f"'{ekind}' could not be cast, so the {ent.behavior} is "
                        f"played by '{sub}': the level keeps its {ent.behavior}s")
                else:
                    job.setdefault("notes", []).append(
                        f"entity '{ekind}' not in library yet. Skipped")
        spec.entities = kept

        # PLACED ITEMS (Phase 42 Inspector): explicit-coordinate objects from
        # click-to-place edits. Procedural prop kinds render instantly in the
        # runtime; any other noun resolves through the same casting ladder as
        # entities. Placed items are ALWAYS user-invited (they come from an
        # edit, never LLM invention), so unknown nouns may generate.
        # NYC KIT (2026-08-06): the city's facade families, droppable one at a
        # time. These are not library GLBs — there is no such asset — they are
        # the SAME generator the block is built from, called for one footprint.
        # Dropping a "brownstone" therefore gets real punched windows, not a
        # box wearing a photograph of some.
        _PROC_ALIASES = {"house": "brownstone", "hut": "building", "cabin": "building",
                         "cottage": "brownstone", "shack": "building",
                         "tower": "skyscraper", "highrise": "skyscraper",
                         "high-rise": "skyscraper", "office": "skyscraper",
                         "office tower": "skyscraper", "glass tower": "skyscraper",
                         "walkup": "brownstone", "walk-up": "brownstone",
                         "apartment": "brownstone", "tenement": "brownstone",
                         "townhouse": "brownstone", "row house": "brownstone",
                         "loft": "warehouse", "factory": "warehouse",
                         "warehouse building": "warehouse",
                         "bodega": "storefront", "shop": "storefront",
                         "store": "storefront", "deli": "storefront",
                         "cafe": "storefront", "restaurant": "storefront",
                         "bank": "limestone", "courthouse": "limestone",
                         "library building": "limestone",
                         "stone": "rock", "boulder": "rock", "lamp post": "lantern", "lamppost": "lantern", "street lamp": "lantern",
                         "hay bale": "haybale", "water tower": "watertower", "gravestone": "tombstone", "headstone": "tombstone",
                         "market stall": "stall", "satellite dish": "dish", "torii gate": "torii", "traffic light": "trafficlight",
                         "hitching post": "hitchpost", "cart": "wagon", "boat": "rowboat",
                         "fire": "campfire", "bonfire": "campfire", "bus stop": "busstop", "bus shelter": "busstop", "ice block": "iceblock", "block of ice": "iceblock",
                         "note": "book", "letter": "book", "scroll": "book",
                         "tome": "book", "signpost": "sign", "signboard": "sign",
                         "box": "crate", "treasure": "chest", "treasure chest": "chest",
                         "wall": "fence", "railing": "fence", "barrier": "fence",
                         "hedge": "fence", "gate": "fence", "palisade": "fence"}
        _PROC_PROPS = {"book", "sign", "chest", "building", "rock", "beacon",
                       "campfire", "fence",
                       # (2026-12-30) the things a description names, built by the runtime
                       "barrel", "crate", "haybale", "well", "scarecrow", "flag", "tent", "cannon", "watertower", "wagon",
                       "tombstone", "lantern", "hitchpost", "stall", "igloo", "anchor", "fountain", "dish", "torii", "bell",
                       "trafficlight", "windmill", "cactus", "rowboat", "statue", "torch", "iceblock", "busstop", "vines",
                       "footbridge", "ropebridge", "bank", "anvil",
                       "cherrytree", "snowmobile", "rover", "kelp", "clam", "gclock", "fireplace", "piano", "bookcase",
                       "candlestand", "candelabra", "portrait", "armchair", "armour", "chandelier",
                       # facade families — see procProp/buildFacadeBox
                       "brownstone", "skyscraper", "warehouse", "storefront",
                       "limestone"}
        kept_items = []
        for it in spec.world.placed_items:
            k = _PROC_ALIASES.get((it.kind or "").lower().strip(),
                                  (it.kind or "").lower().strip())
            it.kind = k
            if k in _PROC_PROPS:
                kept_items.append(it)
                continue
            if it.asset:                       # re-export of a resolved spec
                kept_items.append(it)
                continue
            # LIVING PLACEMENTS: prefer the already-baked ANIMATED variant so
            # a placed cat breathes its idle instead of freezing in bind pose
            # (never triggers a bake — only uses what's cached)
            _anim_glb = BACKEND_ROOT / "assets" / "library" / f"{library.cast(k).replace(' ', '_')}_anim.glb"   # (2026-12-31) never a model judged poor by eye
            glb = (str(_anim_glb) if _anim_glb.exists() else None) \
                or library.resolve(k)
            if not glb and not _factory_genre:        # (2026-12-14) the nearest thing on the shelf first
                _sk = library.stand_in(k)
                if _sk:
                    glb = library.resolve(_sk)
                    if glb:
                        job.setdefault("notes", []).append(f"placed '{k}' isn't in your library: its '{_sk}' stands there")
            if not glb and not _factory_genre:
                try:
                    from app.game_export.generate import ensure_asset
                    stage(f"creating '{k}': image → 3D mesh "
                          f"(first time only; {_gen_eta()})")
                    ensure_asset(k, verbose=True)
                    glb = library.resolve(k) or ensure_playable(k, verbose=False)
                    if glb:
                        job.setdefault("notes", []).append(
                            f"'{k}' was CREATED for this game and saved to your library")
                except Exception as ge:
                    job.setdefault("notes", []).append(
                        f"placed '{k}' generation failed ({type(ge).__name__}). Skipped")
            if glb:
                it.asset = glb
                if not it.height_m:
                    it.height_m = library.default_height(k)
                kept_items.append(it)
            else:
                job.setdefault("notes", []).append(
                    f"placed item '{k}' could not be resolved. Skipped")
        # DEFAULT RULES (Phase 44): props ship with their honest behaviors on —
        # firelight repels hostiles, solid things block them. Chips can toggle.
        for it in kept_items:
            if it.kind in ("campfire", "beacon") and "safe_zone" not in it.rules and "safe_zone" not in it.rules_off:
                it.rules.append("safe_zone")
            if it.collide and "blocks_enemies" not in it.rules and "blocks_enemies" not in it.rules_off:
                it.rules.append("blocks_enemies")
        # PLACEMENTS NEVER STACK (2026-07-08): a new item that lands on an
        # earlier one (LLM echoing existing coordinates) gets nudged aside —
        # the sign must stand BESIDE the campfire, not inside it.
        import math as _math
        for _i, it in enumerate(kept_items):
            for prev in kept_items[:_i]:
                dx, dz = it.x - prev.x, it.z - prev.z
                d = _math.hypot(dx, dz)
                if d < 1.6:
                    ang = _math.atan2(dz, dx) if d > 1e-6 else 0.8
                    it.x = round(prev.x + _math.cos(ang) * 1.9, 2)
                    it.z = round(prev.z + _math.sin(ang) * 1.9, 2)
        spec.world.placed_items = kept_items

        # COLLECTIBLES LOOK LIKE THE PROMPT'S NOUN: when an entity matches a
        # collect label ("fire flame" ↔ "fire flames"), its generated mesh
        # BECOMES the collectible instead of the generic orb — the 30 CPU
        # minutes spent creating it are finally visible in-game. The entity
        # stops being an NPC.
        def _words(s: str) -> set:
            return {w.rstrip("s") for w in (s or "").lower().split() if w}
        # (2026-12-30) was named _singular: a second function of that name inside this one hid the module's own
        # from every line above it, and "place a campfire here" with a spot clicked died on an unbound name
        def _singular_head(s: str) -> str:
            # (2026-10-25) only the head noun is plural, and "glass" is not: "glass shards" was made as "gla shard"
            ws = (s or "").lower().split()
            if not ws:
                return ""
            w = ws[-1]
            ws[-1] = w[:-3] + "y" if w.endswith("ies") else w if w.endswith("ss") else w[:-2] if w.endswith(("ches", "shes")) else w[:-1] if w.endswith("s") and len(w) > 3 else w
            return " ".join(ws)
        for ob in spec.objectives:
            if ob.kind != "collect":
                continue
            for ent in list(spec.entities):
                if ent.asset and _words(ent.name) & _words(ob.label):
                    ob.asset = ent.asset
                    spec.entities.remove(ent)
                    break
        # COLLECTIBLE LABELS GENERATE TOO: "collect 6 fireflies" must produce
        # firefly meshes even when the extractor casts no matching entity —
        # the label is a noun like any other (fireflies-stayed-orbs fix).
        # GENERIC collectible labels ("food", "supplies", "treasures") never
        # deserve a 35-minute mesh generation — they render as the glowing
        # pickups, with a note pointing at the specific-noun path instead
        _GENERIC_COLLECT = {"food", "meal", "supply", "supplies", "item",
                            "thing", "treasure", "star", "coin", "point",
                            "orb", "token", "collectible", "pickup", "loot",
                            "resource", "goodie", "snack",
                            # (2026-10-11) a trick or a photograph is a thing you do, not a
                            # thing you pick up: "land five tricks" collected five orange cubes
                            "trick", "photograph", "photo", "picture", "snapshot", "shot",
                            "selfie", "combo", "flip", "stunt", "jump", "move",
                            # (2026-10-13) evidence and readings are gathered, not modelled:
                            # "gathering evidence of the entity" spent 25 minutes generating
                            # an "evidence" mesh and timed the whole build out
                            "evidence", "reading", "sample", "proof", "sign", "trace",
                            "recording", "memory", "secret", "rumour", "rumor", "lead", "data"}
        # (2026-10-26) a grain is too small to pick up one at a time: "a miller grinding flour" collected
        # glowing orbs for "grains". Bulk goods come in sacks and sheaves
        _BULK = {"grain": "grain sack", "grains": "grain sacks", "flour": "flour sack", "wheat": "wheat sheaf", "rice": "rice sack",
                 "corn": "corn sack", "barley": "barley sheaf", "oats": "oat sheaf", "sugar": "sugar sack", "coffee": "coffee sack",
                 "salt": "salt sack", "seeds": "seed sack", "seed": "seed sack", "hay": "hay bale"}
        for ob in spec.objectives:
            if ob.kind == "collect" and not ob.asset and (ob.label or "").strip().lower() in _BULK:
                _b = _BULK[(ob.label or "").strip().lower()]
                ob.label = _b if (ob.count or 1) == 1 or _b.endswith("s") else _b + "s"
        for ob in spec.objectives:
            if ob.kind != "collect" or ob.asset:
                continue
            sing = _singular_head(ob.label)
            if not sing or sing in _AMBIENT:
                continue
            # (2026-12-14) gold is the runtime's own: a nugget is built in code, never made on the spot
            if _fre.fullmatch(r"(?:gold(?:en)? )?nuggets?|gold ore|gold|lumps? of gold", sing):
                job.setdefault("notes", []).append(f"'{ob.label}': gold nuggets built in code")
                continue
            if _fre.fullmatch(r"(?:[a-z]+ )?(?:coins?|doubloons?|ducats?|sovereigns?|florins?|penn(?:y|ies)|tokens?|potions?|elixirs?|vials?|philtres?|tonics?|flasks?|feathers?|quills?|plumes?|hearts?|stars?|pearls?|arrows?|bows?|longbows?|batter(?:y|ies)|ropes?|lassos?)|gold pieces?|pieces? of eight|power cells?|fuel cells?|energy cells?", sing):
                job.setdefault("notes", []).append(f"'{ob.label}': built in code by the runtime")
                continue
            if _fre.fullmatch(r"(?:treasure |sea |old |secret )?(?:maps?|charts?)", sing):
                job.setdefault("notes", []).append(f"'{ob.label}': a chart drawn in code")
                continue
            if sing.split()[-1] in _GENERIC_COLLECT:
                job.setdefault("notes", []).append(
                    f"'{ob.label}' renders as glowing pickups. Name a specific "
                    f"thing ('fish', 'bones', 'apples') to generate a real mesh for it")
                continue
            # (2026-12-19) an animal to find or photograph that the runtime builds is built, not a glowing orb
            _cpk = _fre.search(r"\b(crab|lobster|manta ray|manta|sting ?ray|devil ray|ray|squid|octopus)$", sing.lower().strip())
            if _cpk and not library.resolve(sing) and not _factory_genre:
                _w = _cpk.group(1)
                _kind = "crab" if _w in ("crab", "lobster") else "squid" if _w == "squid" else "octopus" if _w == "octopus" else "ray"
                ob.asset = "proc:" + _kind
                ob.size_m = {"crab": 0.3, "squid": 0.35, "octopus": 0.3}.get(_kind, 3.4 if ("manta" in _w or "devil" in _w) else 1.2)
                job.setdefault("notes", []).append(f"'{ob.label}' to find: built by the runtime, alive")
                continue
            glb = library.resolve(sing)
            if not glb and not _factory_genre:        # (2026-12-14) the nearest thing on the shelf first
                _sk = library.stand_in(sing)
                if _sk:
                    glb = library.resolve(_sk)
                    if glb:
                        job.setdefault("notes", []).append(f"'{ob.label}' to collect: the library's '{_sk}'")
            if not glb and not _factory_genre:
                try:
                    from app.game_export.generate import ensure_asset
                    stage(f"creating '{sing}': image → 3D mesh "
                          f"(first time only; {_gen_eta()})")
                    ensure_asset(sing, verbose=True)
                    glb = library.resolve(sing)
                    if glb:
                        job.setdefault("notes", []).append(
                            f"'{sing}' was CREATED for this game and saved to your library")
                except Exception as ge:
                    job.setdefault("notes", []).append(
                        f"collectible '{sing}' generation failed "
                        f"({type(ge).__name__}). Glowing orbs used")
            if glb:
                ob.asset = glb
                # (2026-12-15) A LEMON IS NOT THE SIZE OF A BUCKET: every pickup was scaled to 0.55 m across. A model
                # that came with its true size is placed near it: never under 0.24 m (it still has to be found in
                # grass) and never over 1.0 m
                try:
                    _ms = library._measured().get(sing) or library._measured().get(library.canonical(sing))
                    if _ms:
                        ob.size_m = round(min(1.0, max(0.24, max(_ms.get("w", 0), _ms.get("h", 0), _ms.get("d", 0)) * 1.15)), 2)
                except Exception:
                    pass
                # (2026-12-17) AN EGG IS NOT HALF A METRE: a model with no measured size was still 0.55 m across, so
                # eight eggs lay in a farmyard the size of footballs. A thing held in the fingers or the hand is
                # drawn a little over the smallest size that can still be found in grass.
                if ob.size_m is None:
                    _w = (sing or "").lower()
                    if _fre.search(r"\b(egg|acorn|nut|berry|berries|pearl|coin|ring|key|gem|jewel|diamond|ruby|emerald|"
                                 r"sapphire|seed|bean|marble|button|bead|pebble|cherry|grape|olive|feather)s?\b", _w):
                        ob.size_m = 0.24
                    elif _fre.search(r"\b(apple|orange|peach|plum|tomato|potato|shell|seashell|mushroom|carrot|bone|"
                                   r"candle|scroll|letter|envelope|cup|mug|flower|rose|tulip|daisy|cookie|muffin|"
                                   r"cupcake|donut|doughnut|fish|bell|battery|card)s?\b", _w):
                        ob.size_m = 0.32

        # RACE SANITY: a race needs rivals — and rivals are the PLAYER'S OWN
        # KIND, whatever that is (foxes race foxes, whales race whales). A
        # "race" verb in the prompt must never conjure phantom cars.
        from app.game_export.spec import EntitySpec
        for ob in spec.objectives:
            # the step names who you race (2026-10-07): "race 3 cars" against snails
            if ob.kind == "race" and guess_pattern(cast) != "vehicle" and (ob.label or "").lower() in ("cars", "car", "racers", "rivals", ""):
                ob.label = cast + ("" if cast.endswith("s") else "s")
            if ob.kind == "race" and not any(e.behavior == "vehicle" for e in spec.entities):
                okind = cast
                # ensure_playable = the RIGGED variant (legs actually move);
                # "{kind}_anim" was never a registry key, so rivals silently
                # got the static mesh (the gliding fox of 2026-07-07)
                oglb = ensure_playable(okind, verbose=False) or library.resolve(okind)
                rival_speed = (6.5 if guess_pattern(okind) == "vehicle"
                               else max(spec.player.walk_speed * 0.85, 2.5))
                if oglb:
                    spec.entities.append(EntitySpec(
                        name=okind, asset=oglb, behavior="vehicle",
                        count=min(ob.count, 8), speed=rival_speed,
                        height_m=library.default_height(okind)))

        # HUNT OVERRIDE (Phase 68): explicit hunt words in the PROMPT beat the
        # LLM's verb pick — "hunt 3 elk" once extracted as COLLECT 3 elk, so
        # the elk neither fled nor could be killed. Same words-beat-AI rule as
        # sky/weather. Converts the mis-verbed step, ensures fleeing prey, and
        # ARMS the hunter (claws for beasts, a ranged shot for people).
        import re as _re2
        # hunt(s|ed|ing) — "a wolf HUNTS 3 elk" must match, not just "hunt"
        # (2026-10-07) "a fox hunts for mice": hunting FOR something is a hunt too
        # (2026-12-14) "an eagle hunts three hares" hunted "3 threes": a count in words is a count
        _hw = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "a": 1, "an": 1}
        _hm = _re2.search(r"\bhunt(?:s|ed|ing)?\s+(?:down\s+|for\s+)?(\d+|two|three|four|five|six|seven|eight)?\s*(?:the\s+|some\s+)?"
                          r"(?:(?:wild|big|small|young|old|fat|swift|mountain|snow|white|red|grey|gray|brown|black)\s+)?([a-z]+)", req.prompt.lower())
        # (2026-12-30) "two polar bears hunt the explorer" gave the explorer three explorers to hunt: the hero is the prey
        if _hm and _hm.group(2) not in ("for", "down", "a", "an", "food", "treasure", "clues", "answers", "him", "her", "them", "you", "it") \
                and _hm.group(2).rstrip("s") not in (spec.player.name or "").lower().split() \
                and _hm.group(2).rstrip("s") not in ("player", "hero"):
            from app.game_export.spec import ObjectiveSpec
            prey_raw = prey = _hm.group(2)
            prey = {"mice": "mouse", "geese": "goose", "deer": "deer", "sheep": "sheep", "fish": "fish"}.get(prey, prey)
            prey = (prey[:-3] + "f") if prey.endswith("ves") else                    (prey[:-3] + "y") if prey.endswith("ies") else                    (prey[:-1] if prey.endswith("s") and not prey.endswith("ss") else prey)
            n_prey = (int(_hm.group(1)) if (_hm.group(1) or "").isdigit() else _hw.get(_hm.group(1) or "", 3))
            converted = False
            for ob in spec.objectives:
                if ob.kind == "hunt":
                    converted = True
                    break
                if ob.kind in ("collect", "defeat") and (prey in ob.label.lower() or prey_raw in ob.label.lower()):
                    ob.kind = "hunt"
                    ob.count = min(ob.count, 8)
                    converted = True
                    job.setdefault("notes", []).append(
                        f"'{prey}' is HUNTED, not collected. Your words beat the AI's pick")
                    break
            if not converted:
                spec.objectives.insert(0, ObjectiveSpec(
                    kind="hunt", label=prey, count=max(1, min(n_prey, 8))))
            # prey must exist and FLEE (drop any duplicate wander/collect cast)
            spec.entities = [e for e in spec.entities
                             if not (e.name.lower() == prey and e.behavior in ("wander", "follow"))]
            if not any(e.behavior == "flee" for e in spec.entities):
                pglb = (ensure_playable(prey, verbose=False) or library.resolve(prey))
                if pglb:
                    spec.entities.append(EntitySpec(
                        name=prey, asset=pglb, behavior="flee",
                        count=max(n_prey, 2), speed=2.4,
                        height_m=library.default_height(prey), hp=2))
            # a hunter without a weapon is a spectator
            if spec.player.attack == "none":
                spec.player.attack = ("ranged" if guess_pattern(cast) == "biped"
                                      else "melee")
                job.setdefault("notes", []).append(
                    f"hunter armed: {spec.player.attack} "
                    f"({'rifle shot - F to shoot' if spec.player.attack == 'ranged' else 'claws/bite - F to attack'})")

        # CAPTURE OVERRIDE (Phase 72): same words-beat-AI rule as hunt — the
        # player said capture/hold/control zones, so a capture step LEADS the
        # quest whatever ladder the LLM invented.
        _cm = _re2.search(r"\b(?:capture|hold|control|claim)\s+(?:the\s+)?(\d+)?\s*"
                          r"(?:zones?|points?|areas?|territor(?:y|ies)|flags?|hills?)",
                          req.prompt.lower())
        if _cm and not any(ob.kind == "capture" for ob in spec.objectives):
            from app.game_export.spec import ObjectiveSpec
            _nz = int(_cm.group(1) or 3)
            spec.objectives.insert(0, ObjectiveSpec(
                kind="capture", label="zones", count=max(1, min(_nz, 5))))
            job.setdefault("notes", []).append(
                "capture-the-zone mode added. Your words beat the AI's pick")

        # BATTLE ROYALE SANITY (Phase 61): an 'eliminate' step is last-one-
        # standing — the rivals are HOSTILE copies of the player's own kind
        # (foxes fight foxes) unless the prompt already cast hostiles. The
        # runtime adds the shrinking storm zone.
        for ob in spec.objectives:
            if ob.kind == "eliminate" and not any(
                    e.behavior == "hostile" for e in spec.entities):
                okind = ob.label.strip().lower() if ob.label else cast
                rglb = (ensure_playable(okind, verbose=False)
                        or library.resolve(okind)
                        or ensure_playable(cast, verbose=False)
                        or library.resolve(cast))
                if rglb:
                    if not (library.resolve(okind)):
                        okind = cast
                    spec.entities.append(EntitySpec(
                        name=okind, asset=rglb, behavior="hostile",
                        count=min(max(ob.count, 2), 12),
                        speed=max(spec.player.walk_speed * 0.8, 2.2),
                        height_m=library.default_height(okind), hp=3))
                    ob.label = okind + "s" if not ob.label else ob.label

        # grass: off for cities and snow (quality-pack gate)
        from app.game_export.dressing import wants_grass
        spec.world.grass = wants_grass(spec.world.name, spec.world.weather)

        # MISSION SANITY: defeat steps need hostiles that actually resolved.
        # Clamp counts to what exists; drop unwinnable steps with a note.
        total_hostiles = sum(e.count for e in spec.entities if e.behavior == "hostile")
        # (robbers who run are caught, not fought: a defeat step counts the
        # people who flee too, as a hunt counts its prey)
        total_quarry = total_hostiles + sum(e.count for e in spec.entities if e.behavior == "flee")
        sane = []
        for ob in spec.objectives:
            if ob.kind in ("defeat", "eliminate"):
                _have = total_quarry if ob.kind == "defeat" else total_hostiles
                if _have <= 0:
                    job.setdefault("notes", []).append(
                        f"'defeat {ob.label}' dropped: no enemies could be cast")
                    continue
                ob.count = min(ob.count, _have)
            if ob.kind == "hunt":
                total_prey = sum(e.count for e in spec.entities if e.behavior == "flee")
                # (2026-12-15) "a submarine hunts three enemy submarines": what is hunted shoots back, so it
                # was cast hostile and there is no prey; the hunt is a fight, and sinking them wins it
                if total_prey <= 0 and total_hostiles > 0:
                    ob.kind = "defeat"
                    ob.count = min(max(1, ob.count or total_hostiles), total_hostiles)
                    _hn = next((e.name for e in spec.entities if e.behavior == "hostile"), None) or ob.label
                    ob.label = _hn if _hn.endswith("s") else _hn + "s"
                    job.setdefault("notes", []).append(f"the hunted fight back: the hunt is won by defeating the {ob.label}")
                    sane.append(ob)
                    continue
                if total_prey <= 0:
                    job.setdefault("notes", []).append(
                        f"'hunt {ob.label}' dropped: no prey could be cast")
                    continue
                ob.count = min(ob.count, total_prey)
            if ob.kind in ("survive", "defend") and total_hostiles <= 0:
                job.setdefault("notes", []).append(
                    f"'survive {ob.label}' dropped: waves need at least one hostile")
                continue
            sane.append(ob)
        spec.objectives = sane
        # A DEADLINE THE SENTENCE SETS IS KEPT (2026-12-10): "a deep sea diver ... recovers the captain's
        # chest before the air runs out" was planned as "survive air", which was dropped for want of an
        # enemy, and the dive had all the time in the world. What a sentence says must be done before
        # (the air runs out, closing time, midnight, the tide, the bell) is a clock on the screen, sized to
        # the work, and running out of it loses the game
        try:
            import re as _dre
            _dp = (req.prompt or "").lower()
            _dm = (_dre.search(r"\bbefore (?:the |his |her |their |your )?(air|oxygen|breath|tank|fuel|battery|batteries|torch|lantern|candle|light|time|tide|storm|dawn|sunrise|sunset|dusk|nightfall|dark|midnight|noon|closing time|the bell|bell|clock|alarm|guards?|train|ferry|bus|flood|lava|ice|snow|rain)"
                               r"(?:\s+(?:runs? out|runs? dry|is gone|dies|goes out|burns? out|comes? in|rises?|hits?|arrives?|breaks?|falls?|tolls?|rings?|strikes?(?: \w+)?|leaves?|departs?|returns?|melts?|sets?|closes?|wake\w*))?\b", _dp)
                   or _dre.search(r"\bbefore (closing|last orders|curfew|the deadline|the timer|time runs out|it is too late|it's too late)\b", _dp))
            if (_dm and getattr(spec, "genre", "") != "factory"
                    and not any("timer:" in a for ev in spec.events for a in ev.then)
                    and not any(o.kind in ("survive", "defend", "race") for o in spec.objectives)):
                from app.game_export.spec import EventSpec as _DEV
                _what = _dm.group(1)
                _lab = {"air": "Air", "oxygen": "Air", "breath": "Air", "tank": "Air", "fuel": "Fuel", "battery": "Battery", "batteries": "Battery",
                        "torch": "Torch", "lantern": "Lantern oil", "candle": "Candle", "light": "Light", "tide": "The tide", "storm": "The storm",
                        "dawn": "Dawn", "sunrise": "Sunrise", "sunset": "Sunset", "dusk": "Dusk", "nightfall": "Nightfall", "dark": "Dark",
                        "midnight": "Midnight", "noon": "Noon", "closing time": "Closing time", "closing": "Closing time", "last orders": "Last orders",
                        "the bell": "The bell", "bell": "The bell", "clock": "The clock", "alarm": "The alarm", "train": "The train", "ferry": "The ferry",
                        "bus": "The bus", "flood": "The flood", "lava": "The lava", "curfew": "Curfew"}.get(_what, "Time left")
                _work = sum(max(1, min(int(o.count or 1), 12)) for o in spec.objectives if o.kind not in ("reach",)) + sum(1 for o in spec.objectives if o.kind == "reach")
                _secs = int(max(120, min(480, 75 + 38 * _work)))
                spec.events = [ev for ev in spec.events if not _dre.search(r"dwindl|running out|runs? out|hurry", " ".join(ev.then).lower())]
                spec.events.insert(0, _DEV(when="time>1", then=[f"timer:{_secs}:{_lab}:lose"]))
                job.setdefault("notes", []).append(f"deadline: '{_dm.group(0)}' is a clock on the screen ({_lab}, {_secs} s); running out loses")
        except Exception as _dle:
            job.setdefault("notes", []).append(f"deadline rule skipped: {_dle}")
        # MORE THAN ONE IS PLURAL (2026-10-11): "Defeat 3 opponent", "Put down 3
        # opponent": a counted label reads in the plural, last word only
        _INVAR = {"fish", "sheep", "deer", "moose", "bison", "salmon", "trout", "aircraft", "people", "children",
                  "police", "staff", "crew", "cattle", "swine", "species", "series", "elk", "squid", "shrimp", "cod",
                  # mass nouns: "gather 5 evidences" (2026-10-13)
                  "evidence", "information", "equipment", "luggage", "gear", "ammo", "ammunition", "furniture", "data", "proof", "advice", "research", "mail", "gold", "treasure"}
        _IRREG = {"man": "men", "woman": "women", "child": "children", "person": "people", "mouse": "mice",
                  "goose": "geese", "tooth": "teeth", "foot": "feet", "wolf": "wolves", "thief": "thieves",
                  "knife": "knives", "leaf": "leaves", "elf": "elves", "dwarf": "dwarves", "loaf": "loaves", "shelf": "shelves"}
        for ob in spec.objectives:
            # (2026-10-26) a dig is one find under several mounds: "the buried statue" stays one statue
            if ob.kind in ("defeat", "hunt", "capture", "collect", "eliminate", "repair", "escort") and (ob.count or 0) > 1 and (ob.label or "").strip() \
                    and not (ob.kind == "repair" and ((ob.label or "").startswith("buried ") or (ob.label or "").endswith(" on the wheel") or (ob.label or "").endswith(" at the anvil"))):
                _ws = ob.label.strip().split(" ")
                _w = _ws[-1]; _lw = _w.lower()
                if _lw.isalpha() and not _lw.endswith("s") and _lw not in _INVAR:
                    if _lw in _IRREG:
                        _p = _IRREG[_lw]
                    elif _lw.endswith("y") and len(_lw) > 1 and _lw[-2] not in "aeiou":
                        _p = _w[:-1] + "ies"
                    elif _lw.endswith(("ch", "sh", "x", "z")):
                        _p = _w + "es"
                    else:
                        _p = _w + "s"
                    _ws[-1] = _p if not _w[:1].isupper() else _p[:1].upper() + _p[1:]
                    ob.label = " ".join(_ws)
                # the model writes "evidences" too: a mass noun keeps no s
                elif _lw.endswith("s") and _lw[:-1] in _INVAR:
                    _ws[-1] = _w[:-1]; ob.label = " ".join(_ws)

        stage("designing level")
        from app.game_export.level import build_level, build_osm_city, detect_place
        # (2026-10-25) a train beside a walker is the runtime's own (RAIL, standing): the planner's generated
        # "carriage" came out as an overturned van in the snow
        if (spec.player.mode != "drive" and _fre.search(r"\b(trains?|locomotives?|railways?|railroads?|steam engines?)\b", (req.prompt or "").lower())):
            _tr = [e for e in spec.entities if _fre.search(r"\b(carriages?|coach(?:es)?|wagons?|trains?|locomotives?|railcars?|engines?|cars?)\b", (e.name or "").lower())]
            if _tr:
                spec.entities = [e for e in spec.entities if e not in _tr]
                job.setdefault("notes", []).append("the train is built on its line: " + ", ".join(e.name for e in _tr) + " left out as props")
        # (2026-12-12) A ROBBERY ON THE ROOFS HAS ITS LOOT AND ITS END: the same sentence came back with
        # "reach the safe carriage", "collect 3 satchels", "collect the strongbox" or nothing to take at all,
        # and loot the library lacked was made on the spot. Whoever robs a train along its roofs takes
        # three chests from the roofs and ends the run on the tender, behind the engine
        try:
            _rp = (req.prompt or "").lower()
            if (spec.player.mode != "drive" and "objectives" not in (spec.locked or [])
                    and _fre.search(r"\b(trains?|locomotives?|railways?|railroads?|steam engines?)\b", _rp)
                    and _fre.search(r"\b(robb\w*|heists?|hold-?ups?|bandits?|outlaws?)\b", _rp)
                    and _fre.search(r"\b(leap\w*|jump\w*|roofs?|rooftops?|robb\w*|heists?|hold-?ups?)\b", _rp)):
                from app.game_export.spec import ObjectiveSpec as _TRO
                _loot = next((o for o in spec.objectives if o.kind == "collect"), None)
                if _loot is None or not library.resolve((_loot.label or "").rstrip("s")):
                    _loot = _TRO(kind="collect", label="gold chests", count=3)
                _loot.count = max(2, min(_loot.count or 3, 4))
                spec.objectives = [_loot, _TRO(kind="reach", label="the engine", count=1)]
                spec.entities = [e for e in spec.entities if e.behavior not in ("guard",) and not _fre.search(r"\b(satchels?|strongbox\w*|safes?|loot|chests?)\b", (e.name or "").lower())]
                job.setdefault("notes", []).append(f"a robbery along the roofs: take {_loot.count} {_loot.label} from the roofs, then reach the engine")
        except Exception as _tre2:
            job.setdefault("notes", []).append(f"roof robbery rule skipped: {_tre2}")
        # (2026-10-25) a game is never left with nothing to do: rules after the planner can drop every
        # step it wrote (a fox at a henhouse lost its eggs and played as an empty garden)
        if not spec.objectives and getattr(spec, "genre", "") not in ("factory", "racing", "sports", "towerdefense", "citybuilder"):
            try:
                from app.game_export.spec import ObjectiveSpec as _OBF
                for _k, _l, _c in _sentence_goals(req.prompt or ""):
                    spec.objectives.append(_OBF(kind=_k, label=_l, count=_c))
                if spec.objectives:
                    job.setdefault("notes", []).append("the sentence's own goals, read from its verbs: " + ", ".join(f"{o.kind} {o.count} {o.label}" if o.kind == "collect" else f"{o.kind} {o.label}" for o in spec.objectives))
            except Exception as _sge:
                job.setdefault("notes", []).append(f"sentence goals skipped: {_sge}")
        n_obj = sum(o.count for o in spec.objectives if o.kind == "collect")
        is_city = any(k in (spec.world.name or "").lower() for k in ("city", "street", "town")) or bool(
            _fre.search(r"\b(city|cities|streets?|town|downtown|urban|metropolis|neon|boulevard|avenue|suburbs?|suburban|cul-de-sac|"
                        r"skyline|cyberpunk|skyscrapers?|blocks?(?! of (?:ice|stone|wood|snow|salt|marble|granite))|alleys?|highway)\b", (req.prompt or "").lower()))
        # A SUNKEN CITY IS A DROWNED RUIN (2026-10-22). "a young witch repairs three broken bridges
        # in a sunken city" built glass towers and taxis: "city" laid a modern street grid. A sunken,
        # drowned, flooded or submerged city (or Atlantis) is an old city standing in the water: the
        # ground near-level and ankle-deep under it, the runtime's SUNKEN builder raising the ruins
        _sunken = bool(_fre.search(r"\b(sunken|drowned|flooded|submerged|sunk|half-sunk) (?:city|town|ruins?|kingdom|empire|capital)\b|\batlant(?:is|ean)\b",
                                   (req.prompt or "").lower()))
        # A WATER TOWN IS ITS CANAL (2026-10-24). "a paper lantern festival on a river in an
        # old chinese town at night" laid a procedural English town of red brick round a
        # flooded street. A Chinese town on a river or canal is the runtime's water town (the
        # CANALS plan dressed the Jiangnan way): lagoon water, no street grid
        _watertown = bool(_fre.search(r"\b(chinese|china|jiangnan|suzhou|wuzhen|zhouzhuang|tongli|xitang|hangzhou|lijiang|zhujiajiao|water ?town)\b", (req.prompt or "").lower())
                          and _fre.search(r"\b(rivers?|canals?|waterways?|water ?town|lantern festival|boats?)\b", (req.prompt or "").lower())
                          and not detect_place(req.prompt))
        # A HILL ABOVE A TOWN (2026-10-25). "a child flying a kite on a windy hill above a seaside town"
        # was dropped into a street grid of brick houses with grass through the roads. The hero is on the
        # hill and the town lies at its foot: a village of cottages on the low ground, the hill rising to
        # the goal (build_level headland=True), the sea beyond when the town is by it
        _hilltown = bool(_fre.search(r"\b(?:hills?|hillsides?|hilltops?|clifftops?|cliff ?tops?|headlands?|bluffs?|ridges?|slopes?|downs|meadows?)\b[^.]{0,30}?\b(?:above|over|overlooking|looking down on)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}(?:towns?|villages?|harbou?rs?|ports?)\b",
                                     (req.prompt or "").lower())
                         and not _fre.search(r"\b(city|downtown|skyscrapers?|neon|cyberpunk|metropolis)\b", (req.prompt or "").lower())
                         and not detect_place(req.prompt) and base_spec is None)
        if _hilltown:
            is_city = False
            spec.world.scatter = [sc for sc in spec.world.scatter if "building" not in Path(sc.asset).name]
            _seaT = _fre.search(r"\b(seaside|coastal|fishing|harbou?r|port|sea|ocean|bay|beach)\b", (req.prompt or "").lower())
            spec.world.name = "hill above a seaside village" if _seaT else "hill above a village"
            job.setdefault("notes", []).append("a hill above the town: the town is a village of cottages at its foot, the hill rises to the goal" + (", the sea beyond" if _seaT else ""))
        if _watertown:
            is_city = False
            spec.world.scatter = [sc for sc in spec.world.scatter if "building" not in Path(sc.asset).name]
        if _sunken:
            is_city = False
            spec.world.name = "sunken city"
            spec.world.archetype = "plain"
            spec.world.water_level = 0.28
            spec.world.grass = False
            spec.world.scatter = []
            spec.world.ground_color = [0.36, 0.38, 0.33]
            job.setdefault("notes", []).append("a sunken city: an old city standing in the floodwater, not a street grid")
            # nothing that needs deep water to swim in
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(fish\w*|sharks?|dolphins?|whales?|eels?|jellyfish|octop\w*|squids?|turtles?|corals?|seaweed|kelp|anemones?)\b", (e.name or "").lower())]
        # CORAL GROWS, IT IS NOT CAST (2026-12-31). "a diver collects pearls on a coral reef" stood fifty copies of the
        # library's coral on the seabed, and that model is a picture on a thin slab: fifty red cards lying in the sand.
        # Coral named as scenery is the reef's own, grown in code by the runtime; it is never one of the cast
        try:
            import re as _cre
            _n0 = len(spec.entities)
            spec.entities = [e for e in spec.entities if not ((e.behavior or 'static') == 'static'
                             and _cre.fullmatch(r'(?:\w+ )?corals?(?: reefs?)?', (e.name or '').lower().strip()))]
            if len(spec.entities) != _n0:
                job.setdefault('notes', []).append('coral is grown by the reef itself, not placed as a model')
        except Exception:  # noqa: BLE001
            pass
        # A TINY HERO IN A GIANT ROOM (2026-10-22). "a tiny ant explores a giant kitchen
        # to carry a sugar cube home" was a dirt yard with a cottage on it: nothing
        # could build a room seen from the floor. A sentence that makes its hero small
        # (an insect, a mouse, a toy, or simply "tiny") inside a room of a house is
        # that room, built by the runtime (GIANTROOM) at the hero's scale: the floor
        # is the world, the furniture its cliffs and towers, a crumb a boulder.
        _gr_room = _fre.search(r"\b(kitchen|bedroom|living ?room|lounge|bathroom|pantry|play ?room|toy ?room|nursery|kid'?s room|dining room|study|garage|attic|library|office|classroom|cellar|basement)\b", _ptl)
        _gr_small = _fre.search(r"\b(tiny|miniature|minuscule|shrunk(?:en)?|shrinks?|ant|ants|beetles?|ladybugs?|ladybirds?|mouse|mice|hamsters?|cockroach\w*|spiders?|bugs?|insects?|toy (?:soldiers?|cars?|robots?|knights?|figures?)|action figures?|tin soldiers?|borrowers?|thumb-sized|pocket-sized)\b", _ptl)
        _giantroom = bool(_gr_room and (_gr_small or _fre.search(r"\b(giant|huge|enormous|massive|towering) (?:kitchen|bedroom|living ?room|bathroom|house|room)\b", _ptl))
                          and not is_city and spec.player.mode not in ("drive",) and base_spec is None)
        if _giantroom:
            _grk = _gr_room.group(1).replace(" ", "")
            _grk = {"lounge": "livingroom", "playroom": "bedroom", "toyroom": "bedroom", "nursery": "bedroom", "kidsroom": "bedroom",
                    "kid'sroom": "bedroom", "study": "livingroom", "pantry": "kitchen", "diningroom": "kitchen",
                    "garage": "livingroom", "attic": "bedroom", "library": "livingroom", "office": "livingroom", "classroom": "livingroom", "cellar": "kitchen", "basement": "livingroom"}.get(_grk, _grk)
            spec.world.name = f"giant {_grk}"
            spec.world.archetype = "plain"
            spec.world.water_level = None
            spec.world.grass = False
            spec.world.scatter = []
            spec.world.flora = None
            spec.world.weather = "none"
            spec.world.fog_density = 0.12
            spec.world.size_m = 160.0
            if spec.world.sky not in ("night", "dusk", "sunset"):
                spec.world.sky = "day"
            spec.world.ground_color = {"kitchen": [0.72, 0.68, 0.6], "bathroom": [0.8, 0.82, 0.82]}.get(_grk, [0.52, 0.36, 0.22])
            spec.world.level = dict(spec.world.level or {}, giantroom=_grk)
            if spec.player.mode in ("fly", "swim"):
                spec.player.mode = "walk" if not _fre.search(r"\b(fl(?:y|ies|ying)|bee|wasp|moth|butterfl\w*|drone)\b", _ptl) else "fly"
            # nothing that belongs outdoors
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(trees?|bush\w*|rocks?|boulders?|deer|wolf|wolves|bears?|birds?|clouds?|grass)\b", (e.name or "").lower())]
            job.setdefault("notes", []).append(f"a giant {_grk.replace('livingroom', 'living room')} seen from the floor: the hero is small, the furniture towers")
        # A BACKYARD (2026-10-22): the runtime builds the back of a house and the fenced yard
        # behind it (YARD); the world round it is big enough to hold it, the ground gentle,
        # and the planner's town kit (carts, fountains, banners) is not a family's garden
        _backyard = bool(_fre.search(r"\b(back ?yards?|back gardens?|front yards?|front gardens?|suburban (?:yard|garden|house|home))\b", _ptl)
                         and not _giantroom and base_spec is None)
        if _backyard:
            is_city = False
            spec.world.archetype = "plain"
            spec.world.size_m = max(float(spec.world.size_m or 0), 140.0)
            spec.world.scatter = [s for s in (spec.world.scatter or [])
                                  if not _fre.search(r"(cart|fountain|banner|stall|tent|well|barrel|crate|wagon|statue)", str(getattr(s, "asset", "") or "").lower())]
            job.setdefault("notes", []).append("a backyard: the back of the house, a deck, a fenced lawn with a shed, a swing set and a tree")
        # ISLANDS IN THE SKY (2026-10-22): the runtime hangs them over a sea of cloud
        # (SKYISLES); the ground under it lies flat and bare, nothing grows on it
        _skyisles = bool(_fre.search(r"\b(floating (?:islands?|isles?|rocks?|mountains?|lands?)|sky ?islands?|islands? (?:in|of) the (?:sky|clouds)|above the clouds|cloud (?:kingdom|islands?|sea|city)|sea of clouds|sky kingdom|sky realm)\b", _ptl)
                         and not getattr(spec.world, "platforms", False) and (spec.view or "3d") == "3d" and not _giantroom and base_spec is None)
        if _skyisles:
            is_city = False
            spec.world.archetype = "plain"
            spec.world.water_level = None
            spec.world.grass = False
            spec.world.scatter = []
            spec.world.size_m = max(float(spec.world.size_m or 0), 420.0)
            if spec.world.sky in ("space", "mars"):
                spec.world.sky = "day"
            spec.world.fog_density = min(spec.world.fog_density if spec.world.fog_density is not None else 0.3, 0.3)
            job.setdefault("notes", []).append("islands in the sky: rock and turf hanging over a sea of cloud, a chain of them leading on")
        # ON A ROOFTOP (2026-12-19): "a comic book superhero stops three robbers on a city rooftop at night" was a
        # street at the foot of the towers in daylight. What happens on a rooftop happens on one roof: a flat
        # roof with its parapet, stair head, water tank and vents, the street far below and the city's lit
        # towers standing round it (the runtime's ROOFTOP)
        _rooftop = bool(_fre.search(r"\b(?:on|upon|atop|across|over|from)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,3}(?:roof ?top|roof)\b"
                                    r"|\b(?:roof ?top|roof) of (?:a|an|the)\s+(?:[a-z-]+\s+){0,2}(?:skyscrapers?|towers?|buildings?|high-?rises?|blocks?|banks?|hotels?|offices?)\b", _ptl)
                        and not _fre.search(r"\b(trains?|carriages?|paris|leap\w*|parkour|free ?run\w*|drones?|deliver\w*|chimney\w*|santa|sleighs?|helicopters?|tightropes?|high ?wires?|cars?|vans?|bus(?:es)?|barns?|cottages?|huts?|sheds?|church\w*|temples?|castles?)\b", _ptl)
                        and not _giantroom and not _skyisles and base_spec is None and spec.player.mode not in ("drive", "swim")
                        and getattr(spec, "genre", "") not in ("factory", "towerdefense"))
        if _rooftop:
            is_city = False
            spec.world.archetype = "plain"
            spec.world.water_level = None
            spec.world.grass = False
            spec.world.scatter = []
            spec.world.flora = None
            spec.world.size_m = 200.0
            spec.world.ground_color = [0.1, 0.1, 0.11]
            if spec.world.sky in ("space", "mars"):
                spec.world.sky = "night"
            spec.entities = [e for e in spec.entities if not _fre.search(r"\b(trees?|bush\w*|rocks?|boulders?|deer|wolf|wolves|bears?|cars?|taxis?|bus(?:es)?|trucks?|grass)\b", (e.name or "").lower())]
            job["_rooftop"] = True
            job.setdefault("notes", []).append("on a rooftop: one flat roof with its parapet, stair head, tank and vents, the street far below and lit towers round it")
        # A CITY WITH NO MAP (2026-09-11): a city prompt without a known place, or
        # one whose map fetch fails, still gets streets and blocks: the procedural
        # district below, in the same shape the real map arrives in.
        # REAL CITIES (shared with video's OSM system): a named place in the
        # prompt swaps procedural building scatter for actual OSM footprints.
        # Real blocks are ~100-250m — the world grows to hold a real district.
        _frontier = bool(_fre.search(WEST_RE, (req.prompt or "").lower()))
        if _frontier:
            is_city = False          # the runtime builds the frontier street itself, no asphalt grid
            spec.world.archetype = "mesa"
            spec.world.ground_color = [0.62, 0.47, 0.32]
            if not spec.world.flora:
                spec.world.flora = "cactus"          # desert round the town, not a green wood
            if spec.world.weather == "rain":
                spec.world.weather = "none"
        # A SKATEPARK IS A PARK (2026-10-11): "a skateboarder lands five tricks in
        # a city skatepark" rode an avenue between glass towers; the runtime
        # builds the park (SKATE), with the city as its skyline
        if _fre.search(r"\b(skate ?parks?|skate ?plaza|half ?pipe|halfpipe|skate bowl)\b", (req.prompt or "").lower()) and not detect_place(req.prompt):
            is_city = False
            spec.world.archetype = "plain"
        # A CITY PARK IS A PARK (2026-12-19): "a zookeeper finds an escaped
        # penguin, a monkey and a tiger in a snowy city park" stood on an
        # avenue between glass towers, no tree or lawn in sight. A park named
        # as the city's is the runtime's park (PARK: walks, a fountain, benches,
        # a pond, a playground), with the city standing round it as a skyline.
        if (_fre.search(r"\b(?:city|central|town|public|urban|local|municipal|neighbou?rhood|downtown|dog)\s+parks?\b|"
                        r"\bparks? in (?:the|a) (?:[a-z]+ )?(?:city|town)\b", (req.prompt or "").lower())
                and not _fre.search(r"\b(skate ?park|car ?park|parking|theme park|amusement park|water ?park|trailer park)\b", (req.prompt or "").lower())
                and not detect_place(req.prompt)):
            is_city = False
            spec.world.archetype = "plain"
            spec.world.grass = True
            job["_city_park"] = True
            if any(k in (spec.world.name or "").lower() for k in ("city", "street", "town", "downtown", "urban")):
                spec.world.name = "park"          # the scatter reads the name: no apartment blocks on the lawn
                try:
                    spec.world.scatter = [ScatterSpec(**s) for s in game_scatter(
                        "park", "plain", int(spec.seed or 0), spec.style, prompt=req.prompt)]
                except Exception as _cpe:
                    job.setdefault("notes", []).append(f"park scatter skipped: {_cpe}")
            job.setdefault("notes", []).append("a city park: lawn, trees, paths, benches and a pond, the city round it as a skyline")
        # A MEDIEVAL MARKET IS NOT A DOWNTOWN (2026-10-14): "a baker delivering
        # bread through a bustling medieval village market" was named "city" by
        # the planner and built an asphalt grid with taxis and shirtless street
        # toughs. A village, hamlet or market of another age, with nothing
        # modern in the sentence, is the runtime's village: cottages round a
        # green, and stalls on it when the sentence holds a market.
        _pt0 = (req.prompt or "").lower()
        if (_fre.search(r"\b(medieval|middle ages|feudal|tudor|elizabethan|renaissance|vikings?|norse|saxon|celtic|"
                        r"fairy ?tale|storybook|olden|peasants?|knights?|castles?|kingdom)\b", _pt0)
                and _fre.search(r"\b(villages?|hamlets?|markets?|market ?places?|fairs?|bazaars?|cottages?)\b", _pt0)
                and not _fre.search(r"\b(cars?|taxis?|neon|modern|cyberpunk|downtown|skyscrapers?|police|subway|highway|"
                                    r"apartments?|traffic)\b", _pt0)
                and not detect_place(req.prompt)):
            is_city = False
            if any(k in (spec.world.name or "").lower() for k in ("city", "street", "town")):
                spec.world.name = "medieval village"
            job.setdefault("notes", []).append("a village of its own age: cottages round a green, no asphalt grid")
        place = detect_place(req.prompt) if is_city else None
        # FLORA OBEYS THE PROMPT (2026-08-25): the silhouette pack rolls a
        # tree archetype from the seed, and its first field test planted dead
        # snags in a prompt that said "a pine forest". An explicit tree word
        # outranks the dice; the seed only decides when the user didn't.
        import re as _flre
        _flm = _flre.search(
            r"\b(pine|fir|spruce|conifer|birch|oak|willow|maple|palm|cypress|"
            r"dead tree|cactus|jungle)\b", req.prompt.lower())
        if _flm:
            spec.world.flora = _flm.group(1)
        # (2026-12-19) a tropical island grows palms: "a pirate digs up three treasure chests on a tropical island" stood under oaks
        elif not spec.world.flora and _flre.search(r"\b(tropical|tropics|caribbean|hawaii\w*|polynesia\w*|desert island|treasure island|coconuts?|lagoon|atoll)\b", req.prompt.lower()):
            spec.world.flora = "palm"
        # EDITS MUST NOT BULLDOZE THE CITY (2026-08-06). Place detection reads
        # the PROMPT, and an edit's prompt is "add a storefront here" — there is
        # no city name in it, because the setting was decided two builds ago. So
        # a real-map game quietly rebuilt itself as procedural scatter and 46
        # OSM footprints became 0: the user added one shop and lost Manhattan.
        # A scan the base already paid for IS the world; carry it rather than
        # re-derive it from a sentence that was never about the setting.
        _base_level = ((base_spec or {}).get("world") or {}).get("level") or {}
        _keep_city = (not place) and bool(_base_level.get("osm"))
        if place or _keep_city or is_city:
            spec.world.size_m = max(spec.world.size_m, 360.0)
        if _frontier:
            spec.world.size_m = max(spec.world.size_m, 150.0)   # an 88 m main street and the desert round it
        # SETTING-DRIVEN TERRAIN (2026-07-05): "mountains" means PEAKS, not a
        # flat plane — amplitude scales with the world class, scalably.
        _TERRAIN_AMP = {"mountain": 16.0, "alpine": 16.0, "volcano": 14.0,
                        "canyon": 11.0, "cliff": 11.0, "hill": 6.5,
                        "desert": 3.4, "dune": 3.4, "arctic": 4.5,
                        "swamp": 0.9, "beach": 1.4, "plain": 1.5,
                        "mars": 8.0, "moon": 5.0, "cave": 7.0,
                        "castle": 1.2, "ruins": 2.6, "jungle": 3.5}
        _wname = (spec.world.name or "").lower()
        amp = next((v for k, v in _TERRAIN_AMP.items() if k in _wname), 2.4)
        if is_city:
            amp = 0.35                              # cities are near-flat
        if _sunken:
            amp = 0.25                              # the flood lies level over the old streets
        if job.get("_rooftop"):
            amp = 0.0                               # a roof is level
        if _giantroom:
            amp = 0.0                               # a floor is level
            # (2026-12-19) A ROOM HAS NO MIST: "a pixel art mouse steals cheese from a giant kitchen" was planned
            # at night in fog, and the mouse was lost in a grey haze a metre from the camera. A room's air is
            # clear, and it is night in it only when the sentence says so
            spec.world.fog = False
            spec.world.fog_density = None
            if spec.world.sky in ("night", "dusk") and not _fre.search(r"\b(night|midnight|dark|dusk|evening|moonlit|after dark|bedtime|asleep|sleeping)\b", _ptl):
                spec.world.sky = "day"
        if _skyisles:
            amp = 0.0                               # the ground lies flat under the cloud
        if _backyard:
            amp = min(amp, 0.6)                     # a suburb is built on gentle ground
        if _frontier:
            amp = 0.9                               # a town is built where the ground is level
        if spec.player.mode == "fly":
            amp = max(amp, 8.0)                     # flyers deserve relief to soar over
        if (spec.player.ride or "") == "plane":
            # a plane crosses 200 m in eight seconds: it needs country, and hills worth clearing
            spec.world.size_m = max(float(spec.world.size_m or 0), 900.0)
            amp = max(amp, 18.0)
        # WATER WORLDS: rolling seabed + a water plane the runtime renders;
        # swimmers stay beneath it, everything gets underwater fog below it
        # ── SEMANTIC LAYOUT (2026-08-25, phase 2): spatial language becomes
        # regions. Parsed from the prompt; an EDIT with no spatial language
        # inherits the base game's layout — same contract as the city carry:
        # an edit must never re-derive the world.
        from app.game_export.level import parse_regions
        _regions = parse_regions(req.prompt)
        if not _regions and base_spec is not None:
            _regions = ((((base_spec.get("world") or {}).get("level") or {})
                         .get("regions_src")) or [])
        _regional_water = any(r.get("kind") == "water" for r in _regions)
        _water = any(k in _wname for k in ("ocean", "underwater", "lake", "river"))
        # a REGIONAL lake must not trigger the whole-world flood: "a lake in
        # the north" used to fill the entire map to +4m because the world got
        # named after its lake. Oceans stay global; lakes become terrain.
        if _regional_water and not any(k in _wname for k in ("ocean", "underwater")):
            _water = False
        # FROZEN water is ICE (2026-07-23: 'frozen lake' floated the polar
        # bear belly-up like a whale) — solid, walkable, snowy; no water
        # plane, no swim handling.
        if _water and any(k in req.prompt.lower() for k in ("frozen", "ice", "icy")):
            _water = False
        # AN ARCHIPELAGO'S SEA IS AT ZERO (2026-09-27). That landform puts most
        # of the map below zero on purpose; the default 8 m sea drowned every
        # island of "sail a pirate ship to the treasure island", and the ship
        # sailed over a pale cyan nothing looking down through the water.
        _arch_sea = getattr(spec.world, "archetype", "plain") == "archipelago"
        if _water:
            amp = max(amp, 3.0)                     # seabed dunes
            spec.world.water_level = 0.0 if _arch_sea else (8.0 if "lake" not in _wname else 4.0)
        elif spec.player.mode == "swim":
            # aquatic player in a non-water world: give them water anyway
            spec.world.water_level = 0.0 if _arch_sea else 8.0
            amp = max(amp, 3.0)
        # A SEA HAS AN EARTHLY SKY (2026-09-27). "An underwater game as a dolphin
        # on a coral reef" was given a space sky: stars and black above a
        # tropical sea. Water under a space or Mars sky needs the sentence to
        # have asked for another world; otherwise it is daylight.
        if (spec.world.water_level is not None and spec.world.sky in ("space", "mars")
                and not _fre.search(r"\b(space|planet|alien|mars|moon|galaxy|star|stars|cosmic|orbit|nebula)\b",
                                    (req.prompt or "").lower())):
            job.setdefault("notes", []).append(
                f"sky {spec.world.sky} -> day: a sea under it needs the sentence to name another world")
            spec.world.sky = "day"
        # NOT EVERY HIGH PLACE IS SPACE (2026-10-22): "a dragon rider flies between floating
        # islands above the clouds" was given a space sky, and the islands were a grey moon
        # under black and stars. A space sky needs space in the sentence, a Mars sky Mars;
        # anything else is an earthly sky at the hour it names
        if (spec.world.sky == "space" and base_spec is None
                and not _fre.search(r"\b(space|outer space|orbit\w*|asteroids?|planets?|moons?|lunar|galax\w*|stars?hip|spaceships?|astronauts?|cosmo\w*|nebula\w*|comets?|alien world|mars|martian|zero[- ]g)\b", (req.prompt or "").lower())):
            job.setdefault("notes", []).append("sky space -> day: the sentence names nowhere off the earth")
            spec.world.sky = "day"
        # (2026-11-04) an astronaut is who, not where: "a retired astronaut defends the station from goblins
        # in a storm" stood on a black airless plain, the storm dropped. Weather or a retired one means the earth
        _pl_sp = (req.prompt or "").lower()
        if (spec.world.sky == "space" and base_spec is None
                and _fre.search(r"\b(?:retired|former|old|elderly|ex-?)\s+(?:\w+\s+)?(?:astronauts?|cosmonauts?)\b|\b(?:rain\w*|storm\w*|snow\w*|fog\w*|mist\w*|thunder\w*|gales?|wind\w*)\b", _pl_sp)
                and not _fre.search(r"\b(outer space|space ?stations?|orbit\w*|asteroids?|planets?|moons?|lunar|galax\w*|stars?hip|spaceships?|comets?|alien world|mars|martian|zero[- ]g)\b", _pl_sp)):
            job.setdefault("notes", []).append("sky space -> overcast: weather and a retired astronaut are on the earth")
            spec.world.sky = "overcast" if _fre.search(r"\b(rain\w*|storm\w*|thunder\w*)\b", _pl_sp) else "day"
            if _fre.search(r"\b(rain\w*|storm\w*|thunder\w*|gales?)\b", _pl_sp):
                spec.world.weather = "rain"
                spec.world.wind = max(float(getattr(spec.world, "wind", 0.5) or 0.5), 0.95)
            elif _fre.search(r"\bsnow(?!board)\w*\b", _pl_sp):
                spec.world.weather = "snow"
            spec.world.ground_color = [0.3, 0.33, 0.2]
        if (spec.world.sky == "mars" and base_spec is None
                and not _fre.search(r"\b(mars|martian|red planet|olympus mons)\b", (req.prompt or "").lower())):
            spec.world.sky = "day"
        # ARCHETYPE (2026-08-30): the landform the prompt asked for. Applied
        # before regions and before the corridor, so it changes the SHAPE of
        # the world rather than its dressing — and the corridor still flattens
        # the mission path, so a canyon floor stays walkable.
        # SURFACE VESSELS FLOAT (2026-09-03). The model picks mode="swim"
        # for anything that belongs on water, which is right for a shark and
        # wrong for a boat — one swims through it, the other sits on top of
        # it. Decided here rather than asked of the LLM: the vocabulary for
        # "thing that floats" is small and closed, and a wrong guess puts the
        # player underwater with no way to tell why.
        if spec.player.mode == "swim":
            # (2026-10-25) the world's name and the title only speak for a hero with no name of its own:
            # "a deep sea diver ... past a sunken galleon" was titled "Sunken Galleon" and the diver
            # bobbed on the surface like a boat
            _pn = (spec.player.name or "").lower().strip()
            _hay = " ".join(str(x).lower() for x in (
                spec.player.asset, getattr(spec.player, "species", "") or "", _pn,
                *(() if _pn and _pn not in ("player", "hero", "you") else (spec.world.name or "", spec.title or ""))))
            if any(w in _hay for w in ("boat", "ship", "sail", "raft", "canoe",
                                       "kayak", "yacht", "ferry", "schooner",
                                       "galleon", "dinghy", "trawler", "cutter")):
                spec.player.buoyant = True
                job.setdefault("notes", []).append(
                    "surface vessel: rides the waterline (boats float, they "
                    "don't dive)")
            # (2026-10-25) an otter floating down a kelp forest swam the seabed: a creature that floats,
            # drifts or bobs on the water lies on its surface (otters, ducks, swans, seals at rest)
            elif _fre.search(r"\b(float\w*|drift\w*|bob\w*|lounging|lazing|resting on the (?:water|surface)|on (?:its|their) backs?)\b", (req.prompt or "").lower()) \
                    and _fre.search(r"\b(otters?|ducks?|ducklings?|swans?|geese|goose|seals?|beavers?|loons?|pelicans?|gulls?|flamingos?)\b", _pn + " " + (req.prompt or "").lower()):
                spec.player.buoyant = True
                job.setdefault("notes", []).append("a floater: lies on the water's surface, not down on the bed")
        _arch = getattr(spec.world, "archetype", "plain") or "plain"
        # A FJORD (2026-10-11): sea between sheer walls, built by build_level;
        # it is the sea landform's world, so the water plane exists
        _fjord = bool(_fre.search(r"\bfjords?\b", (req.prompt or "").lower())) and not getattr(spec.world, "platforms", False)
        if _fjord:
            _arch = "archipelago"
            spec.world.archetype = "archipelago"
        # CAPPADOCIA IS TUFF (2026-10-22): pale volcanic ground worn into valleys; the
        # runtime raises the fairy chimneys in them and fills the sky with balloons
        if _fre.search(r"\b(cappadocia\w*|kapadokya|g[oö]reme|fairy chimneys?)\b", (req.prompt or "").lower()):
            if _arch in ("plain", "mesa", "peaks", "dunes", "basin"):
                _arch = "canyon"
                spec.world.archetype = "canyon"
            spec.world.ground_color = [0.8, 0.7, 0.58]
            spec.world.size_m = max(spec.world.size_m, 360.0)
            spec.world.scatter = []                  # (the planner's desert boulders and cacti)
        # THE PYRAMIDS STAND IN SAND (2026-10-11): "the pyramids of giza at
        # sunrise" was planned as a mesa of brown soil under mountains. Egypt
        # and the Sahara are sand: low dunes, the ground the colour of it.
        _pw7 = (req.prompt or "").lower()
        if (_fre.search(r"\b(egypt\w*|giza|pharaohs?|sphinx|sahara|pyramids? of)\b", _pw7)
                and not _fre.search(r"\b(jungle|rainforest|maya\w*|aztec|inca|underwater|space)\b", _pw7)):
            if _arch in ("plain", "mesa", "canyon", "peaks", "basin"):
                _arch = "dunes"
                spec.world.archetype = "dunes"
            spec.world.ground_color = [0.78, 0.65, 0.46]
        # A TROPICAL ISLAND IS SAND (2026-10-13): "a pirate captain searches a
        # tropical island for buried treasure" stood on brown earth under
        # acacias; the island's ground is pale sand (its palms come from flora)
        if _fre.search(r"\b(tropical islands?|desert islands?|treasure islands?|pirate islands?|castaway|atoll|lagoon|palm beach)\b", _pw7) \
                and not _fre.search(r"\b(jungle|rainforest|volcan\w*|snow|ice)\b", _pw7):
            spec.world.ground_color = [0.82, 0.74, 0.57]
        _coast = False
        _harbor = False
        # A BEACH HAS A SEA (2026-10-11): "a lifeguard rescues three swimmers at
        # a crowded summer beach" was a plain of acacias, the water a far line
        # (a harbour, a quay, a fishing port: the coast ends in a stone quay, 2026-10-11)
        # (2026-10-24) a fish market alone is a hall (the runtime's FISHMARKET), not a quay of brick
        # warehouses: "a sushi chef buying fish at a busy tokyo fish market" stood on a european dock
        _harbor = bool(_fre.search(r"\b(harbou?rs?|quays?|quayside|docks|dockside|wharf|wharves|piers?|fishing port|fishing village|marina)\b", _pw7))
        # (2026-10-24) "a penguin sliding down an icy slope to reach the sea" had no sea: a goal of the sea is a coast
        if ((_fre.search(r"\b(beach|beaches|beachcomb\w*|tide ?pools?|rock ?pools?|seaside|lifeguards?|swimmers?|sunbathers?|surf|surfing|surfers?|lighthouses?|coastline|coastal|sea cliffs?|headland|cove|(?:above|over|overlooking|by|beside|facing) the (?:sea|ocean)|sea views?|(?:reach(?:es|ing)?|to|toward|towards|into|down to|back to) the (?:sea|ocean|shore)|(?:across|over|on|into|round|around) (?:a |the )?(?:[a-z]+ )?bay)\b", _pw7) or _harbor)
                and not _fre.search(r"\b(desert|dune|space|moon|mars|city|street|underwater)\b", _pw7)
                and not getattr(spec.world, "platforms", False) and (_arch in ("plain", "dunes", "basin", "mesa")
                     # a lighthouse stands on a coast, not on a flooded plain of islets (2026-10-12)
                     or (_arch == "archipelago" and _fre.search(r"\blighthouses?\b", _pw7) and not _fre.search(r"\bisl(and|e)s?\b", _pw7))
                     # (2026-10-22) "a surfer rides huge waves off a hawaiian beach" was planned as islands and
                     # surfed a sand spit: a beach the sentence names is a coastline unless it asks for islands
                     # (2026-10-22) "a kid flies a red kite on a windy hill above the sea" stood in a forest
                     or _fre.search(r"\b(?:above|over|overlooking|by|beside|facing) the (?:sea|ocean)\b|\bsea views?\b", _pw7)
                     or _fre.search(r"\b(?:reach(?:es|ing)?|to|toward|towards|into|down to|back to) the (?:sea|ocean|shore)\b", _pw7)
                     # (2026-10-24) a rower on the sea or a bay rows off a coast
                     or ((spec.player.ride or "") == "rowboat" and not _fre.search(r"\b(rivers?|lakes?|loch|ponds?|canals?|streams?)\b", _pw7))
                     or (_arch == "archipelago" and _fre.search(r"\b(beach|beaches|surf\w*|lifeguards?|swimmers?|seaside|coastline)\b", _pw7)
                         and not _fre.search(r"\b(isl(?:and|e)s?|islets?|archipelago|atolls?|lagoon)\b", _pw7)))):
            _arch = "archipelago"
            spec.world.archetype = "archipelago"
            _coast = not _fjord and not job.get("_naval")
            if spec.world.water_level is None:
                spec.world.water_level = 0.0
        # A RIVER IS A CHANNEL (2026-10-17): "an explorer canoes down a jungle
        # river past waterfalls" was planned as an archipelago and stood on a
        # sand spit in a round lake. A river, a stream or a canoe carves a
        # channel beside the route (build_level river=True); a river world
        # that never names islands or the sea is land with the river in it
        _river = bool(_fre.search(r"\b(rivers?|riverbanks?|riverside|streams?|creeks?|brooks?|rapids|canoe\w*|kayak\w*|rafting)\b", _pw7)
                      and not _fre.search(r"\b(sea|ocean|underwater|islands?|isle|archipelago|atoll|lagoon|space|moon|mars|city|streets?|cave\w*|stream(?:er|ing)|live ?stream\w*)\b", _pw7)
                      and not _coast and not _fjord and not job.get("_naval")
                      and spec.player.mode != "swim" and not getattr(spec.world, "platforms", False))
        if (spec.player.ride or "") == "log" and not _coast and not _fjord:
            _river = True                           # a log drive is a river, whatever else the sentence says
        # (2026-10-27) a creek, a brook, a stream to splash through: narrow and shallow, wandering across the way
        _creek = _river and bool(_fre.search(r"\b(creeks?|brooks?|streams?|becks?|burns?|rills?|rivulets?|shallows)\b", _pw7)) \
            and not _fre.search(r"\b(rivers?|rapids|canoe\w*|kayak\w*|rafting|waterfalls?|log drive|logs? down)\b", _pw7) and (spec.player.ride or "") != "log"
        # (2026-11-05) A BRIDGE CROSSES SOMETHING: "a samurai repairs three broken bridges" laid each one on dry
        # grass with a strip of painted stream under it. Mending bridges means a creek through the land
        if (not _river and not _coast and not _fjord and not job.get("_naval") and spec.player.mode != "swim"
                and not getattr(spec.world, "platforms", False)
                and any(o.kind == "repair" and _fre.search(r"\b(?:foot)?bridges?\b", (o.label or "").lower()) for o in spec.objectives)
                and not _fre.search(r"\b(sea|ocean|underwater|islands?|isle|archipelago|atoll|lagoon|space|moon|mars|city|sunken|streets?|cave\w*)\b", _pw7)):
            _river = _creek = True
            job.setdefault("notes", []).append("a creek through the land: the bridges have something to cross")
        # (2026-12-18) WHAT HAPPENS ON A BRIDGE HAS A BRIDGE: "an anime samurai duels three ronin on a bridge under
        # cherry blossoms" was a clearing of bare earth with a market's fountains and carts in it: 'bridge' named
        # the world and nothing built one. A fight, a meeting or a stand on a bridge is a river at the path's
        # shoulder, the arched bridge the runtime lays on it, and the crossing of it as the last step; whoever is
        # to be fought is met there
        _on_bridge = False
        if (not _coast and not _fjord and not job.get("_naval") and spec.player.mode == "walk" and base_spec is None
                and not getattr(spec.world, "platforms", False) and spec.genre not in ("factory", "city", "td", "tower_defense")
                and _fre.search(r"\b(?:on|upon|across|at|holds?|defends?|guards?)\s+(?:a|an|the)\s+(?:[a-z-]+\s+){0,2}(?:foot)?bridge\b", _pw7)
                and not _fre.search(r"\b(rope|swaying|suspension|hanging|plank|draw|toll|rail(?:way)?|train|highway|motorway|golden gate|brooklyn|london|sky|rainbow|ice|lava|glass|ship'?s?|captain'?s?|command|star ?ship|space ?ship)\s+bridges?\b"
                                    r"|\bbridge of (?:a|the)\b|\b(gorge|chasm|ravine|canyon|abyss|lava|sea|ocean|underwater|islands?|space|moon|mars|city|streets?|cave\w*|castle|moat|treehouses?)\b", _pw7)
                and not any(_fre.search(r"\bbridges?\b", (o.label or "").lower()) for o in spec.objectives)):
            _on_bridge = True
            _river, _creek = True, False
            from app.game_export.spec import ObjectiveSpec as _DBS
            spec.objectives = [o for o in spec.objectives if not (o.kind == "reach")] or spec.objectives
            spec.objectives.append(_DBS(kind="reach", label="the bridge", count=1))   # the fight first, then the crossing: whoever holds the bridge is met on the way to it
            job.setdefault("notes", []).append("what happens on a bridge has a bridge: a river at the path's shoulder, the bridge on it, and the crossing as the last step")
        # (2026-11-17) A RIVER YOU FOLLOW: "a shepherd follows the river through an autumn valley" laid the
        # river twenty metres off behind the trees. Followed, walked along, gone up or down, it runs at the
        # path's shoulder (build_level river_near), in sight the whole way
        _river_near = _river and not _creek and bool(_fre.search(
            r"\b(?:follow\w*|along|alongside|beside|down|up|by)\s+(?:the\s+|a\s+)?(?:\w+\s+)?(?:rivers?|riverbanks?|stream)\b|\b(?:up|down)(?:river|stream)\b|\briverside\b", _pw7))
        _river_near = _river_near or _on_bridge
        if _river_near:
            job.setdefault("notes", []).append("the river is followed: it runs at the path's shoulder")
            # and a walk along a river goes somewhere on it: with nothing to reach, the way ends
            # where an old stone bridge crosses the water (the runtime lays it on the river itself)
            if not any(o.kind in ("reach", "defend", "escort", "race", "serve", "accuse") for o in spec.objectives):
                from app.game_export.spec import ObjectiveSpec as _BOS
                spec.objectives.append(_BOS(kind="reach", label="the old stone bridge", count=1))
                job.setdefault("notes", []).append("the river walk ends at an old stone bridge")
        if _river and _arch == "archipelago":
            _arch = "plain"
            spec.world.archetype = "plain"
        # A POND IS NOT A SEA (2026-10-26): "a girl skating across a frozen pond in a Dutch village at
        # dusk" was planned as an archipelago: one cottage on a strip in a sheet of ice to the horizon.
        # A pond, a rink or a duck pond lies in a village's land
        if (_arch == "archipelago" and _fre.search(r"\b(ponds?|rinks?|duck ?ponds?|millponds?|village ?greens?)\b", _pw7)
                and not _fre.search(r"\b(sea|ocean|underwater|islands?|isle|archipelago|atoll|lagoon|venice|venetian|gondol\w*|fjords?|coast\w*|beach\w*|harbou?rs?)\b", _pw7)
                and not _coast and not _fjord and not job.get("_naval") and spec.player.mode != "swim"):
            _arch = "plain"
            spec.world.archetype = "plain"
            job.setdefault("notes", []).append("a pond lies in the land: no sea round it")
        # A POLDER (2026-10-26): "a miller grinding flour in a windmill on a sunny Dutch polder" walked a
        # pine wood on red earth. Holland is level land won from the water: green, flat, drained by
        # ditches (the runtime's POLDER cuts them), the water a hand below the fields
        if (_fre.search(r"\b(polders?|dutch|holland|netherlands|frisian|friesland)\b", _pw7)
                and not _fre.search(r"\b(city|amsterdam|rotterdam|streets?|space|moon|underwater|sea|ocean|islands?|cave\w*)\b", _pw7)
                and not _coast and not _fjord and not job.get("_naval") and spec.player.mode != "swim"
                and not getattr(spec.world, "platforms", False) and getattr(spec, "genre", "") != "factory"):
            _arch = "plain"
            spec.world.archetype = "plain"
            if spec.world.water_level is None:
                spec.world.water_level = 0.0
            if not _fre.search(r"\b(snow\w*|winter|frozen|ice|icy|skat\w*|frost\w*)\b", _pw7):
                spec.world.ground_color = [0.30, 0.46, 0.21]
            else:
                spec.world.ground_color = [0.84, 0.86, 0.88]          # a winter polder lies under snow, level and white
            job.setdefault("notes", []).append("a polder: level green land, drained by ditches")
        # THE MOON IS GREY (2026-10-11): a lunar landing stood on beige sand
        if _fre.search(r"\b(moon|lunar|apollo)\b", _pw7) and not _fre.search(r"\b(honeymoon|moonlight|moonlit|moonrise|full moon|under the moon|red|rust\w*|frozen|ice|icy)\b", _pw7) and getattr(spec, "genre", "") != "factory":
            spec.world.ground_color = [0.40, 0.39, 0.38]
        # THE ALPS ARE GREEN BELOW THE SNOW (2026-10-11): a steam train through
        # the swiss alps ran over red-brown earth; alpine pasture is grass
        if (_fre.search(r"\b(alps|alpine|swiss|switzerland|tyrol\w*|dolomites?)\b", _pw7)
                and not _fre.search(r"\b(snow\w*|winter|blizzard|frozen|ski\w*|glacier)\b", _pw7)):
            spec.world.ground_color = [0.33, 0.47, 0.25]
        # A VALLEY IS GREEN (2026-10-20): "a hiker explores a misty mountain
        # valley at sunrise" walked a red-brown dirt ditch. A mountain valley,
        # a meadow, a glen or a hiking trail is grass under the peaks, unless
        # the sentence makes it dry, cold, burnt, autumnal or another world
        # (2026-10-20) and a village, a hamlet, the cozy countryside: "a cozy seaside village at
        # dawn" was a dirt yard, and grass grows by the ground's colour
        if (_fre.search(r"\b(valleys?|meadows?|glens?|dales?|hik(?:e|er|ers|ing)|trails?|foothills?|highlands?|pastures?|mountainside"
                        r"|villages?|hamlets?|cozy|cosy|countryside|shire|farms?|farmland|orchards?|cottages?)\b", _pw7)
                and not _fre.search(r"\b(desert|dunes?|canyon|mesa|badlands?|mars|martian|moon|lunar|snow\w*|winter|frozen|ice|icy|volcan\w*|lava|ash|wasteland|autumn|fall|scorched|drought|savann?ah?|death valley)\b", _pw7)):
            _gc = list(spec.world.ground_color or [0.3, 0.3, 0.2])
            if not (_gc[1] > _gc[0] * 1.08 and _gc[1] > _gc[2]):
                spec.world.ground_color = [0.3, 0.44, 0.22]
        # A JUNGLE FLOOR IS GREEN (2026-10-17): "an explorer canoes down a jungle
        # river" was planned on brown soil, and the runtime grows grass by the
        # ground's colour, so the rainforest stood on a bare dirt yard. Under
        # the canopy the floor is a deep wet green of growth; a planner's own
        # green is kept
        if _fre.search(r"\b(jungles?|rainforests?|rain forests?|amazon\w*|tropical forests?)\b", _pw7):
            _gc = list(spec.world.ground_color or [0.3, 0.3, 0.2])
            if not (_gc[1] > _gc[0] * 1.08 and _gc[1] > _gc[2]):
                spec.world.ground_color = [0.22, 0.33, 0.14]
        # A NORTHERN COAST IS TURF (2026-10-20): "a lighthouse keeper on a stormy
        # island" and "a storm-lashed scottish island" were brown sand bars under
        # palms. A lighthouse, a storm, a gale or a north-Atlantic name on an
        # island or a coast is short wind-bitten grass over grey rock, unless the
        # sentence is tropical
        if (_fre.search(r"\b(lighthouses?|storm\w*|gales?|scottish|scotland|hebrid\w*|orkney|shetland|irish|ireland|cornwall|cornish|welsh|wales|maine|newfoundland|north sea|atlantic|faroe\w*|brittany|breton|seals?|seal pups?|sea lions?|puffins?|gannets?|walrus\w*|selkies?)\b", _pw7)
                and _fre.search(r"\b(islands?|isles?|islets?|coasts?|shores?|cliffs?|sea|bay|harbou?r|headland|beach\w*)\b", _pw7)
                and not _fre.search(r"\b(tropical|palms?|lagoon|atoll|caribbean|hawai\w*|polynesia\w*|pirates?|treasure|castaway|desert)\b", _pw7)):
            _gc = list(spec.world.ground_color or [0.3, 0.3, 0.2])
            if not (_gc[1] > _gc[0] * 1.08 and _gc[1] > _gc[2]):
                spec.world.ground_color = [0.27, 0.35, 0.2]
        # A CITY ON THE WATER (2026-10-11): Venice stands in its lagoon, so the
        # sea landform makes the water; the runtime cuts the canals (CANALS)
        if ((_fre.search(r"\b(venice|venezia|venetian|gondol\w*|grand canal|rialto|city of canals)\b", _pw7) or _watertown)
                and not getattr(spec.world, "platforms", False)):
            _arch = "archipelago"
            spec.world.archetype = "archipelago"
            if spec.world.water_level is None:
                spec.world.water_level = 0.0
        # AN ICEBERG STANDS IN THE SEA (2026-12-19): "a penguin slides down an iceberg collecting six fish" was a
        # snowfield with mountains round it, grass tufts and gazanias growing out of the snow, and no water
        # anywhere. An iceberg, an ice floe or pack ice is ice with the sea round it and nothing growing on it
        if (_fre.search(r"\b(icebergs?|ice ?floes?|pack ice|ice ?bergs?)\b", _pw7)
                and not getattr(spec.world, "platforms", False) and spec.world.sky != "space"
                and getattr(spec.world, "archetype", "plain") in ("plain", "archipelago")):
            _arch = "archipelago"
            spec.world.archetype = "archipelago"
            if spec.world.water_level is None:
                spec.world.water_level = 0.0
            spec.world.ground_color = [0.86, 0.89, 0.95]
            spec.world.grass = False
            try:
                _ga = lambda s: str(s.get("asset") if isinstance(s, dict) else getattr(s, "asset", "")).lower()
                spec.world.scatter = [s for s in (spec.world.scatter or []) if any(k in _ga(s) for k in ("boulder", "rock", "ice", "snow"))]
            except Exception:
                pass
            job.setdefault("notes", []).append("an iceberg: ice with the sea round it, nothing growing on it")
            # (2026-12-19) the ice has a shape: a berg with a high end, a low end and a sheer side;
            # pack ice in many floes with leads between
            if not (_fjord or _coast or _river or job.get("_naval")):
                job["_berg"] = "berg" if _fre.search(r"\b(icebergs?|ice ?bergs?)\b", _pw7) else "floes"
        # A PLATFORMER'S ISLANDS FLOAT (2026-09-27). "Jumps between floating
        # islands" also read as an archipelago, and the side view filled with
        # the edge of a sea. In a platformer the islands are the platforms;
        # the ground under them stays land unless the sentence asks for sea.
        if (getattr(spec.world, "platforms", False) and _arch == "archipelago"
                and not _fre.search(r"\b(sea|ocean|water|lake|river|beach|coast|shore)\b", (req.prompt or "").lower())):
            _arch = "plain"
            spec.world.archetype = "plain"
        # SPACE HAS NO SEA (2026-09-27). "Fly a fighter through an asteroid field"
        # read the field as an archipelago, and the fighter flew top-down over
        # an ocean. Under a space sky the ground is dark rock unless the
        # sentence put water there.
        if (spec.world.sky == "space"
                and not _fre.search(r"\b(sea|ocean|water|lake|river|beach|coast|shore|underwater)\b", (req.prompt or "").lower())):
            if _arch == "archipelago":
                _arch = "plain"
                spec.world.archetype = "plain"
            spec.world.water_level = None
            if list(spec.world.ground_color) == [0.35, 0.52, 0.28]:
                spec.world.ground_color = [0.20, 0.19, 0.22]      # regolith, not a meadow
        # TERRAIN RESOLUTION SCALES WITH THE WORLD (2026-09-04). grid_n was a
        # flat 48 whatever the world's size, so a 150m map had 3.1m polygons
        # and a 350m map 7.3m ones. At that size a hillside is a handful of
        # facets and every landform reads as folded card — the single biggest
        # thing standing between us and anything that looks photographed.
        # Targeting ~1.6m per cell instead, capped so the trimesh collider and
        # the level payload stay sane (128 -> 16k heights, ~120KB of JSON,
        # against 2.3k and 17KB before).
        _gn = int(max(64, min(128, round(float(spec.world.size_m) / 1.6))))
        # THE GROUND ITSELF IS ART DIRECTION (2026-09-05). Seventeen styles
        # shared ONE terrain generator — value-noise heightfield every time —
        # so however far the props and palette diverged, the third-person
        # looks kept rhyming with each other. Archetype answers "what kind of
        # place this is"; this answers what the ground is MADE of. Folded
        # planes for papercraft and comic, terraces for synthwave, modelled
        # clay for claymation and watercolour, big flat facets for lowpoly.
        # Also flattens the side-on and overhead games, where dramatic relief
        # fights a readable ground line rather than helping it.
        _STYLE_TERRAIN = {            # form, grid multiplier, amplitude mult
            "lowpoly":    ("faceted", 0.55, 1.0),
            "papercraft": ("stepped", 0.60, 0.95),
            "comic":      ("stepped", 0.70, 0.70),
            "synthwave":  ("stepped", 0.70, 1.25),
            "pixel":      ("stepped", 0.60, 0.45),
            "claymation": ("smooth",  0.85, 0.85),
            "watercolor": ("smooth",  0.90, 0.75),
            "kawaii":     ("smooth",  0.90, 0.75),
            "dunescape":  ("smooth",  0.85, 0.65),
            "noir":       ("natural", 0.75, 0.55),
            "storybook":  ("natural", 0.75, 0.55),
        }
        _tf, _gm, _am = _STYLE_TERRAIN.get(spec.style or "default",
                                           ("natural", 1.0, 1.0))
        _gn = max(40, int(_gn * _gm))
        # THE DESIGNER (2026-10-20, design.py): how the space unfolds, the one
        # mechanic this game has, and where it turns. Shapes other systems
        # own (seas, fjords, coasts, rivers, slots, platformers, side and top
        # views, factories, cities) keep the route they were built for.
        _design = None
        try:
            from app.game_export.design import design_of
            _owned = bool(_fjord or _coast or _river or job.get("_naval") or _arch in ("cave", "volcano", "archipelago")
                          or getattr(spec.world, "platforms", False) or (getattr(spec, "view", None) or "3d") != "3d"
                          or getattr(spec, "genre", "") in ("factory", "racing", "sports", "towerdefense", "citybuilder"))
            # a descent tilts the land: never under a sea, a coast, a river, a cave or a side view
            _downhill_ok = not bool(_fjord or _coast or _river or job.get("_naval") or _arch in ("cave", "volcano", "archipelago")
                                    or getattr(spec.world, "platforms", False) or (getattr(spec, "view", None) or "3d") != "3d"
                                    or getattr(spec, "genre", "") in ("factory", "towerdefense", "citybuilder")
                                    or (spec.player.ride or "") == "plane")
            _plays = not (getattr(spec.world, "platforms", False) or (getattr(spec, "view", None) or "3d") != "3d"
                          or getattr(spec, "genre", "") in ("factory", "towerdefense", "citybuilder")
                          or (spec.player.ride or "") != "" or job.get("_naval"))
            _design = design_of(req.prompt, spec.seed, owned=_owned, night=spec.world.sky in ("night", "dusk"),
                                weather=spec.world.weather, objectives=spec.objectives, downhill_ok=_downhill_ok, plays=_plays)
            job.setdefault("notes", []).append(
                f"design: {_design['layout']} layout, {_design['mechanic']} mechanic, {_design['moment']} moment ({'; '.join(_design['why'])})")
        except Exception as _de:  # noqa: BLE001 - a game without a designer is the old route
            job.setdefault("notes", []).append(f"designer skipped: {_de}")
        # (2026-11-04) climbing a sea stack is climbing: a pillar in the sea and a ledge round it (level.py)
        _stack = bool(base_spec is None and _fre.search(r"\b(sea ?stacks?|sea pillars?|sea pinnacles?)\b", (req.prompt or "").lower())
                      and _fre.search(r"\b(climb\w*|scal(?:e|es|ing)|ascend\w*|top of|summit\w*|up)\b", (req.prompt or "").lower()))
        if _stack:
            _arch = "archipelago"; spec.world.archetype = "archipelago"; spec.world.water_level = 0.0
            _coast = _fjord = _river = False
            spec.world.grass = False
            spec.world.ground_color = [0.2, 0.2, 0.2]   # sea rock, not the tan a beach is planned in
            if _design is not None and _design.get("mechanic") == "none":
                _design["mechanic"] = "breath"
            job.setdefault("notes", []).append("a sea stack to climb: a spit from the shore, a ledge winding twice round it")
        spec.world.level = build_level(
            spec.seed, spec.world.size_m, n_objectives=n_obj,
            amplitude_m=amp * _am, grid_n=_gn, regions=_regions,
            archetype=_arch, terrain_form=_tf, sea=bool(job.get("_naval")) and not _fjord, fjord=_fjord, coast=_coast, harbor=_coast and _harbor,
            # A SLOT CANYON IS A CRACK, NOT A GORGE (2026-10-13)
            slot=bool(_fre.search(r"\b(slot canyons?|slot|narrows|crevices?|fissures?|trapped in (?:a|the) canyon|pinned|wedged)\b", (req.prompt or "").lower())
                      and _fre.search(r"\b(canyons?|gorges?|crevices?|fissures?|narrows|ravines?)\b", (req.prompt or "").lower())),
            river=_river, creek=_creek, river_near=_river_near, layout=(_design or {}).get("layout", "route"), headland=bool(_coast and _hilltown), stack=_stack, berg=str(job.get("_berg") or ""),
            aloft=(spec.player.ride or "") == "plane" and not (_fjord or _coast or job.get("_naval")),
            # (2026-10-24) a crop duster over Kansas flew 37 m hills: farm and prairie country is flat
            # (2026-10-25) cliff ledges to leap between: a goat, an ibex, a climber among crags
            ledges=bool(_fre.search(r"\b(ledges?|crags?|craggy|rock shelves|cliff ?faces?)\b", (req.prompt or "").lower())
                        and _fre.search(r"\b(goats?|ibex(?:es)?|chamois|bighorns?|leap\w*|jump\w*|climb\w*|scrambl\w*|hop\w*)\b", (req.prompt or "").lower())
                        and not (_fjord or _coast or _river or job.get("_naval"))),
            aloft_relief="plains" if _fre.search(r"\b(kansas|nebraska|iowa|dakotas?|oklahoma|prairies?|plains|wheat|corn|cornfields?|farm\w*|fields?|crops?|crop ?dust\w*|harvest|barley|steppes?|pampas)\b", (req.prompt or "").lower()) else "hills")
        if isinstance(spec.world.level, dict) and spec.world.level.get("ledges"):
            spec.player.jump = True                   # a goat on the ledges leaps
            job.setdefault("notes", []).append("ledges: a band of rock shelves climbing to the top, a sheer wall above and the glacier below")
        if _giantroom and isinstance(spec.world.level, dict):
            spec.world.level["giantroom"] = _grk
        if job.get("_rooftop") and isinstance(spec.world.level, dict):
            spec.world.level["rooftop"] = True
        if _design and isinstance(spec.world.level, dict):
            spec.world.level["design"] = {k: _design[k] for k in ("layout", "mechanic", "moment")}
            spec.world.level["design"]["layout"] = spec.world.level.get("layout", "route")
        if (spec.world.level or {}).get("river"):
            # the water stands in the channel: the lake clamp would set it by
            # the land's low ground, which the carve keeps above this level
            spec.world.water_level = spec.world.level["river"]["level"]
            job.setdefault("notes", []).append("river: a channel carved beside the route, the water standing in it")
        if _tf != "natural" or _gm != 1.0:
            job.setdefault("notes", []).append(
                f"terrain form: {_tf} ({_gn}x{_gn}). The ground is shaped by "
                f"the art direction, not just coloured by it")
        job.setdefault("notes", []).append(
            f"terrain {_gn}x{_gn} "
            f"({float(spec.world.size_m) / _gn:.1f}m per polygon, was "
            f"{float(spec.world.size_m) / 48:.1f}m)")
        # GROUND FOLLOWS THE LANDFORM (2026-08-30). The first built canyon was
        # a red-rock gorge carpeted in meadow grass, which throws away most of
        # what the archetype just bought: shape read as canyon, surface read as
        # valley. The runtime picks its detail texture (grass / soil / stone /
        # sand / snow) from the ground COLOUR, so tinting the ground per
        # landform swings the material with it for free. Only applied when the
        # model left the default green — an explicit colour still wins.
        # A PALE SKY FOGS THE WHOLE FRAME (2026-09-04). world.palette.sky
        # overrides the preset, and the model keeps authoring near-white
        # washes for bright scenes — #bfe0d4 for a sunny meadow, then #c2d8f0
        # after the prompt was tightened. A sky lighter than the ground drains
        # every other colour and is a large part of the "papery" read, so this
        # is clamped here rather than asked for again: telling the model twice
        # and getting it twice is the signal to make it deterministic.
        try:
            # palette is a PaletteSpec MODEL, not a dict — the first version of
            # this guarded on isinstance(dict) and so never ran at all, and the
            # sky it was written to catch (#c2d4ff, lightness 0.88) sailed
            # straight through. Handle both shapes.
            _pal = getattr(spec.world, "palette", None)
            if isinstance(_pal, dict):
                _sky_hex = _pal.get("sky")
            else:
                _sky_hex = getattr(_pal, "sky", None) if _pal is not None else None
            if _sky_hex and str(_sky_hex).startswith("#") and len(str(_sky_hex)) == 7:
                import colorsys
                _r = int(_sky_hex[1:3], 16) / 255
                _g = int(_sky_hex[3:5], 16) / 255
                _b = int(_sky_hex[5:7], 16) / 255
                _h, _l, _sat = colorsys.rgb_to_hls(_r, _g, _b)
                # night skies are meant to be dark; only bright ones can wash
                if _l > 0.78 or (_l > 0.62 and _sat < 0.30):
                    _l2, _s2 = min(_l, 0.68), max(_sat, 0.45)
                    _r2, _g2, _b2 = colorsys.hls_to_rgb(_h, _l2, _s2)
                    _new = "#%02x%02x%02x" % (int(_r2 * 255), int(_g2 * 255),
                                              int(_b2 * 255))
                    if isinstance(_pal, dict):
                        _pal["sky"] = _new
                    else:
                        _pal.sky = _new
                    spec.world.palette = _pal
                    job.setdefault("notes", []).append(
                        f"sky deepened {_sky_hex} -> {_new} (a near-white sky "
                        f"fogs the whole frame)")
        except Exception:  # noqa: BLE001
            pass
        _ARCH_GROUND = {
            "canyon": [0.46, 0.26, 0.17],      # red rock
            "mesa":   [0.52, 0.34, 0.22],      # dusty butte
            "dunes":  [0.72, 0.62, 0.40],      # sand
            "peaks":  [0.62, 0.64, 0.66],      # bare stone above the treeline
            "basin":  [0.40, 0.42, 0.28],      # dry scrub
        }
        if (_arch in _ARCH_GROUND
                and list(spec.world.ground_color) == [0.35, 0.52, 0.28]):
            spec.world.ground_color = _ARCH_GROUND[_arch]
        if _arch != "plain":
            job.setdefault("notes", []).append(
                f"landform: {_arch} (from your prompt. The ground itself, "
                f"not just its colour)")
        if _arch == "archipelago" and spec.world.water_level is None:
            # an archipelago without a sea is just lumpy ground: this landform
            # puts most of the map below zero on purpose, so the water plane
            # IS the world and has to exist
            spec.world.water_level = 0.0
        if (spec.world.water_level is None
                and spec.world.level.get("water_suggest") is not None):
            spec.world.water_level = spec.world.level["water_suggest"]
        # RAIN DARKENS THE GROUND (2026-09-29). A stormy island came out the
        # dry orange-brown of a desert, because the ground colour is chosen
        # from the world's words and the weather is chosen separately. Wet
        # earth is darker and less saturated than dry earth; the rule is
        # physical, so it can be applied to whatever colour was picked.
        try:
            if str(getattr(spec.world, "weather", "") or "").lower() == "rain" and spec.world.ground_color:
                import colorsys as _cs
                _r, _g, _b = [float(c) for c in spec.world.ground_color[:3]]
                _h, _l, _sat = _cs.rgb_to_hls(_r, _g, _b)
                _wet = _cs.hls_to_rgb(_h, _l * 0.72, _sat * 0.75)
                spec.world.ground_color = [round(c, 4) for c in _wet]
                job.setdefault("notes", []).append(
                    "the ground is wet: rain darkens it by a quarter and takes the dust out of the colour")
        except Exception:  # noqa: BLE001
            pass
        # NOTHING THAT SWIMS ON DRY LAND (2026-09-29). A stormy island cast a
        # fish, and with no water in the world it lay on the soil at the
        # player's feet, the first thing in frame. A swimmer belongs in water:
        # with none, it goes, and the note says so rather than leaving a
        # player to wonder. Decided after the water level is final.
        # (2026-11-04) a salt marsh is a sward on mud (runtime _saltm0), whatever the planner called the ground
        if base_spec is None and _fre.search(r"\b(salt ?marsh\w*|tidal marsh\w*|saltings)\b", (req.prompt or "").lower()):
            spec.world.grass = True
            spec.world.ground_color = [0.2, 0.21, 0.13]
        # (2026-12-19) pale sand under a flat look burns out: with no texture to carry it, a low poly beach lit by the
        # sun was white from the hero's feet to the horizon. In the flat looks a very light ground is taken down to
        # a sand you can see the shadows on
        try:
            _gc = list(spec.world.ground_color or [])
            if (spec.style or "") in ("lowpoly", "papercraft") and len(_gc) == 3 and spec.world.weather != "snow":
                _lum = 0.2126 * _gc[0] + 0.7152 * _gc[1] + 0.0722 * _gc[2]
                if _lum > 0.62:
                    _kk = 0.56 / _lum
                    spec.world.ground_color = [round(_gc[0] * _kk * 1.06, 3), round(_gc[1] * _kk, 3), round(_gc[2] * _kk * 0.86, 3)]
        except Exception:
            pass
        # A SWAMP IS STANDING WATER (2026-09-30). "A toxic swamp full of
        # crocodiles" was dry ground, so the crocodiles (and their stand-in)
        # had nowhere to be and were dropped. A wetland floods its low ground:
        # the water stands at the height below which about a third of the
        # terrain lies, pools and channels between dry hummocks.
        try:
            if (spec.world.water_level is None and spec.world.sky != "space"
                    and _fre.search(r"\b(swamps?|marsh(?:es|land)?|bogs?|wetlands?|bayous?|mangroves?|fens?|mires?|everglades)\b",
                                    (req.prompt or "").lower())):
                _hs = (spec.world.level or {}).get("heights") or []
                if _hs:
                    import numpy as _np5
                    spec.world.water_level = round(float(_np5.quantile(_np5.array(_hs, dtype=float), 0.3)), 3)
                    job.setdefault("notes", []).append(
                        "a swamp stands in water: the low third of the ground is flooded")
        except Exception as _swe:  # noqa: BLE001
            job.setdefault("notes", []).append(f"swamp water skipped: {_swe}")
        # (2026-09-30) "aquatic" is the class of anything legless or swimming,
        # so a desert's snakes and a riverbank's crocodiles counted as fish and
        # were dropped from dry land. Only what lives in water goes; what also
        # lives on land stays, on the land.
        _AMPHIB = _fre.compile(r"\b(snakes?|serpents?|cobras?|vipers?|pythons?|adders?|rattlesnakes?|crocodiles?|"
                               r"alligators?|caimans?|turtles?|tortoises?|frogs?|toads?|newts?|salamanders?|"
                               r"lizards?|iguanas?|otters?|seals?|walrus(?:es)?|penguins?|crabs?|beavers?|platypus)\b")
        if (spec.world.water_level is None or _frozen_ice) and spec.entities:
            _wet = [e for e in spec.entities
                    if guess_pattern((e.name or "").lower()) == "aquatic"
                    and not _AMPHIB.search((e.name or "").lower())]
            if _wet:
                _names = sorted({(e.name or "").lower() for e in _wet})
                spec.entities = [e for e in spec.entities if e not in _wet]
                job.setdefault("notes", []).append(
                    ("the " + ", ".join(_names) + " could not be placed: this world has no water "
                     "(say a lake, a river or a coast and they will have somewhere to swim)"))
        if _regions:
            _dirname = {(0, -1): "north", (0, 1): "south",
                        (1, 0): "east", (-1, 0): "west", (0, 0): "center"}
            job.setdefault("notes", []).append(
                "semantic layout: " + ", ".join(
                    r["name"] + " in the " + _dirname.get(tuple(r["dir"]), "map")
                    for r in _regions))
        if _keep_city:
            # everything the city scan produced: footprints, the road route the
            # mission path follows, the goal pin, and any doors already planned
            for _ck in ("osm", "path", "goal", "enterable", "enterables",
                        "landmarks", "spawn"):
                if _ck in _base_level:
                    spec.world.level[_ck] = _base_level[_ck]
            job.setdefault("notes", []).append(
                "kept the base game's real-city map (%d buildings). An edit "
                "does not re-scan" % len((_base_level.get("osm") or {}).get("buildings", [])))
        # INTERIOR LEVELS (Phase 95): 'inside a castle/house/dungeon' builds
        # ROOMS — walls with colliders, doorways, furniture, torchlight. The
        # words must say inside/interior/indoor; 'defends the castle' stays an
        # exterior castle world.
        _pl = req.prompt.lower()
        if base_spec is not None:
            # EDITS NEVER RE-DERIVE THE WORLD, part 2 (2026-07-28): every
            # world-shape heuristic below (interior, enterable buildings,
            # quest chains) reads the PROMPT — and an edit's prompt is just
            # "give the knight 3 more hp", so the castle hall vanished on
            # rebuild. Heuristics on an edit read the ORIGINAL prompt plus
            # the edit text, so the world keeps its shape and explicit
            # world words in the edit still work.
            _base_prompt = (
                base_spec.get("prompt")
                or (_jobs.get(req.base_job_id) or {}).get("prompt")
                # legacy games saved before prompts rode along: the title +
                # intro + world name usually carry the setting words
                or " ".join(str(x) for x in (
                    base_spec.get("title"), base_spec.get("intro"),
                    (base_spec.get("world") or {}).get("name")) if x))
            _pl = (str(_base_prompt) + " " + req.prompt).lower()
        import re as _re3
        _im = _re3.search(
            r"\b(?:inside|interior of|indoors?|within the walls of)\s+"
            r"(?:a\s+|an\s+|the\s+)?(castle|house|mansion|dungeon|temple|"
            r"tavern|cottage|fortress|palace|room|home)?", _pl)
        # (2026-10-24) "a greenhouse garden inside a dome on Mars" built a stone dungeon: a dome or a
        # greenhouse is a glass shell standing in the open (the runtime's DOME), not a building's rooms
        if _im and not _im.group(1) and _re3.search(r"\b(green ?houses?|glass ?houses?|bio ?domes?|geodesic|domes?|hydroponic\w*|terrarium|glasshouses?)\b", _pl):
            _im = None
        # THE GENRE IMPLIES THE WORLD SHAPE (2026-08-05): a burglar game is
        # ALWAYS indoors — you cannot infiltrate a meadow. "A cat burglar
        # infiltrates a moonlit mansion" built an open grass field because
        # the prompt never said the literal word "inside". Heist words plus
        # a building noun are as strong a signal as "inside" ever was.
        _heist = _re3.search(r"\b(?:heist|burglar|burgle|burgl\w+|infiltrat\w+|"
                             r"steal|stole|stealing|rob|robbing|robbery|loot\w*|"
                             r"thief|thieve\w*|sneak\w*|stealth)\b", _pl)
        _bld = _re3.search(r"\b(mansion|museum|vault|bank|gallery|manor|estate|"
                           r"penthouse|villa|castle|house|palace|temple|"
                           r"fortress|tower|warehouse)\b", _pl)
        # A CITY HEIST IS NOT ONE ROOM (2026-08-05): in a named real city the
        # genre-implies-interior shortcut would throw the whole street grid
        # away and drop the player in a single hall. There the heist is the
        # BLOCK — see the multi-building pass after the OSM fetch. An explicit
        # "inside the vault" still wins; only the implied case defers.
        _city_heist = bool(_heist and is_city and place)
        # (2026-12-19) A HAUNTING IS INDOORS: "a ghost haunts a victorian mansion scaring four guests at midnight"
        # was a pine wood with gravestones and no house. A ghost who haunts a building haunts its rooms
        if job.get("_haunter") and _bld and not _heist and not is_city:
            _heist = _bld
        # ...and a BARE "inside" defers too. The interior regex matches the
        # word alone with no building noun, so "4 guards patrol inside them"
        # in a Manhattan heist collapsed the whole street grid into one
        # nameless dungeon. Only a named venue ("inside the vault") outranks
        # the block.
        # THE PLACE IMPLIES THE WORLD SHAPE (2026-10-05): "zombie survival in
        # an abandoned shopping mall" built an open field, because a mall
        # never needs the word "inside" said about it. A venue that is only
        # ever a building's inside builds rooms, unless the sentence puts
        # you outside it (its car park, its roof) or names a real city.
        _cafe = _re3.search(SERVICE_RE, _pl)
        _station = _re3.search(STATION_RE, _pl)
        # UNDER A SKY IS OUTSIDE (2026-12-31): "an astronaut repairs a moon base under a black sky" was built as the
        # base's corridors, with no sky to be seen. A base on the Moon or Mars that the words put under a sky, on the
        # surface or out of doors is the ground outside it
        if _station and _re3.search(r"(?:moon|lunar|mars) ?base", _station.group(0)) and _re3.search(
                r"\b(under (?:a|an|the) (?:[a-z-]+ ){0,2}sk(?:y|ies)|under the stars|on the surface|across the surface|outside (?:the |a )?(?:moon ?|lunar |mars ?)?base|out of doors|outdoors)\b", _pl):
            _station = None
        _venue = _cafe or _station or _re3.search(r"\b(shopping (?:mall|cent(?:re|er)|arcade)|mall|supermarket|"
                             r"department store|hospital|asylum|sanatorium|office block|prison|bunker|"
                             r"high school|school(?! of)|classroom|academy|laborator(?:y|ies)|lab|research (?:facility|station|base)|"
                             r"library|libraries|archives?|reading room|scriptorium|attics?|garrets?)\b", _pl)
        # (2026-12-30) a school of fish is not a school: "ten small fish drift in a school" built classrooms on the sea bed
        if _venue and _venue.group(1) == "school" and _re3.search(r"\b(fish|fishes|sardines?|dolphins?|tuna|minnows?|herrings?|mackerel|reef|seabed|underwater|ocean)\b", _pl):
            _venue = None
        # (2026-10-19) a named city only turns a heist into its block: "a chef
        # runs a busy sushi restaurant in tokyo" was a street with a campfire on
        # it, the restaurant nowhere; a chef, a nurse or a clerk works inside
        if _venue and (_re3.search(r"\b(?:outside|car ?park|parking|rooftop|roof of|street(?:s)? (?:of|around))\b", _pl)
                       or (is_city and place and _heist)):
            _venue = None
        # (2026-10-27) a polar station is huts on the ice: "a scientist launching a weather balloon from an
        # Antarctic research station" stood among lab benches under a ceiling. Out on the ice the runtime
        # builds the base (POLARBASE); only "inside" the station takes the player indoors
        if _venue and _re3.search(r"\b(antarctic\w*|arctic|polar|south pole|north pole|ice shelf|penguins?|mcmurdo|svalbard|greenland|halley|weather balloons?)\b", _pl) \
                and not _re3.search(r"\b(inside|indoors?|interior)\b", _pl):
            _venue = None
        # (2026-11-13) a station held against attackers is held from outside: "a ranger defends the research station
        # from wolves" stood in a lab room with the station built in it. The runtime builds the defended station
        try:
            from app.game_export.extractor import TD_WORDS as _TDW3
            if _venue and _re3.search(_TDW3, _pl) and not _re3.search(r"\b(inside|indoors?|interior)\b", _pl):
                _venue = None
        except Exception:
            pass
        # A CLOCK TOWER IS CLIMBED FROM INSIDE (2026-10-27): "a clockmaker climbing inside a great clock
        # tower to mend the gears before midnight" walked a torchlit dungeon. A clock tower that is climbed,
        # wound or mended is its own shaft of stairs round a pendulum, the clock room at the top
        _clockt = _re3.search(r"\b(clock ?towers?|clocktowers?|belfr(?:y|ies)|bell ?towers?|big ben|campaniles?)\b", _pl) and _re3.search(
            r"\b(inside|within|climb\w*|gears?|cogs?|pendulums?|mechanism|clockwork|stairs?|staircase|wind(?:s|ing)? (?:the|up)|mend\w*|fix\w*|repair\w*)\b", _pl)
        # (2026-12-12) a castle stormed is come at from outside: "a knight storms a castle gatehouse ... frees the
        # king from the dungeon" was the dungeon's rooms from the first step. The runtime builds the castle
        # (COURTYARD, storm); only "inside" still takes the player indoors
        _stormc = bool(_re3.search(_STORM_CASTLE_RE, _pl)) and not _im
        # A COURTYARD IS OUT OF DOORS (2026-12-31): "a ninja sneaks through a moonlit temple courtyard past stone statues" was
        # a hall under a ceiling, no moon and no statues. A theft that the words set in a courtyard, a garden or the
        # grounds is played outside, unless they also say inside
        if _heist and not _im and _re3.search(r"\b(courtyards?|gardens?|grounds|forecourt|cloisters?|moonlit|under the (?:moon|stars))\b", _pl) \
                and _re3.search(r"\b(courtyards?|gardens?|grounds|forecourt|cloisters?)\b", _pl):
            _heist = None
        if ((_im and (_im.group(1) or not _city_heist))
                or (" dungeon" in _pl and not _stormc) or (_heist and _bld and not _city_heist) or _venue or _clockt):
            from app.game_export.level import build_interior
            # (2026-12-30) "investigates a Victorian manor ... Inside there is a grandfather clock" was a torchlit dungeon:
            # an "inside" that names no building of its own means the building the description already named
            _ik_raw = ("clocktower" if _clockt else None) or (_im.group(1) if _im else None) \
                or (_bld.group(1) if (_im and _bld and not _venue) else None) \
                or (_bld.group(1) if (_heist and _bld) else None) \
                or (("station" if _station else "cafe" if _cafe else {"supermarket": "shop", "department store": "mall", "hospital": "hospital",
                     "asylum": "hospital", "sanatorium": "hospital", "office block": "office", "prison": "dungeon",
                     "bunker": "dungeon", "high school": "school", "school": "school", "classroom": "school",
                     "academy": "school", "library": "library", "libraries": "library", "archive": "library",
                     "archives": "library", "reading room": "library", "scriptorium": "library",
                     "attic": "attic", "attics": "attic", "garret": "attic", "garrets": "attic"}.get(_venue.group(1),
                     "lab" if _venue.group(1).startswith(("lab", "research")) else "mall")) if _venue else None) \
                or "dungeon"
            _ik = {"mansion": "house", "cottage": "house", "home": "house",
                   "room": "house", "tavern": "house", "temple": "castle",
                   "fortress": "castle", "palace": "castle",
                   # heist venues: grand halls read as castle, homes as house
                   "museum": "museum", "gallery": "museum", "manor": "house",
                   "estate": "house", "villa": "house", "penthouse": "house",
                   "vault": "dungeon", "bank": "castle", "warehouse": "dungeon",
                   "tower": "castle"}.get(_ik_raw, _ik_raw)
            interior = build_interior(spec.seed, _ik)
            # flat floor, no outdoor dressing, world sized to the room plan
            spec.world.level["heights"] = [0.0] * (
                spec.world.level["grid_n"] ** 2)
            spec.world.level["interior"] = interior
            spec.world.size_m = max(interior["bounds"][0], interior["bounds"][1]) + 8
            spec.world.scatter = []
            spec.world.grass = False
            spec.world.weather = "none"
            # OBJECTIVES LIVE IN THE ROOMS (2026-07-23 test: clues + beacon
            # spawned outside the walls — they still used the OUTDOOR path).
            # Goal -> far room; collectibles spread across rooms; the mission
            # path runs down the hall so zones/waypoints stay indoors too.
            _rooms = interior["rooms"]
            import random as _rnd
            _rr = _rnd.Random(spec.seed + 9)
            _far = max(_rooms, key=lambda r: r[0] * r[0] + r[1] * r[1])
            spec.world.level["goal"] = [_far[0], _far[1]]
            _pts = []
            for _k in range(max(n_obj, 1)):
                _cx, _cz, _rw, _rd = _rooms[_k % len(_rooms)]
                _pts.append([round(_cx + _rr.uniform(-_rw / 2 + 1.0, _rw / 2 - 1.0), 2),
                             round(_cz + _rr.uniform(-_rd / 2 + 1.0, _rd / 2 - 1.0), 2)])
            spec.world.level["collect_points"] = _pts
            _hall = _rooms[0]
            spec.world.level["path"] = [
                [0.0, round(-_hall[3] / 2 + 2.0, 2)], [0.0, 0.0],
                [_far[0], _far[1]]]
            spec.world.level["landmarks"] = []
            if _ik == "attic":
                # (2026-10-26) the attic is entered by the hatch at its +z end and runs to the round window
                # (the runtime turns it so); what is lost lies out among the clutter, and the walk ends at
                # the bench under the window, not at a beacon in the middle of the boards
                _aw, _ad = _hall[2], _hall[3]
                spec.world.level["collect_points"] = [[round(_rr.uniform(-_aw / 2 + 1.4, _aw / 2 - 1.4), 2), round(_rr.uniform(-_ad / 2 + 2.5, _ad / 2 - 7.0), 2)]
                                                      for _ in range(max(n_obj, 1))]
                spec.world.level["goal"] = [1.9, round(-_ad / 2 + 2.6, 2)]
                spec.world.level["path"] = [[0.0, round(_ad / 2 - 5.4, 2)], [0.0, 0.0], spec.world.level["goal"]]
                _bench = "the bench" if _re3.search(r"\b(bookbind\w*|binder|printer|scribe|writer|author|poet|clockmaker|tailor|seamstress|painter|artist)\b", _pl) else "the round window"
                for _o in spec.objectives:
                    if _o.kind == "reach":
                        _o.label = _bench
            if _ik == "clocktower":
                # (2026-10-27) in at the foot of the stair; what is mended waits on the landings (the runtime puts
                # each wheel at its height), and the walk ends in the clock room at the top, at the movement
                spec.world.level["goal"] = [-0.6, -0.75]
                spec.world.level["path"] = [[1.3, -1.6], [3.3, 3.3], [-3.3, 3.3], [-3.3, -3.3], [-0.6, -0.75]]
                for _o in spec.objectives:
                    if _o.kind == "reach":
                        _o.label = "the clock room"
            job.setdefault("notes", []).append(
                f"interior level: {_ik}. " + ("A stair round the well, the clock room at the top" if _ik == "clocktower" else "Rooms, doorways, torchlight"))
            # (2027-01-01) what the description says the room holds, stood at the far end of the hall; an edit keeps the base's
            if _ik in ("house", "castle"):
                try:
                    if base_spec is None:
                        _room_things(req.prompt or "", spec, interior, job.setdefault("notes", []))
                    else:
                        _bl = base_spec.world.level if isinstance(base_spec.world.level, dict) else {}
                        _kept = [list(_f) for _f in ((_bl.get("interior") or {}).get("furniture") or []) if str(_f[0]).startswith("np_")]
                        if _kept:
                            interior["furniture"] = [_f for _f in interior["furniture"]
                                                     if not any(abs(float(_f[1]) - float(_k[1])) < 2.2 and abs(float(_f[2]) - float(_k[2])) < 2.2 for _k in _kept)] + _kept
                except Exception as _rte:  # noqa: BLE001
                    job.setdefault("notes", []).append(f"room things skipped: {type(_rte).__name__}")
            # a mystery or a heist that happens in a cafe keeps its own story;
            # only a sentence about the work itself becomes a service game
            from app.game_export.extractor import MYSTERY_WORDS as _MYW2
            if _ik == "cafe" and not _heist and not _re3.search(_MYW2, _pl):
                from app.game_export.spec import ObjectiveSpec as _OS, EntitySpec as _ES
                # (2026-12-10) "a chef cooks five dishes in a busy paris bistro kitchen" asked for 8 orders:
                # the count is the sentence's, said in words or figures, of dishes as much as of orders
                _WNUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "twelve": 12, "a dozen": 12, "twenty": 20}
                _nm = _re3.search(r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten|twelve|a dozen|twenty)\s+(?:\w+\s+)?(?:orders?|drinks?|coffees?|customers?|cups?|dish(?:es)?|meals?|plates?|courses?|"
                                  r"bowls?|pizzas?|burgers?|cocktails?|teas?|lattes?|espressos?|sandwich(?:es)?|guests?|diners?|tables?)\b", _pl)
                _n = max(3, min(int(_nm.group(1)) if _nm.group(1).isdigit() else _WNUM[_nm.group(1)], 30)) if _nm else 8
                spec.objectives = [_OS(kind="serve", label="orders", count=_n)]
                # "before closing time" is the service's clock (the deadline rule above ran on the planner's
                # own steps, which a service game replaces)
                _cl = _re3.search(r"\bbefore (closing(?: time)?|last orders|midnight|dawn|sunrise|the bell|the rush ends|time runs out)\b", _pl)
                if _cl and not any("timer:" in a for ev in spec.events for a in ev.then):
                    from app.game_export.spec import EventSpec as _CEV
                    _clab = {"closing": "Closing time", "closing time": "Closing time", "last orders": "Last orders", "midnight": "Midnight", "dawn": "Dawn",
                             "sunrise": "Sunrise", "the bell": "The bell"}.get(_cl.group(1), "Time left")
                    spec.events.insert(0, _CEV(when="time>1", then=[f"timer:{int(min(480, 90 + 42 * _n))}:{_clab}:lose"]))
                    job.setdefault("notes", []).append(f"deadline: '{_cl.group(0)}' is a clock on the screen ({_clab})")
                # (and the same build filled the room with eight copies of the chef, cast as traffic and
                # painted like cars: nobody in a cafe is a vehicle, and nobody there is the hero twice)
                _hero = (spec.player.name or "").lower()
                spec.entities = [e for e in spec.entities if e.behavior not in ("hostile", "guard", "wander", "follow", "vehicle", "flee")
                                 and (e.name or "").lower() != _hero]
                # the people come in after the cast was resolved to meshes, so
                # each takes a dressed walker (or the woman) directly
                _wl2 = BACKEND_ROOT / "assets" / "library"
                for _who, _f in (("woman", "woman_anim.glb"), ("thug", "walker_thug.glb"),
                                 ("detective", "walker_detective.glb"), ("woman", "woman_anim.glb")):
                    if (_wl2 / _f).exists():
                        spec.entities.append(_ES(name=_who, asset=str(_wl2 / _f), behavior="customer",
                                                 count=1, speed=1.2, height_m=1.7))
                spec.world.weather = "none"
                job.setdefault("notes", []).append(f"service game: serve {_n} orders at the counter")
        # QUEST CHAINS (moon plan 3.1): a single-objective prompt becomes a
        # 3-step story — scout a Point of Interest, do the deed, reach the
        # beacon. The scout step is a collect(1) staged AT the POI (collect
        # steps consume level.collect_points in order, so prepending the POI
        # position stages it there deterministically).
        _pois2 = spec.world.level.get("pois") or []
        _gameplay = [o for o in spec.objectives if o.kind != "reach"]
        # INTENT GATE (2026-07-28): the scout step leaked into EVERY
        # single-objective game — a soccer match got "collect the abandoned
        # camp's supplies". Quest chains now require the prompt to actually
        # sound like a quest/adventure; sports, brawls, and races get
        # exactly the objectives the user asked for.
        _questy = _re3.search(
            r"\b(quest|explor\w*|adventur\w*|journey|wander|trek|search|"
            r"find|discover|scout|lost|hidden|treasure|relic|ruin\w*|"
            r"myster\w*|collect)\b", _pl)
        # PANO GATE (2026-08-04): image worlds skip quest-chain injection —
        # 'the woodcutter's stash' materializing on a user's beach photo
        # reads as rules-gone-wrong; their prompt is the whole contract.
        # NO INVENTED STEPS (2026-09-29): even gated, the scout step was a
        # step the sentence never asked for ("find the three lanterns" opened
        # on "collect the abandoned camp's supplies"). The point of interest
        # stays in the world as a place to find, with its reward, and adds no
        # objective. The block is kept, switched off, for a prompt-driven
        # quest chain later.
        _QUEST_CHAINS = False
        if (_QUEST_CHAINS and _pois2 and _questy and len(_gameplay) == 1
                and spec.player.mode == "walk"
                and not spec.world.pano
                and "interior" not in spec.world.level):
            from app.game_export.spec import ObjectiveSpec as _OS
            _poi0 = _pois2[0]
            _scout_names = {"ruin": "the old watchtower cache",
                            "camp": "the abandoned camp's supplies",
                            "shrine": "the shrine offering",
                            "circle": "the relic at the standing stones",
                            "lumber": "the woodcutter's stash"}
            spec.objectives.insert(0, _OS(
                kind="collect", count=1,
                label=_scout_names.get(_poi0["kind"], "the lost supplies")))
            spec.world.level.setdefault("collect_points", []).insert(
                0, [_poi0["x"], _poi0["z"]])
            job.setdefault("notes", []).append(
                "quest chain: scout the " + _poi0["kind"] + " first, then "
                + (_gameplay[0].label or _gameplay[0].kind))
        # ENTERABLE BUILDING (moon plan 2.2): an EXTERIOR world that mentions
        # a structure gets a real door — outside stays the level, the door
        # teleports into a generated interior past the map edge and back.
        if "interior" not in spec.world.level and not is_city and not _giantroom:
            # BUILDINGS FOR BUILDING PROMPTS (2026-09-16). Ten words used to
            # earn a door; "a haunted manor" earned nothing and stood on a
            # bare moor. Every structure a prompt is likely to name maps to
            # an interior kind (house, castle, dungeon) and a facade kit the
            # runtime stands around the door.
            _BLD = {
                "manor": ("house", "manor"), "mansion": ("house", "manor"), "estate": ("house", "manor"),
                "villa": ("house", "manor"), "hall": ("house", "manor"), "hotel": ("house", "manor"),
                "cottage": ("house", "cottage"), "cabin": ("house", "cottage"), "hut": ("house", "cottage"),
                "shack": ("house", "cottage"), "lodge": ("house", "cottage"), "farmhouse": ("house", "cottage"),
                "house": ("house", "cottage"), "home": ("house", "cottage"), "homestead": ("house", "cottage"),
                "inn": ("house", "inn"), "tavern": ("house", "inn"), "pub": ("house", "inn"), "saloon": ("house", "inn"),
                # (2026-10-07) a night out is a building too
                "club": ("house", "brownstone"), "nightclub": ("house", "brownstone"), "bar": ("house", "brownstone"),
                "casino": ("castle", "limestone"), "theatre": ("castle", "limestone"), "theater": ("castle", "limestone"),
                "castle": ("castle", "keep"), "fortress": ("castle", "keep"), "keep": ("castle", "keep"),
                "palace": ("castle", "keep"), "citadel": ("castle", "keep"), "fort": ("castle", "keep"),
                "temple": ("castle", "chapel"), "church": ("castle", "chapel"), "chapel": ("castle", "chapel"),
                "cathedral": ("castle", "chapel"), "monastery": ("castle", "chapel"), "abbey": ("castle", "chapel"),
                "shrine": ("castle", "chapel"), "tower": ("castle", "tower"), "lighthouse": ("lighthouse", "lighthouse"),
                "watchtower": ("castle", "tower"), "observatory": ("castle", "tower"),
                "warehouse": ("dungeon", "warehouse"), "bunker": ("dungeon", "warehouse"), "vault": ("dungeon", "warehouse"),
                "dungeon": ("dungeon", "keep"), "mill": ("dungeon", "warehouse"), "station": ("dungeon", "warehouse"),
                "laboratory": ("dungeon", "warehouse"), "lab": ("dungeon", "warehouse"), "barn": ("dungeon", "warehouse"),
                "library": ("castle", "limestone"), "museum": ("castle", "limestone"), "bank": ("castle", "limestone"),
            }
            # (2026-12-30) a water tower is a tank on legs (the runtime's prop), not a tower to walk into
            _sm = _re3.search(r"\b(" + "|".join(sorted(_BLD, key=len, reverse=True)) + r")s?\b", _re3.sub(r"\bwater ?towers?\b", " ", _pl))
            # a railway's station is the platform at the end of the line, which
            # the runtime builds (RAIL); a warehouse door in the woods is not it
            if _sm and _sm.group(1) == "station" and _re3.search(r"\b(trains?|locomotives?|railways?|railroads?|steam engines?|tram)\b", _pl):
                _sm = None
            # (2026-10-26) a space station is the runtime's own (ORBIT outside, the station interior inside), not a warehouse door
            if _sm and _sm.group(1) == "station" and _re3.search(r"\b(space ?stations?|orbit\w*|iss|astronauts?|cosmonauts?|spacewalk\w*|zero[- ]?g\w*)\b", _pl):
                _sm = None
            # (2026-10-27) and a polar station is the runtime's base on the ice (POLARBASE), not a warehouse door
            if _sm and _sm.group(1) in ("station", "lab", "laboratory", "bunker") and _re3.search(r"\b(antarctic\w*|arctic|polar|south pole|north pole|ice shelf|penguins?|mcmurdo|svalbard|greenland|halley)\b", _pl):
                _sm = None
            # (2026-11-13) and the station a defence holds is the runtime's field station at the goal, not a warehouse door
            if _sm and _sm.group(1) == "station":
                try:
                    from app.game_export.extractor import TD_WORDS as _TDW4
                    if _re3.search(_TDW4, _pl):
                        _sm = None
                except Exception:
                    pass
            # (2026-11-04) outside a jungle or the East a shrine is small, what someone built beside a path
            # (the runtime's wayside chapel at the goal), not a monument you walk into
            if _sm and _sm.group(1) == "shrine" and not _re3.search(
                    r"\b(samurai|ninjas?|shinto|zen|pagodas?|kyoto|edo|shogun\w*|dojo|cherry blossoms?|sakura|japan\w*|chin(?:a|ese)|asian|kung fu|shaolin|"
                    r"monks?|bamboo|torii|koi|geisha|ronin|korea\w*|tibet\w*|himalaya\w*|monaster\w*|buddhis\w*|"
                    r"jungle|rain ?forest|amazon|tropical|maya\w*|aztec|inca|mexic\w*|egypt\w*|pharaoh\w*|pyramids?|desert|canyons?|sunken)\b", _pl):
                _sm = None
            if _sm:
                from app.game_export.level import build_interior
                _ek_raw = _sm.group(1)
                _ek, _kit = _BLD[_ek_raw]
                _eplan = build_interior(spec.seed + 7, _ek)
                # (2027-01-01) what the description says is inside stands in the hall you step into
                if base_spec is None and _ek in ("house", "castle"):
                    try:
                        _room_things(req.prompt or "", spec, _eplan, job.setdefault("notes", []), inside=False)
                    except Exception as _rte2:  # noqa: BLE001
                        job.setdefault("notes", []).append(f"room things skipped: {type(_rte2).__name__}")
                import random as _rnd2
                _er = _rnd2.Random(spec.seed + 13)
                _lm = spec.world.level.get("landmarks") or []
                if _lm:
                    _door = [_lm[0][0], _lm[0][1]]
                else:
                    _half2 = spec.world.size_m / 2
                    _door = [round(_half2 * 0.5, 2), round(_half2 * _er.uniform(-0.3, 0.3), 2)]
                # a temple in Japan or China is a pagoda, not a chapel (2026-10-07)
                # (2026-11-04) "a samurai repairs three broken bridges in an old castle" stood before a Scottish keep
                if _ek_raw in ("castle", "fortress", "keep", "palace", "fort", "citadel") and _re3.search(
                        r"\b(samurai|ninjas?|shogun\w*|daimyo|ronin|kyoto|edo|osaka|himeji|japan\w*)\b", _pl):
                    _kit = "pagoda"
                elif _ek_raw in ("temple", "shrine", "monastery", "pagoda", "dojo") and _re3.search(
                        r"\b(samurai|ninjas?|shinto|zen|pagodas?|kyoto|edo|shogun\w*|dojo|cherry blossoms?|sakura|japan\w*|"
                        r"chin(a|ese)|kung fu|shaolin|monks?|bamboo|torii|koi|geisha|ronin)\b", _pl):
                    _kit = "pagoda"
                # AN ANCIENT TEMPLE IS A MONUMENT (2026-10-10): "reach an ancient
                # temple" across a red canyon stood a chapel front, which at a
                # canyon's scale read as a hut. A temple that is not a church
                # and not East Asian is a stepped stone platform with a portal
                elif _ek_raw in ("temple", "shrine") and not _re3.search(
                        r"\b(church|chapel|cathedral|christian|priest|parish|gothic|bell ?tower)\b", _pl):
                    _kit = "ancient"
                # A LIGHTHOUSE STANDS WHERE THE WALK ENDS (2026-10-12): "a keeper
                # climbs the lighthouse to relight the lamp" put the tower on the
                # far shore while the walk ended on a spit facing it. Its door is at
                # the goal, a step short of it along the way the path came in.
                # (2026-11-04) AN ESCAPE LEAVES THE PLACE: "a knight escapes from an old castle" started in the
                # woods and walked to the castle gate. The place stands behind you at the start; the way out
                # is the far end of the walk, marked as the border, not the building
                if _re3.search(r"\b(?:escap\w*|break\w*|flee\w*|runs?|running) (?:out )?(?:of |from )(?:\w+ ){0,4}" + _ek_raw + r"s?\b", _pl) and spec.world.level.get("goal"):
                    _g = spec.world.level["goal"]; _gl = (_g[0] ** 2 + _g[1] ** 2) ** 0.5 or 1.0
                    _door = [round(-_g[0] / _gl * 15.0, 2), round(-_g[1] / _gl * 15.0, 2)]
                    for _o in spec.objectives:
                        if _o.kind == "reach" and _ek_raw in (_o.label or "").lower():
                            _o.label = "the border"
                    job.setdefault("notes", []).append(f"an escape: the {_ek_raw} behind you at the start, the way out ahead")
                if _ek_raw == "lighthouse" and spec.world.level.get("goal") and spec.world.level.get("path"):
                    _g = spec.world.level["goal"]; _pp = spec.world.level["path"][-2] if len(spec.world.level["path"]) > 1 else [0.0, 0.0]
                    _dl = ((_g[0] - _pp[0]) ** 2 + (_g[1] - _pp[1]) ** 2) ** 0.5 or 1.0
                    # the door just short of the goal, so the tower stands on the land the path ends on
                    _door = [round(_g[0] - (_g[0] - _pp[0]) / _dl * 1.5, 2), round(_g[1] - (_g[1] - _pp[1]) / _dl * 1.5, 2)]
                spec.world.level["enterable"] = {"plan": _eplan, "door": _door, "facade": _kit, "label": "the " + _ek_raw}
                job.setdefault("notes", []).append(
                    f"the {_ek_raw} stands at its door ({_kit} facade, {_ek} inside): step through the glow to go inside")
        def _use_city(osm, label):
            spec.world.level["osm"] = osm
            # streets are the level: the mission path FOLLOWS the road
            # route (race rivals, collectibles and the goal pin to it) and
            # the ground is dead flat so nothing pokes through the asphalt
            route = osm.get("route")
            if route:
                spec.world.level["path"] = route
                spec.world.level["goal"] = list(route[-1])
                n = len(route)
                spec.world.level["collect_points"] = [
                    list(route[int((k + 1) / (n_obj + 1) * (n - 1))])
                    for k in range(n_obj)]
                g = spec.world.level["grid_n"]
                spec.world.level["heights"] = [0.0] * (g * g)
            spec.world.scatter = [s for s in spec.world.scatter
                                  if "building" not in Path(s.asset).name]
            job.setdefault("notes", []).append(
                f"{label}: {len(osm['buildings'])} buildings, {len(osm['roads'])} roads, "
                f"route={'yes' if route else 'no'}")
        osm = None
        if place:
            stage(f"fetching {place} map (OpenStreetMap)")
            osm = build_osm_city(place, spec.world.size_m)
            if osm:
                _use_city(osm, f"real-city map: {place} (© OpenStreetMap contributors)")
            else:
                job.setdefault("notes", []).append(
                    f"OSM fetch for '{place}' unavailable: a procedural district stands in")
        if is_city and not osm and not spec.world.level.get("interior"):
            from app.game_export.level import build_proc_city
            stage("laying out the district")
            # a cozy town, a village, a quaint harbour town: low and narrow
            _pt = (req.prompt or "").lower()
            # (2026-10-25) an old European city is its old town, not a downtown: "a street musician playing violin
            # in a snowy Prague square at night" stood between glass offices on a four-lane road
            _town = bool(_fre.search(r"\b(cozy|cosy|quaint|village|hamlet|cottages?|small town|little town|market town|"
                                     r"seaside town|old town|old quarter|medieval town|storybook|cute|suburbs?|suburban|cul-de-sac|"
                                     r"prague|praha|vienna|wien|krak[oó]w|cracow|bruges|brugge|ghent|tallinn|riga|vilnius|salzburg|innsbruck|"
                                     r"lisbon|porto|seville|toledo|granada|edinburgh|york|bath|rothenburg|heidelberg|nuremberg|n[uü]rnberg|"
                                     r"strasbourg|colmar|ljubljana|dubrovnik|budapest|bratislava|bern|lucerne|zurich|florence|siena|verona|"
                                     r"bologna|copenhagen|stockholm|gamla stan|bergen|amsterdam|delft|antwerp|quebec|old montreal)\b", _pt)) \
                or (bool(_fre.search(r"\btowns?\b", _pt)) and not _fre.search(r"\b(city|cities|downtown|metropolis|skyscrapers?|neon|cyberpunk|urban)\b", _pt))
            _oldtown = bool(_fre.search(r"\b(old town|old quarter|medieval town|prague|praha|vienna|wien|krak[oó]w|cracow|bruges|brugge|ghent|tallinn|riga|vilnius|"
                                        r"salzburg|innsbruck|lisbon|porto|seville|toledo|granada|edinburgh|rothenburg|heidelberg|nuremberg|n[uü]rnberg|"
                                        r"strasbourg|colmar|ljubljana|dubrovnik|budapest|bratislava|bern|lucerne|florence|siena|verona|bologna|"
                                        r"copenhagen|gamla stan|bergen|amsterdam|delft|antwerp|quebec|old montreal)\b", _pt))
            osm = build_proc_city(int(spec.seed or 0), spec.world.size_m, place or (spec.world.name or "city"), town=_town, old=_oldtown)
            if osm:
                _use_city(osm, "procedural town (no map needed): lanes, houses and shops of two or three storeys" if _town
                          else "procedural district (no map needed): avenues, streets, a tall core")

        # ── MULTI-BUILDING CITY HEIST (2026-08-05) ──────────────────────────
        # The flagship shape: a burglar working a real block. Several OSM
        # footprints each get their own interior parked past the map edge and
        # a glowing door on their street face; the loot spreads ACROSS them,
        # so finishing the job means four break-ins, not one room sweep. Runs
        # after the OSM fetch because it needs the real footprints and the
        # road route (the door faces the nearest street).
        if _city_heist and spec.world.level.get("osm"):
            from app.game_export.level import plan_enterables, spread_loot
            _want = 4
            _nm = _re3.search(r"\b(\d+)\s+(?:buildings?|houses?|homes?|shops?|"
                              r"stores?|apartments?|places?)\b", _pl)
            if _nm:
                _want = max(2, min(5, int(_nm.group(1))))
            _ents = plan_enterables(spec.world.level["osm"], spec.world.level,
                                    spec.seed, spec.world.size_m, want=_want)
            if _ents:
                spec.world.level["enterables"] = _ents
                if n_obj:
                    spec.world.level["collect_points"] = spread_loot(
                        _ents, n_obj, spec.seed)
                # ONE SENTRY PER VENUE minimum: with 4 doors and 2 guards two
                # buildings were free money, and the stealth loop only exists
                # where somebody is watching.
                _gs = [e for e in spec.entities if e.behavior == "guard"]
                if _gs:
                    _have = sum(e.count for e in _gs)
                    if _have < len(_ents):
                        _gs[0].count += len(_ents) - _have
                job.setdefault("notes", []).append(
                    "city heist: " + str(len(_ents)) + " enterable buildings ("
                    + ", ".join(e["label"] for e in _ents)
                    + "): walk to a glowing door to go inside")
            else:
                job.setdefault("notes", []).append(
                    "no footprint suited an enterable door. Street-level heist")

        # THE STORY (2026-10-12): a narrator, a chapter, a prologue and an
        # in-world line per objective, written for this game (story.py); an
        # edit keeps the story it had
        if not getattr(spec, "story", None) and getattr(spec, "genre", "") != "factory":
            stage("writing the story")
            try:
                from app.game_export.story import write_story
                spec.story = write_story(spec, req.prompt or "", verbose=False)
            except Exception as _se:
                job.setdefault("notes", []).append(f"story skipped: {type(_se).__name__}")

        # (2026-12-30) grass the user turned off (or on) by an edit stays so: a dozen places above decide it again from the world
        if spec.world.grass_user is not None:
            spec.world.grass = bool(spec.world.grass_user)
        # (2026-12-30) the things the description names, stood beside the path (a fresh build only: an edit keeps the base's)
        if base_spec is None:
            try:
                from app.game_export.spec import PlacedItemSpec as _PIS
                for _np in _named_props(req.prompt or "", spec, job.setdefault("notes", [])):
                    _pi = _PIS(**_np)
                    if _pi.collide and "blocks_enemies" not in _pi.rules:
                        _pi.rules.append("blocks_enemies")
                    if _pi.kind == "campfire" and "safe_zone" not in _pi.rules:
                        _pi.rules.append("safe_zone")
                    spec.world.placed_items.append(_pi)
            except Exception as _npe:  # noqa: BLE001
                job.setdefault("notes", []).append(f"named things skipped: {type(_npe).__name__}")
            # (2027-01-02) WHO KEEPS THE STALL: "a merchant stands at his stall" built the stall and nobody at it. Where a
            # stall stands and the description puts a merchant, a vendor or a trader at one, one of the townsfolk already
            # cast stands in front of it under that name
            try:
                _mm = _fre.search(r"\b(merchant|vendor|trader|shopkeeper|stallholder)\b", (req.prompt or "").lower())
                _st = next((i for i in spec.world.placed_items if i.kind == "stall"), None)
                _body = next((e for e in spec.entities if (e.name or "").lower() in ("man", "woman", "villager", "gardener", "farmer")
                              and e.behavior in ("wander", "static", "guide") and e.asset), None)
                if _mm and _st and _body and _fre.search(r"\bstalls?\b", (req.prompt or "").lower()) \
                        and not any(_mm.group(1) in (e.name or "").lower() or _mm.group(1) in str(getattr(e, "role", "") or "").lower() for e in spec.entities):
                    import math as _mth
                    _d = _mth.hypot(_st.x, _st.z) or 1.0
                    _lp = (spec.world.level or {}).get("path") or []
                    _near = min(_lp, key=lambda q: (q[0] - _st.x) ** 2 + (q[1] - _st.z) ** 2) if _lp else [0.0, 0.0]
                    _vx, _vz = _near[0] - _st.x, _near[1] - _st.z
                    _vl = _mth.hypot(_vx, _vz) or 1.0
                    _me = _body.model_copy(update={"name": _mm.group(1), "behavior": "static", "count": 1,
                                                   "at": [round(_st.x + _vx / _vl * 1.3, 2), round(_st.z + _vz / _vl * 1.3, 2)]})
                    spec.entities.append(_me)
                    job.setdefault("notes", []).append(f"a {_mm.group(1)} stands at the stall (played by the library's {_body.name})")
            except Exception as _mke:  # noqa: BLE001
                job.setdefault("notes", []).append(f"stall keeper skipped: {type(_mke).__name__}")
            # (2027-01-02) THE ONES WHO RUN AWAY: "three villagers run away from them" were strollers. Townsfolk the
            # description says run, flee, scatter or hide are afraid: they run from a foe that comes near, and are
            # nobody's quarry
            try:
                _rm = _fre.search(r"\b(villagers?|townsfolk|townspeople|peasants?|people|farmers?|children|kids|civilians?|bystanders?|shoppers?|crowd)\s+"
                                  r"(?:all\s+)?(?:run|runs|running|flee|flees|fleeing|scatter|scatters|scattering|hide|hides|hiding|panic|panics)\b", (req.prompt or "").lower())
                if _rm and any(e.behavior in ("hostile", "guard") for e in spec.entities):
                    _n_af = 0
                    for _e in spec.entities:
                        if _e.behavior == "wander" and not _e.spectral and (_e.name or "").lower() in ("man", "woman", "villager", "gardener", "farmer", "boy", "girl", "child", "peasant"):
                            _e.afraid = True; _n_af += _e.count
                    if _n_af:
                        job.setdefault("notes", []).append(f"the {_rm.group(1)} run from a foe that comes near ({_n_af})")
            except Exception as _afe:  # noqa: BLE001
                job.setdefault("notes", []).append(f"the afraid skipped: {type(_afe).__name__}")
        stage("building")
        # RESOLVED spec (absolute asset paths) — lets Game Projects re-export
        # this exact level later without re-running extraction
        job["spec_resolved"] = spec.model_dump()
        # the ORIGINAL prompt rides along (2026-07-28): edits re-run the
        # world-shape heuristics, which must read what the user first asked
        # for — an edit chain keeps the earliest real prompt
        job["spec_resolved"]["prompt"] = (
            base_spec.get("prompt") if base_spec else None) or req.prompt
        # A HERO WHO WALKS HAS A RIG (2026-10-06): "an astronaut floats through
        # a space station" failed verification with skins=0 clips=0. The build
        # had taken the stand-in, but the astronaut's background generation
        # registered its bare mesh in the moment before export and that was
        # shipped. A walking hero without a rig is swapped for a rigged
        # stand-in here, and the next build gets the real one.
        try:
            if (spec.player.mode == "walk" and spec.player.asset
                    and not str(spec.player.asset).startswith("proc:")
                    and (spec.player.name or "").lower().split()[-1:] not in (["snail"], ["slug"], ["worm"], ["caterpillar"], ["leech"])   # a crawler glides; no rig
                    and getattr(spec, "genre", "adventure") != "factory"
                    and not _glb_rigged(spec.player.asset)):
                for _cand in ("man", "walker", "woman"):
                    _g2 = ensure_playable(_cand, verbose=False) or library.resolve(_cand)
                    if _g2 and _glb_rigged(_g2):
                        job.setdefault("notes", []).append(
                            f"the hero's mesh arrived without its rig in time; '{_cand}' plays this build")
                        spec.player.asset = str(_g2)
                        break
        except Exception as _rg:
            job.setdefault("notes", []).append(f"rig guard skipped: {_rg}")
        out_dir = GAME_JOBS_DIR / f"job_{job_id}"
        dist = export_web_game(spec, out_dir, verbose=False)
        # persist the full spec so this game stays EDITABLE across restarts
        import json as _json
        (out_dir / "spec_full.json").write_text(
            _json.dumps(job["spec_resolved"]), encoding="utf-8")

        stage("verifying")
        v = verify_dist(dist)
        if not v["ok"]:
            raise RuntimeError(f"verify failed: {v['errors']}")

        if req.godot:
            stage("emitting godot project")
            from app.game_export.godot_exporter import export_godot_game
            export_godot_game(spec, out_dir, verbose=False)
            job["godot_path"] = str(out_dir / "godot")

        _free_vram_for_play(job)             # the shot gate, the audit and the player all need the GPU now
        job["status"] = "complete"
        job["play_url"] = f"/games/job_{job_id}/dist/"
        job["genre"] = getattr(spec, "genre", "adventure")   # the studio offers creative mode to a factory
        job["checks"] = len(v["checks"])
        # SHOTGATE (2026-07-29): give the build EYES — load the exported game
        # in headless Chrome, press START, run, screenshot, surface errors.
        # Best-effort: node/chrome absent or timeout never fails the build.
        try:
            stage("visual gate")
            import subprocess as _sp
            shot = out_dir / "dist" / "_shot.png"
            r = _sp.run(
                ["node", str(BACKEND_ROOT / "tools" / "shotgate" / "shot.mjs"),
                 f"http://127.0.0.1:8789/games/job_{job_id}/dist/index.html",
                 str(shot)],
                capture_output=True, text=True, timeout=90,
                cwd=str(BACKEND_ROOT / "tools" / "shotgate"))
            # DOES IT MATCH THE BRIEF (2026-09-03). "Rendered clean" was
            # true of every bug in the 2026-09-03 pass: the green canyon,
            # the sunken sailboat and the photoreal neon racer all passed
            # this gate. The running game now reports what it actually
            # built and we hold that against the spec that asked for it.
            _facts = {}
            for _ln in (r.stdout or "").splitlines():
                if _ln.startswith("SHOTGATE-FACTS "):
                    try:
                        _facts = json.loads(_ln[len("SHOTGATE-FACTS "):])
                    except Exception:  # noqa: BLE001
                        _facts = {}
            if _facts:
                from ..game_export.brief_check import check_brief
                _miss = check_brief(spec, _facts)
                job["facts"] = _facts
                for _m in _miss:
                    job.setdefault("notes", []).append(f"⚠ off-brief: {_m}")
                if _miss:
                    job["brief_errors"] = _miss
            if r.returncode == 0 and shot.exists():
                job["shot"] = f"/games/job_{job_id}/dist/_shot.png"
                job.setdefault("notes", []).append(
                    "visual gate: rendered clean, no runtime errors"
                    + ("" if not _facts else
                       ": and matches the brief" if not job.get("brief_errors")
                       else f": but {len(job['brief_errors'])} thing(s) off-brief"))
                job["checks"] = job.get("checks", 0) + 1
            elif r.returncode == 2:
                # LOUD, NOT BURIED (2026-08-05): a shader link failure
                # ("VALIDATE_STATUS false") renders a BLACK ROOM, yet the
                # build still said complete because runtime errors were
                # appended as one note among many and nothing surfaced them.
                # Broken output must never read as a clean build.
                _det = (r.stderr or "").replace("SHOTGATE-ERRORS", "").strip()
                job["visual_errors"] = _det[:400]
                _fatal = ("VALIDATE_STATUS" in _det or "Shader Error" in _det
                          or "is not a function" in _det
                          or "before initialization" in _det)
                job.setdefault("notes", []).append(
                    ("⚠ VISUAL GATE FAILED: the game renders broken: "
                     if _fatal else "⚠ visual gate: runtime errors. ")
                    + _det[:220])
                if shot.exists():
                    job["shot"] = f"/games/job_{job_id}/dist/_shot.png"
        except Exception as _ge:  # noqa: BLE001
            # BEST-EFFORT MUST NOT MEAN SILENT (2026-09-03). This handler
            # swallowed a NameError for a whole release: json was never
            # imported here, so the gate raised on its first line and every
            # build reported no screenshot, no facts and no complaint. A gate
            # that can disable itself without saying so is not a gate.
            job.setdefault("notes", []).append(
                f"⚠ visual gate did not run ({type(_ge).__name__}: {_ge})"[:200])
        # ── SCENE AUDIT (2026-08-25, critique-loop phase 1) ─────────────
        # The shot gate above answers "does it render without errors". This
        # answers "is what it rendered PLAUSIBLE": the game audits its own
        # scene graph headless — floating, buried, inside-a-wall — and the
        # corrections are written next to the build, where the runtime
        # applies them at every boot. One confirm pass proves they landed.
        # Best-effort like the shot gate: no chrome, no audit, no failure.
        try:
            stage("scene audit")
            import subprocess as _sp3
            import json as _json3
            _aurl = f"http://127.0.0.1:8789/games/job_{job_id}/dist/index.html"

            def _run_audit():
                r3 = _sp3.run(
                    ["node", str(BACKEND_ROOT / "tools" / "shotgate" / "audit.mjs"),
                     _aurl],
                    capture_output=True, text=True, timeout=150,
                    cwd=str(BACKEND_ROOT / "tools" / "shotgate"))
                for ln in (r3.stdout or "").splitlines():
                    if ln.startswith("AUDIT-JSON "):
                        return _json3.loads(ln[len("AUDIT-JSON "):])
                return None

            _rep = _run_audit()
            if _rep is not None:
                _dfx = [d for d in _rep.get("defects", []) if d.get("fix")]
                if _dfx:
                    (out_dir / "dist" / "audit_fixes.json").write_text(
                        _json3.dumps({"fixes": [{"id": d["id"], "fix": d["fix"]}
                                                for d in _dfx]}),
                        encoding="utf-8")
                    _rep2 = _run_audit()
                    _left = (len(_rep2.get("defects", []))
                             if _rep2 is not None else None)
                    _kinds = {}
                    for d in _dfx:
                        _kinds[d["type"]] = _kinds.get(d["type"], 0) + 1
                    job["audit"] = {"checked": _rep.get("checked"),
                                    "found": len(_rep["defects"]),
                                    "fixed": len(_dfx), "remaining": _left}
                    job.setdefault("notes", []).append(
                        "scene audit: fixed "
                        + ", ".join(f"{v} {k}" for k, v in _kinds.items())
                        + (f": {_left} remaining after apply"
                           if _left is not None else ""))
                    if _left == 0:
                        job["checks"] = job.get("checks", 0) + 1
                else:
                    job["audit"] = {"checked": _rep.get("checked"),
                                    "found": 0, "fixed": 0}
                    job.setdefault("notes", []).append(
                        f"scene audit: {_rep.get('checked', 0)} objects checked"
                        ": nothing floating, buried or inside a wall")
                    job["checks"] = job.get("checks", 0) + 1
        except Exception:  # noqa: BLE001
            pass
        stage("done")
        _record_finish(row_id, True, job["play_url"], None)
    except Exception as e:
        job["status"] = "failed"
        job["error"] = f"{type(e).__name__}: {e}"
        job["trace"] = traceback.format_exc()[-1500:]
        stage("failed")
        _record_finish(row_id, False, None, job["error"])


def open_spec_as_job(spec_dict: dict, title: str = "", prompt: str = "",
                     player: str | None = None) -> int:
    """Phase 43: open a SAVED level spec as a live job. Exact deterministic
    re-export (no LLM, no re-casting), so project levels are playable,
    Inspectable and editable again in seconds. The job carries spec_resolved,
    which is what the edit bar and 'save back to level' need."""
    global _next_id
    with _lock:
        job_id = _next_id
        _next_id += 1
        _jobs[job_id] = {
            "id": job_id, "prompt": prompt, "status": "running",
            "stage": "queued", "title": title,
            "created_at": time.time(), "updated_at": time.time(),
        }

    def _run() -> None:
        job = _jobs[job_id]
        try:
            import json as _json
            from app.game_export.spec import spec_from_dict
            from app.game_export.verify_game import verify_dist
            from app.game_export.web_exporter import export_web_game
            job["stage"] = "building"
            spec = spec_from_dict(spec_dict)
            job["title"] = spec.title or title
            job["seed"] = spec.seed
            job["player"] = player or spec.player.name
            out_dir = GAME_JOBS_DIR / f"job_{job_id}"
            dist = export_web_game(spec, out_dir, verbose=False)
            job["spec_resolved"] = spec.model_dump()
            (out_dir / "spec_full.json").write_text(
                _json.dumps(job["spec_resolved"]), encoding="utf-8")
            job["stage"] = "verifying"
            v = verify_dist(dist)
            if not v["ok"]:
                raise RuntimeError(f"verify failed: {v['errors']}")
            job["status"] = "complete"
            job["play_url"] = f"/games/job_{job_id}/dist/"
            job["checks"] = len(v["checks"])
            job["stage"] = "done"
        except Exception as e:
            job["status"] = "failed"
            job["error"] = f"{type(e).__name__}: {e}"
            job["trace"] = traceback.format_exc()[-1500:]
            job["stage"] = "failed"
        job["updated_at"] = time.time()

    threading.Thread(target=_run, daemon=True).start()
    return job_id


@router.post("/api/game/export")
def export_game(req: GameExportRequest):
    global _next_id
    # HOT EDIT SHORT-CIRCUIT (2026-08-05): when an edit only moves runtime
    # dials, return the patch immediately — no job, no rebuild, no re-roll
    # of a world the user already approved. The studio applies it to the
    # running game in a frame. This is the single biggest felt change:
    # iteration stops costing two minutes.
    if req.base_job_id is not None:
        _hot = classify_hot_edit(req.prompt)
        if _hot:
            _bj = _jobs.get(req.base_job_id)
            if _bj:
                _bj.setdefault("notes", []).append(
                    "live edit (no rebuild): "
                    + ", ".join(f"{k}={v}" for k, v in _hot.items()))
            return {"ok": True, "hot": True, "patch": _hot,
                    "job_id": req.base_job_id}
    with _lock:
        job_id = _next_id
        _next_id += 1
        _jobs[job_id] = {
            "id": job_id, "prompt": req.prompt, "status": "running",
            "stage": "queued", "created_at": time.time(), "updated_at": time.time(),
        }
    t = threading.Thread(target=_run_job, args=(job_id, req), daemon=True)
    t.start()
    return {"ok": True, "job_id": job_id}


@router.post("/api/game/jobs/{job_id}/godot")
def export_job_godot(job_id: int):
    """Emit a Godot 4 project for THIS game, from its saved spec.

    THE GAME YOU HAVE, NOT A NEW ONE (2026-10-02). The studio's Godot button
    started a fresh generation from job.prompt, which after an edit is the
    edit's own sentence ("place a fence here"), so the Godot build was a
    different world made from the wrong words, and a level opened from a
    project (prompt "") failed outright. It now exports the resolved spec the
    web build was made from, which carries the original prompt.
    """
    import json as _json
    from app.game_export.spec import spec_from_dict as _sfd
    from app.game_export.godot_exporter import export_godot_game
    job = _jobs.get(job_id)
    out_dir = GAME_JOBS_DIR / f"job_{job_id}"
    # the full saved spec first (absolute asset paths); a job restored from
    # disk only knows its dist/spec.json, whose assets are relative to dist
    data = None
    sp = out_dir / "spec_full.json"
    if sp.exists():
        data = _json.loads(sp.read_text(encoding="utf-8"))
    if data is None:
        data = (job or {}).get("spec_resolved")
    if not data:
        raise HTTPException(status_code=404, detail="this game has no saved spec to export; rebuild it once first")
    data = _json.loads(_json.dumps(data))
    _dist = out_dir / "dist"

    def _abs(a):
        if isinstance(a, str) and a.startswith("./"):
            return str((_dist / a[2:]).resolve())
        return a
    if isinstance(data.get("player"), dict):
        data["player"]["asset"] = _abs(data["player"].get("asset"))
    for e in data.get("entities") or []:
        if isinstance(e, dict):
            e["asset"] = _abs(e.get("asset"))
    for sc in ((data.get("world") or {}).get("scatter") or []):
        if isinstance(sc, dict):
            sc["asset"] = _abs(sc.get("asset"))
    try:
        spec = _sfd(dict(data))
        if data.get("prompt") and not getattr(spec, "prompt", None):
            spec.prompt = data.get("prompt")
        proj = export_godot_game(spec, out_dir, verbose=False)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"godot export failed: {type(e).__name__}: {e}")
    if job is not None:
        job["godot_path"] = str(proj)
    return {"ok": True, "godot_path": str(proj), "prompt": getattr(spec, "prompt", None)}


@router.get("/api/game/jobs/{job_id}")
def get_game_job(job_id: int):
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="game job not found")
    return {"ok": True, "job": {k: v for k, v in job.items() if k != "trace"},
            "trace": job.get("trace")}


@router.get("/api/game/jobs")
def list_game_jobs():
    return {"ok": True, "jobs": sorted(_jobs.values(), key=lambda j: -j["id"])[:50]}


@router.get("/api/game/library")
def get_library():
    """The generated-asset catalog (the user's creations ARE the marketplace).
    Raw entries are generations awaiting first-use optimization."""
    import json as _json
    from app.game_export import library as lib
    out = []
    try:
        data = _json.loads(lib.LIBRARY_JSON.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    import hashlib as _hl
    # THE JUDGE'S VIEW (2026-09-25): each entry carries the manifest's verdict
    # (good / fair / poor), the reasons, how much the judge believes it looks
    # like its name, and the triangle count, so the Assets page is the
    # library's quality board and not only its list.
    by_file = {}
    try:
        for r in _json.loads((BACKEND_ROOT / "assets" / "library_manifest.json").read_text(encoding="utf-8")).get("assets", []):
            by_file[r.get("file", "").lower()] = r
    except Exception:
        by_file = {}
    # NEWEST FIRST: library.json preserves insertion order — reverse it so
    # freshly created characters top the Assets page
    for kind, entry in list(data.items())[::-1]:
        rel = entry if isinstance(entry, str) else entry.get("raw", "")
        p = lib.BACKEND_ROOT / rel
        key = _hl.md5(kind.lower().encode("utf-8")).hexdigest()[:12]
        has_thumb = (BACKEND_ROOT / "renders" / "_actor_cache" / f"{key}_ref.png").exists()
        stem = "".join(ch if ch.isalnum() else "_" for ch in kind)
        has_render = (BACKEND_ROOT / "tools" / "shotgate" / "renders" / f"{stem}_shaded.png").exists()
        rec = by_file.get(Path(rel).name.lower(), {}) if rel else {}
        rd = rec.get("render") or {}
        # the rig lives in <kind>_anim.glb, a record of its own: its bones say what body this is
        arec = by_file.get(Path(rel).stem.lower() + "_anim.glb", {}) if rel else {}
        bones = arec.get("bones") or rec.get("bones") or 0
        out.append({
            "kind": kind,
            "ready": isinstance(entry, str),
            "path": rel,
            "size_mb": round(p.stat().st_size / 1e6, 1) if p.exists() else None,
            "source": "generated",
            "thumb": f"/api/game/library/thumb/{kind}" if has_thumb else None,
            "render": f"/api/game/library/render/{kind}" if has_render else None,
            "verdict": rec.get("verdict"),
            "reasons": rec.get("quality_reasons") or [],
            "looks_like": rd.get("looks_like"),
            "tris": (rec.get("mesh") or {}).get("tris"),
            "rigged": bool(arec) or bool(rec.get("skinned")) or bool(rec.get("clips")),
            "body": "biped" if (rec.get("biped") or arec.get("biped")) else ("quadruped" if bones and bones <= 14 else None),
        })
    return {"ok": True, "assets": out, "count": len(out),
            "verdicts": {v: sum(1 for a in out if a["verdict"] == v) for v in ("good", "fair", "poor")}}


@router.get("/api/game/library/render/{kind}")
def library_render(kind: str):
    """The judge's picture: the shaded three-quarter render assetview.mjs made
    of the model itself, which is what the verdict was scored on."""
    from fastapi.responses import FileResponse
    stem = "".join(ch if ch.isalnum() else "_" for ch in kind)
    p = BACKEND_ROOT / "tools" / "shotgate" / "renders" / f"{stem}_shaded.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail="no render for this asset")
    return FileResponse(str(p), media_type="image/png")


@router.get("/api/game/library/thumb/{kind}")
def library_thumb(kind: str):
    """Character thumbnail = its SDXL reference image (the exact picture the
    3D mesh was built from. The most honest preview possible)."""
    import hashlib as _hl
    from fastapi.responses import FileResponse
    key = _hl.md5(kind.lower().encode("utf-8")).hexdigest()[:12]
    p = BACKEND_ROOT / "renders" / "_actor_cache" / f"{key}_ref.png"
    if not p.exists():
        raise HTTPException(status_code=404, detail="no thumbnail for this character")
    return FileResponse(str(p), media_type="image/png")


class RerollAssetRequest(BaseModel):
    kind: str = Field(min_length=2, max_length=60)


@router.post("/api/game/reroll_asset")
def reroll_asset(req: RerollAssetRequest):
    """HERO REROLL (Phase 108): purge every cache for `kind` and regenerate
    with a random seed offset — a different take on the same character.
    Blocking (~6 min GPU); the frontend shows progress and then rebuilds
    the game so the new hero ships."""
    # WITH THE JUDGE IN THE LOOP (2026-09-25): a reroll is tools/regen.py,
    # the same path the library's poor models are remade by. The old model
    # is retired (kept under assets/library/_retired), two seeds are tried,
    # each rendered and judged, and a good or fair result is kept; a kind
    # that is still poor is left out, where a stand-in plays it honestly.
    import json as _j
    import subprocess as _sp
    import sys as _sys
    from app.game_export import library as _lib
    kind = req.kind.strip().lower()
    log = BACKEND_ROOT / "renders" / "reroll_last.log"
    try:
        with open(log, "w", encoding="utf-8") as fh:
            _sp.run([_sys.executable, "-u", str(BACKEND_ROOT / "tools" / "regen.py"), "--attempts", "2", kind],
                    cwd=str(BACKEND_ROOT), stdout=fh, stderr=_sp.STDOUT, timeout=3600, check=False,
                    env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, f"reroll failed for '{kind}': {type(e).__name__}")
    _lib._MANIFEST = None
    verdict = "unknown"
    try:
        entry = _j.loads(_lib.LIBRARY_JSON.read_text(encoding="utf-8")).get(kind)
        rel = entry if isinstance(entry, str) else (entry or {}).get("raw", "")
        rec = _lib._manifest().get(Path(rel).name.lower()) if rel else None
        verdict = (rec or {}).get("verdict", "unknown" if rel else "left out")
    except Exception:
        pass
    if verdict not in ("good", "fair"):
        raise HTTPException(500, f"reroll of '{kind}' came out {verdict}; the old model is retired and a "
                                 "stand-in plays the part until a better seed lands (renders/reroll_last.log)")
    return {"ok": True, "kind": kind, "verdict": verdict}


@router.post("/api/game/jobs/{job_id}/cancel")
def cancel_job(job_id: int):
    """Phase 125: cancel a running build. Kills any generation subprocess
    (TRELLIS/TripoSG/TripoSR inference) and marks the job failed; the
    worker thread then errors out at its next subprocess call. The purged
    character re-generates cleanly on the next prompt that needs it."""
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    if job.get("status") != "running":
        return {"ok": True, "already": job.get("status")}
    killed = 0
    try:
        # (2026-12-30) wmic and taskkill on Windows as before, ps and a signal elsewhere
        from app.osutil import kill_processes_matching
        killed = kill_processes_matching(r"trellis|triposg|inference_")
    except Exception:
        pass
    job["status"] = "failed"
    job["error"] = "cancelled by user"
    job["stage"] = "cancelled"
    job["updated_at"] = time.time()
    return {"ok": True, "killed_processes": killed}


@router.post("/api/game/upload_splat")
async def upload_splat(request: __import__("fastapi").Request):
    """Phase 136: accept a .ply/.splat/.ksplat upload (raw body, filename in
    X-Filename header) into assets/splats/. Returns the backend-relative
    path to pass as the export request's `splat` field."""
    name = request.headers.get("x-filename", "world.ply")
    import re as _re
    name = _re.sub(r"[^A-Za-z0-9._-]", "_", name)[-80:]
    if not name.lower().endswith((".ply", ".splat", ".ksplat")):
        raise HTTPException(400, "expected a .ply / .splat / .ksplat file")
    dest = BACKEND_ROOT / "assets" / "splats" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = await request.body()
    if len(body) > 800 * 1024 * 1024:
        raise HTTPException(413, "splat too large (800MB cap)")
    dest.write_bytes(body)
    return {"ok": True, "path": f"assets/splats/{name}", "mb": round(len(body) / 1e6, 1)}


@router.get("/api/game/splats")
def list_splats():
    """Phase 137: splat worlds available on disk (uploads + trained + samples)."""
    d = BACKEND_ROOT / "assets" / "splats"
    items = []
    if d.exists():
        for f in sorted(d.iterdir()):
            if f.suffix.lower() in (".ply", ".splat", ".ksplat") and f.is_file():
                # PROVENANCE (2026-09-30): a splat the studio made (imagined or
                # trained) says so in its .meta.json; anything else (a sample
                # someone downloaded) is flagged, since it ships in the game
                src = None
                try:
                    _m = f.with_name(f.name + ".meta.json")
                    if _m.exists():
                        src = json.loads(_m.read_text(encoding="utf-8")).get("source")
                except Exception:
                    src = None
                items.append({"name": f.name, "path": f"assets/splats/{f.name}",
                              "mb": round(f.stat().st_size / 1e6, 1),
                              "provenance": src or "unknown",
                              "licence_note": None if src else
                              "origin not recorded: check its licence before selling a game made with it"})
    return {"ok": True, "splats": items}


_splat_jobs: dict[int, dict] = {}
_splat_seq = {"n": 0}


@router.post("/api/game/train_splat")
async def train_splat(request: __import__("fastapi").Request):
    """Phase 137 Tier 2: upload a walkthrough VIDEO (raw body, X-Filename),
    train a Gaussian-splat world from it (ffmpeg -> COLMAP -> Brush).
    Long-running (20-60 min). Returns a job id to poll."""
    import re as _re
    name = _re.sub(r"[^A-Za-z0-9._-]", "_",
                   request.headers.get("x-filename", "capture.mp4"))[-80:]
    if not name.lower().endswith((".mp4", ".mov", ".mkv", ".webm", ".avi")):
        raise HTTPException(400, "expected a video file (.mp4/.mov/.mkv/.webm)")
    body = await request.body()
    if len(body) > 2000 * 1024 * 1024:
        raise HTTPException(413, "video too large (2GB cap)")
    vdir = BACKEND_ROOT / "assets" / "splats" / "_train"
    vdir.mkdir(parents=True, exist_ok=True)
    vid = vdir / name
    vid.write_bytes(body)
    out = BACKEND_ROOT / "assets" / "splats" / (Path(name).stem + ".ply")

    with _lock:
        _splat_seq["n"] += 1
        job_id = _splat_seq["n"]
        _splat_jobs[job_id] = {"id": job_id, "status": "running",
                               "stage": "queued", "splat": None, "error": None}

    def _train() -> None:
        job = _splat_jobs[job_id]
        try:
            import subprocess
            p = subprocess.Popen(
                [sys.executable, str(BACKEND_ROOT / "scripts" / "train_splat.py"),
                 str(vid), str(out)],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                cwd=str(BACKEND_ROOT))
            tail: list[str] = []
            for line in p.stdout or []:
                line = line.strip()
                if line:
                    tail.append(line)
                    tail[:] = tail[-30:]
                if line.startswith("STAGE:"):
                    job["stage"] = line.split(":", 1)[1]
            p.wait()
            if p.returncode == 0 and out.exists():
                # up-axis sidecar for export auto-fit (COLMAP frames are y-down)
                import json as _json
                Path(str(out) + ".meta.json").write_text(
                    _json.dumps({"source": "brush", "up": "y_down"}), encoding="utf-8")
                job["status"] = "complete"
                job["stage"] = "done"
                job["splat"] = f"assets/splats/{out.name}"
            else:
                job["status"] = "failed"
                job["error"] = "\n".join(tail[-6:]) or f"exit {p.returncode}"
        except Exception as e:  # noqa: BLE001
            job["status"] = "failed"
            job["error"] = str(e)

    threading.Thread(target=_train, daemon=True).start()
    return {"ok": True, "job_id": job_id}


class ImagineSplatRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=300)


@router.post("/api/game/imagine_splat")
def imagine_splat(req: ImagineSplatRequest):
    """Phase 137 Tier 3: text -> Gaussian splat. SDXL paints the reference,
    original TRELLIS (MIT) decodes it as 3D Gaussians and saves a .ply.
    GPU job (~5-10 min after first-run model downloads)."""
    import re as _re
    slug = _re.sub(r"[^a-z0-9]+", "_", req.prompt.lower()).strip("_")[:48] or "splat"
    out = BACKEND_ROOT / "assets" / "splats" / f"{slug}.ply"

    with _lock:
        _splat_seq["n"] += 1
        job_id = _splat_seq["n"]
        _splat_jobs[job_id] = {"id": job_id, "status": "running",
                               "stage": "reference", "splat": None, "error": None}

    def _imagine() -> None:
        job = _splat_jobs[job_id]
        try:
            import subprocess
            from app.asset_gen.reference import generate_reference, unload_reference_pipeline
            from app.game_export.generate import _minimal_slots
            ref = BACKEND_ROOT / "assets" / "splats" / "_train" / f"{slug}_ref.png"
            ref.parent.mkdir(parents=True, exist_ok=True)
            slots = _minimal_slots(req.prompt, "structure")
            generate_reference(slots, output_path=ref, style="photoreal", seed=42)
            unload_reference_pipeline()
            job["stage"] = "gaussians"
            from app.osutil import venv_python as _venv_python
            vpy = _venv_python(BACKEND_ROOT / "venv_trellis")
            r = subprocess.run(
                [str(vpy), str(BACKEND_ROOT / "scripts" / "text_to_splat.py"),
                 str(ref), str(out)],
                capture_output=True, text=True, cwd=str(BACKEND_ROOT),
                timeout=3600)
            if r.returncode == 0 and out.exists():
                # up-axis sidecar for export auto-fit (TRELLIS gaussians are z-up)
                import json as _json
                Path(str(out) + ".meta.json").write_text(
                    _json.dumps({"source": "trellis", "up": "z"}), encoding="utf-8")
                job["status"] = "complete"
                job["stage"] = "done"
                job["splat"] = f"assets/splats/{out.name}"
            else:
                tail = ((r.stdout or "") + "\n" + (r.stderr or "")).strip().splitlines()
                job["status"] = "failed"
                job["error"] = "\n".join(tail[-6:]) or f"exit {r.returncode}"
        except Exception as e:  # noqa: BLE001
            job["status"] = "failed"
            job["error"] = str(e)

    threading.Thread(target=_imagine, daemon=True).start()
    return {"ok": True, "job_id": job_id}


@router.post("/api/game/upload_scene")
async def upload_scene(request: __import__("fastapi").Request):
    """Phase 140 (the mint.gg pattern, local): drop a SCENE IMAGE and it
    becomes the world — gemma3-vision describes it, SDXL img2img expands it
    into a seamless 360 equirect panorama, and the runtime uses it as the
    visible world backdrop AND the light source (IBL), so meshes match the
    backdrop (the coherence mint's splat worlds lack). Returns a job id
    (same poll endpoint as splat jobs)."""
    import re as _re
    name = _re.sub(r"[^A-Za-z0-9._-]", "_",
                   request.headers.get("x-filename", "scene.png"))[-80:]
    if not name.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
        raise HTTPException(400, "expected an image (.png/.jpg/.webp)")
    pdir = BACKEND_ROOT / "assets" / "panos"
    (pdir / "_src").mkdir(parents=True, exist_ok=True)
    # MULTI-PHOTO (Arc H1): multipart posts carry 2-8 views of the SAME place
    # (what mint asks for, and the only honest way to get real coverage).
    # A raw body is still the single-photo path, unchanged.
    srcs: list[Path] = []
    _ctype = (request.headers.get("content-type") or "").lower()
    if _ctype.startswith("multipart/form-data"):
        form = await request.form()
        for _k, _v in form.multi_items():
            fn = getattr(_v, "filename", None)
            if not fn or not fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                continue
            fn = _re.sub(r"[^A-Za-z0-9._-]", "_", fn)[-80:]
            data = await _v.read()
            if not data or len(data) > 40 * 1024 * 1024:
                continue
            p = pdir / "_src" / fn
            p.write_bytes(data)
            srcs.append(p)
            if len(srcs) >= 8:
                break
        if not srcs:
            raise HTTPException(400, "no usable images in the upload")
        name = srcs[0].name
    else:
        body = await request.body()
        if len(body) > 40 * 1024 * 1024:
            raise HTTPException(413, "image too large (40MB cap)")
        p = pdir / "_src" / name
        p.write_bytes(body)
        srcs = [p]
    src = srcs[0]
    slug = _re.sub(r"[^a-z0-9]+", "_", Path(name).stem.lower()).strip("_")[:48] or "scene"
    out = pdir / f"{slug}.jpg"

    with _lock:
        _splat_seq["n"] += 1
        job_id = _splat_seq["n"]
        _splat_jobs[job_id] = {"id": job_id, "status": "running",
                               "stage": "reading image", "splat": None,
                               "pano": None, "hint": None, "error": None}

    def _pano() -> None:
        job = _splat_jobs[job_id]
        try:
            import base64
            import json as _json
            import urllib.request as _ur
            # 1 — the local vision LLM describes the scene (drives both the
            # panorama prompt and the world mood)
            caption = ""
            try:
                b64 = base64.b64encode(src.read_bytes()).decode()
                req2 = _ur.Request(
                    "http://127.0.0.1:11434/api/chat",
                    data=_json.dumps({
                        "model": "gemma3:12b", "stream": False,
                        "options": {"num_ctx": int(__import__("os").environ.get(
                            "OLLAMA_NUM_CTX", "16384"))},
                        "messages": [{"role": "user", "content":
                            "Describe this scene for a 360 panorama prompt in "
                            "one line: setting, time of day, weather, mood, "
                            "key colors. No preamble.",
                            "images": [b64]}]}).encode(),
                    headers={"Content-Type": "application/json"})
                caption = _json.load(_ur.urlopen(req2, timeout=180))["message"]["content"].strip()[:300]
            except Exception:  # noqa: BLE001 — caption is enrichment
                caption = "an atmospheric outdoor scene"
            job["hint"] = caption
            # persist the caption — at BUILD time it steers the whole world
            # (terrain palette, trees, sky) to MATCH the image, so the level
            # belongs inside the panorama instead of clashing with it
            (pdir / f"{slug}.txt").write_text(caption, encoding="utf-8")
            job["stage"] = "painting panorama"
            # 2 — THE 'WALK INTO THE IMAGE' REBUILD (2026-08-04): the photo
            # survives VERBATIM at its natural field of view (~62 deg) —
            # SDXL only INPAINTS the world around it, and the original is
            # composited back pixel-perfect afterward. The old path
            # stretched the photo to 180 deg and repainted ALL of it at
            # strength 0.52, so the user's own image never survived into
            # the game. This is the property the reference splat demos
            # have: the image IS the view you walk into, untouched.
            from PIL import Image
            from PIL import ImageDraw as _ID
            from PIL import ImageFilter as _IF
            import numpy as np
            im = Image.open(src).convert("RGB")
            W, H = 2560, 1280
            iw, ih = im.size
            # ══ THE ROOT-CAUSE FIX (2026-08-05) ═══════════════════════════
            # Every 'it looks stretched' report traces to ONE geometric bug:
            # we pasted a PERSPECTIVE photo straight into an EQUIRECTANGULAR
            # panorama. Those are different projections — like pasting a flat
            # map onto a globe. The horizon bent, verticals sheared, and the
            # ground smeared into a funnel when reprojected down.
            #
            # Correct operation: treat the photo as what it is — a pinhole
            # camera view with a focal length — and RAY-TRACE it into equirect.
            # For each panorama pixel we build its 3D ray, intersect it with
            # the photo's image plane, and sample. Straight lines stay
            # straight, the horizon lands exactly at latitude 0, and the
            # ground below the horizon maps to real distances on the floor.
            HFOV = 88.0                     # phone-ish wide; honest footprint
            uu, vv = np.meshgrid((np.arange(W) + 0.5) / W,
                                 (np.arange(H) + 0.5) / H)
            lon_e = (uu - 0.5) * 2.0 * np.pi
            lat_e = (0.5 - vv) * np.pi

            def _warp_one(pim, yaw_deg):
                """Ray-trace ONE pinhole photo into the equirect at a given
                yaw. Multi-photo worlds (Arc H1) call this per photo — real
                coverage from real views beats inventing 300 degrees of
                scenery, which is the whole reason mint asks for 2-8 images."""
                pw, ph = pim.size
                fpx = (pw / 2.0) / np.tan(np.radians(HFOV / 2.0))
                lo = lon_e - np.radians(yaw_deg)          # rotate into its sector
                dx = np.cos(lat_e) * np.sin(lo)
                dy = np.sin(lat_e)
                dz = -np.cos(lat_e) * np.cos(lo)          # camera looks down -Z
                fw = dz < -1e-6
                with np.errstate(divide="ignore", invalid="ignore"):
                    px = np.where(fw, fpx * dx / (-dz) + pw / 2.0, -1e9)
                    py = np.where(fw, -fpx * dy / (-dz) + ph / 2.0, -1e9)
                ins = fw & (px >= 0) & (px <= pw - 1.001) \
                    & (py >= 0) & (py <= ph - 1.001)
                pa = np.asarray(pim, dtype=np.float32)
                xj = np.clip(px, 0, pw - 1.001); yj = np.clip(py, 0, ph - 1.001)
                x0j = xj.astype(np.int32); y0j = yj.astype(np.int32)
                fxj = (xj - x0j)[..., None]; fyj = (yj - y0j)[..., None]
                wv = (pa[y0j, x0j] * (1 - fxj) * (1 - fyj)
                      + pa[y0j, x0j + 1] * fxj * (1 - fyj)
                      + pa[y0j + 1, x0j] * (1 - fxj) * fyj
                      + pa[y0j + 1, x0j + 1] * fxj * fyj)
                return wv, ins

            # MULTI-PHOTO (Arc H1): every extra photo is real information the
            # diffuser no longer has to hallucinate. Photos are spread evenly
            # around the compass; photo 0 stays at yaw 0 so the player still
            # spawns facing the primary view.
            _ims = []
            for _sp in srcs:
                try:
                    _ims.append(Image.open(_sp).convert("RGB"))
                except Exception:
                    pass
            if not _ims:
                _ims = [im]
            _n_ph = len(_ims)
            warped = np.zeros((H, W, 3), dtype=np.float32)
            inside = np.zeros((H, W), dtype=bool)
            inside0 = None
            for _i, _pim in enumerate(_ims):
                _yaw = (360.0 / _n_ph) * _i if _n_ph > 1 else 0.0
                _wv, _ins = _warp_one(_pim, _yaw)
                _fresh = _ins & ~inside          # first photo wins overlaps
                warped[_fresh] = _wv[_fresh]
                inside |= _ins
                if inside0 is None:
                    inside0 = _ins.copy()        # tile prior uses photo 0 ONLY
            if _n_ph > 1:
                job["stage"] = f"placing {_n_ph} photos around the compass"
            photo_eq = Image.fromarray(warped.astype(np.uint8))
            photo_mask = Image.fromarray((inside * 255).astype(np.uint8))
            # bounding box of the photo's true angular footprint
            # MULTI-PHOTO FIX (2026-08-05): the bbox must come from ONE
            # photo's footprint. With photos spread around the compass the
            # merged bbox spans the whole frame INCLUDING the unfilled gaps,
            # so the tile prior tiled black and img2img (not mask-aware)
            # preserved it — verified: black wedges between every view.
            _bb = inside0 if inside0 is not None else inside
            _cols = np.where(_bb.any(axis=0))[0]
            _rows = np.where(_bb.any(axis=1))[0]
            sx0, src_w2 = int(_cols[0]), int(_cols[-1] - _cols[0] + 1)
            sy0, src_h = int(_rows[0]), int(_rows[-1] - _rows[0] + 1)
            srcp = photo_eq.crop((sx0, sy0, sx0 + src_w2, sy0 + src_h))
            canvas = Image.new("RGB", (W, H))
            # r2 PRIOR: the blurred full-stretch let the model invent a
            # different valley at a different scale. Instead, EDGE-EXTEND
            # the photo outward (columns/rows continue their own content),
            # then blur lightly — the surround is forced to continue THIS
            # scene's horizon, palette and structure.
            # r6 (kept): the prior must carry real TEXTURE — a blurred palette
            # field gives the diffuser nothing to denoise into and it returns
            # the blur (4 verified failed runs, inpaint AND img2img alike).
            # Alternating mirrored tiles of the warped photo supply structure;
            # img2img reinterprets them into fresh matching scenery.
            # The tiles are now EQUIRECT-WARPED, so the invented surround
            # shares the photo's projection instead of fighting it.
            tile_src = srcp.resize((src_w2, H), Image.LANCZOS)
            tile_flip = tile_src.transpose(Image.FLIP_LEFT_RIGHT)
            for tx in range(0, W, src_w2):
                canvas.paste(tile_flip if (tx // src_w2) % 2 else tile_src, (tx, 0))
            # composite the ray-traced photo through its TRUE footprint mask
            # (the footprint is a barrel-shaped region, not a rectangle —
            # that curvature IS the correct equirect geometry)
            canvas.paste(photo_eq, (0, 0), photo_mask)
            mask = Image.fromarray(
                (255 - np.asarray(photo_mask.filter(_IF.MaxFilter(9)))).astype(np.uint8))
            mask = mask.filter(_IF.GaussianBlur(6))
            from app.asset_gen.reference import _load_t2i_pipeline, unload_reference_pipeline
            from diffusers import StableDiffusionXLImg2ImgPipeline
            t2i = _load_t2i_pipeline()
            # r5: the INPAINT pipeline returned unpainted color fields at
            # every strength/tiling combination tried (3 verified runs).
            # img2img is the path already proven in character generation:
            # repaint the whole tile from the palette prior, then composite
            # the untouched photo back on top.
            i2i = StableDiffusionXLImg2ImgPipeline(**t2i.components)
            # r4 TILED OUTPAINT (verified fix): inpainting the whole 2:1
            # equirect in one pass returned empty color fields at ANY
            # strength — SDXL is trained on ~1:1 and collapses on a 1792x896
            # canvas. Instead the world grows outward in 1024x1024 SQUARE
            # steps the model handles natively: each pass sees a strip of
            # already-real pixels on one side and paints the rest, so the
            # panorama continues the photo instead of inventing a new scene.
            pw = 1024
            pano_prompt = ("360 degree panorama continuing outward from the "
                           "scene, " + caption
                           + ", photorealistic, consistent horizon line, "
                             "matching light and colors, no seams")
            neg = "text, watermark, people, frame, border, blurry, distorted"
            res = canvas
            for direction in ("right", "left"):
                # walk outward from the photo in half-tile steps
                steps = int(np.ceil(((W - src_w2) / 2) / (pw // 2)))
                for si in range(steps):
                    if direction == "right":
                        x_end = min(W, sx0 + src_w2 + (si + 1) * (pw // 2))
                        x_start = max(0, x_end - pw)
                    else:
                        x_start = max(0, sx0 - (si + 1) * (pw // 2))
                        x_end = min(W, x_start + pw)
                    if x_end - x_start < 64:
                        continue
                    tile = res.crop((x_start, 0, x_end, H)).resize((pw, pw), Image.LANCZOS)
                    tmask = mask.crop((x_start, 0, x_end, H)).resize((pw, pw), Image.LANCZOS)
                    if np.asarray(tmask).mean() < 4:
                        continue                       # nothing left to paint
                    # NOTE: never name this 'out' — that's the pano's output
                    # PATH in the enclosing scope (cost one failed run)
                    # 0.85: high enough to break the repeated-photo pattern
                    # into new scenery, low enough to keep its structure
                    tile_out = i2i(prompt=pano_prompt, negative_prompt=neg,
                                   image=tile, strength=0.85,
                                   guidance_scale=6.5,
                                   num_inference_steps=28).images[0]
                    painted = tile_out.resize((x_end - x_start, H), Image.LANCZOS)
                    # keep whatever was already REAL in this strip (the photo
                    # and previously-painted pixels) — mask decides per pixel
                    keep = tmask.resize((x_end - x_start, H), Image.LANCZOS)
                    res.paste(painted, (x_start, 0), keep)
                    # painted pixels are now REAL: they anchor the next step
                    md = _ID.Draw(mask)
                    md.rectangle([x_start, 0, x_end, H], fill=0)
                    md.rectangle([sx0 - 2, sy0 - 2, sx0 + src_w2 + 2, sy0 + src_h + 2], fill=0)
            # the ray-traced photo goes back through its true footprint —
            # geometrically exact, and it always wins over generated pixels
            res.paste(photo_eq, (0, 0), photo_mask)
            arr = np.asarray(res).astype(np.float32)
            # 2b — POLE REPAIR (2026-08-05): SDXL has no concept of equirect
            # projection, so in the top/bottom bands it paints BUILDINGS —
            # verified: upside-down towers overhead and aerial streets
            # underfoot. Geometry knows better: above the scene there is
            # sky, below it there is ground. Both poles are rebuilt by
            # vertically extending the nearest valid row and easing into a
            # single averaged colour at the pole itself, so the dome closes
            # cleanly instead of pinwheeling invented architecture.
            _pol = np.radians(38.0)
            _lat_col = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
            _top_i = int(np.argmax(_lat_col < _pol))          # first row below +38
            _bot_i = int(np.argmax(_lat_col < -_pol))         # first row below -38
            if 0 < _top_i < _bot_i < H:
                _sky = arr[_top_i:_top_i + 12].mean(axis=(0, 1))
                _gnd = arr[max(0, _bot_i - 12):_bot_i].mean(axis=(0, 1))
                for _y in range(_top_i):
                    t = 1.0 - (_y / max(_top_i - 1, 1))       # 1 at pole
                    arr[_y] = arr[_top_i] * (1 - t) + _sky * t
                for _y in range(_bot_i, H):
                    t = (_y - _bot_i) / max(H - _bot_i - 1, 1)
                    arr[_y] = arr[_bot_i - 1] * (1 - t) + _gnd * t
            # 3 — horizontal wrap-seam blend so the pano tiles at 0/360
            blend = 96
            for x in range(blend):
                a = x / blend
                arr[:, x] = arr[:, x] * a + arr[:, -blend + x] * (1 - a)
            # EXPOSURE NORMALISATION (2026-08-05): a blanket runtime lift
            # blew out bright source photos and still left dark ones murky
            # (verified: a sunset test photo rendered as white haze).
            # Normalise HERE instead — every panorama lands on the same
            # mid-tone, so ONE neutral runtime exposure serves all images.
            # Gentle (sqrt, clamped) so contrast and mood survive.
            _luma = float((arr * np.array([0.299, 0.587, 0.114])).sum(-1).mean())
            if 4.0 < _luma < 250.0:
                arr = np.clip(arr * float(np.clip(np.sqrt(112.0 / _luma),
                                                  0.72, 1.5)), 0, 255)
            Image.fromarray(arr.astype(np.uint8)).save(out, "JPEG", quality=90)
            try:
                unload_reference_pipeline()
            except Exception:
                pass
            # PHASE B — depth lift: Depth-Anything-V2-Small (Apache-2.0)
            # estimates per-pixel depth on the panorama; the runtime
            # displaces a dome with it so the world has REAL PARALLAX as
            # the player moves (the walkable-splat feel, no splats needed).
            job["stage"] = "measuring depth"
            try:
                from transformers import pipeline as _tfpipe
                # DPT-MiDaS (MIT/Apache): the installed transformers predates
                # the 'depth_anything' model type — DPT is the supported
                # classic and plenty for dome displacement
                dp = _tfpipe("depth-estimation",
                             model="Intel/dpt-hybrid-midas", device=0)
                dres = dp(Image.fromarray(arr.astype(np.uint8)))
                dm = np.asarray(dres["depth"], dtype=np.float32)
                dm = (dm - dm.min()) / max(float(dm.max() - dm.min()), 1e-6)
                Image.fromarray((dm * 255).astype(np.uint8)) \
                    .resize((768, 384)).save(pdir / f"{slug}_d.png")
                del dp
                import torch as _t2
                if _t2.cuda.is_available():
                    _t2.cuda.empty_cache()
                # ── SPLAT LIFT (2026-08-04, the mint answer): synthesize a
                # REAL gaussian-splat world from the image — every pixel
                # above the horizon band becomes a 3D gaussian at its
                # measured depth (our terrain owns the floor). No models,
                # pure numpy; renders through the existing splat pipeline.
                job["stage"] = "lifting to gaussian splats"
                sw, sh = 896, 448
                pano_s = np.asarray(Image.fromarray(arr.astype(np.uint8))
                                    .resize((sw, sh)), dtype=np.float32) / 255.0
                dm_s = np.asarray(Image.fromarray((dm * 255).astype(np.uint8))
                                  .resize((sw, sh)), dtype=np.float32) / 255.0
                us, vs = np.meshgrid((np.arange(sw) + 0.5) / sw,
                                     (np.arange(sh) + 0.5) / sh)
                lon = (us - 0.5) * 2.0 * np.pi
                lat = (0.5 - vs) * np.pi
                # lift ONLY near/mid scenery (disparity >= 0.2 ≈ within
                # ~225m) — sky and far haze stay on the background pano;
                # lifting them wrapped the camera in an opaque white shell
                # METRIC CALIBRATION (research: THE 'being there' fix — DPT
                # is relative disparity, so without this the scene has no
                # true scale). Assume the pano camera stands 1.6m above a
                # flat floor: a ground-band pixel at latitude L has true
                # range 1.6/sin(-L). Fit r = k/d on that band (median) so
                # the WHOLE lift shares one metric scale.
                lat_f = lat.ravel()
                d_f = dm_s.ravel()
                gb = (lat_f < np.radians(-25.0)) & (d_f > 0.05)
                if int(gb.sum()) > 500:
                    k = float(np.median((1.6 / np.sin(-lat_f[gb])) * d_f[gb]))
                    k = float(np.clip(k, 6.0, 120.0))
                else:
                    k = 45.0
                # THE WALL FIX (2026-08-04 — research verdict, verbatim:
                # "the 45m inner radius. Delete it. That single number is
                # what makes it a wall."). Standing scenery off at 55m is
                # exactly why the photo read as a billboard in front of the
                # player instead of a place around them. Two changes:
                #  1. NO minimum radius — near scenery comes all the way in.
                #  2. GROUND SUBSTITUTION below the horizon: predicted depth
                #     is DISCARDED and replaced with the exact plane
                #     solution r = h / sin(-lat), h = 1.6m eye height (the
                #     same math three.js GroundedSkybox uses). A relative
                #     depth model can never hold a floor flat; geometry can.
                # Result: ONE CONTINUOUS SHEET from underfoot to horizon —
                # the seam only existed because we had a shell with a hole.
                r_depth = k / np.maximum(d_f, 0.14)
                lat_g2 = np.minimum(lat_f, np.radians(-2.5))
                r_ground = 1.6 / np.maximum(np.sin(-lat_g2), 1e-3)
                below = lat_f < np.radians(-2.5)
                rr_all = np.where(below, np.minimum(r_ground, 400.0), r_depth)
                keep = (d_f >= 0.10) & (lat_f < np.radians(58.0))  # sky stays on the pano
                rr = np.clip(rr_all, 0.7, 400.0)[keep]
                # depth-edge shrink: splats straddling discontinuities smear
                # the moment the player translates — shrink them hard
                gy2, gx2 = np.gradient(np.log(np.maximum(dm_s, 0.05)))
                shrink = (1.0 / (1.0 + 10.0 * np.hypot(gx2, gy2))).ravel()[keep]
                lonk, latk = lon.ravel()[keep], lat.ravel()[keep]
                n = int(rr.size)
                # 17 floats/vertex: xyz + normals + f_dc + opacity + 3 scale
                # + 4 rot — writing 18 once misaligned every vertex (giant
                # garbage blobs); the header's property count is the law
                d18 = np.zeros((n, 17), dtype="<f4")
                d18[:, 0] = np.cos(latk) * np.sin(lonk) * rr
                d18[:, 1] = np.sin(latk) * rr + 1.6
                d18[:, 2] = -np.cos(latk) * np.cos(lonk) * rr
                d18[:, 6:9] = (pano_s.reshape(-1, 3)[keep] - 0.5) / 0.28209479177
                d18[:, 9] = 6.0                          # ~opaque after sigmoid
                d18[:, 10:13] = np.log(np.maximum(
                    rr * (2.0 * np.pi / sw) * 1.15 * shrink, 1e-3))[:, None]
                d18[:, 13] = 1.0                          # identity rotation
                sp_out = pdir / f"{slug}_splat.ply"
                hdr = ("ply\nformat binary_little_endian 1.0\n"
                       f"element vertex {n}\n"
                       + "".join(f"property float {p}\n" for p in
                                 ("x", "y", "z", "nx", "ny", "nz",
                                  "f_dc_0", "f_dc_1", "f_dc_2", "opacity",
                                  "scale_0", "scale_1", "scale_2",
                                  "rot_0", "rot_1", "rot_2", "rot_3"))
                       + "end_header\n")
                with open(sp_out, "wb") as fh:
                    fh.write(hdr.encode("ascii"))
                    d18.tofile(fh)
                print(f"[pano] splat lift: {n} gaussians -> {sp_out.name}", flush=True)
                # GROUND PROJECTION (the user-named gap: 'you don't make it
                # the ground'): reproject the pano's below-horizon pixels
                # onto the y=0 floor (camera 1.6m) — the sand you walk on IS
                # the photo's sand, continuous into the horizon.
                job["stage"] = "projecting ground"
                # r2 CRISPNESS (2026-08-04): 1024px over 300m = 30cm/px mush
                # underfoot. 2048px over 240m = 12cm/px, BILINEAR sampled +
                # unsharp — the far field belongs to the splats/pano anyway.
                G, half = 2048, 120.0
                xs2 = np.linspace(-half, half, G)
                gx3, gz3 = np.meshgrid(xs2, xs2)
                dist3 = np.hypot(gx3, gz3)
                lat_g = -np.arctan2(1.6, np.maximum(dist3, 0.35))
                lon_g = np.arctan2(gx3, -gz3)
                Hp, Wp = arr.shape[0], arr.shape[1]
                uf = (lon_g / (2 * np.pi) + 0.5) * (Wp - 1)
                vf = (0.5 - lat_g / np.pi) * (Hp - 1)
                x0 = np.clip(np.floor(uf).astype(int), 0, Wp - 2)
                y0 = np.clip(np.floor(vf).astype(int), 0, Hp - 2)
                fx3 = np.clip(uf - x0, 0, 1)[..., None]
                fy3 = np.clip(vf - y0, 0, 1)[..., None]
                ground = (arr[y0, x0] * (1 - fx3) * (1 - fy3)
                          + arr[y0, x0 + 1] * fx3 * (1 - fy3)
                          + arr[y0 + 1, x0] * (1 - fx3) * fy3
                          + arr[y0 + 1, x0 + 1] * fx3 * fy3)
                # PLAYABILITY LIFT: dark source photos (dusk forest) bake a
                # near-black floor — gamma-normalize so mean luminance lands
                # ~0.34 while keeping the photo's identity
                gl = ground.mean() / 255.0
                if gl < 0.30:
                    gamma = np.log(0.34) / np.log(max(gl, 0.02))
                    ground = np.power(ground / 255.0, gamma) * 255.0
                from PIL import ImageFilter
                # RING FIX (2026-08-04 playtest): pure reprojection fans the
                # floor into concentric rings — a photo has almost no pixels
                # for the ground BENEATH the camera (it never sees there), so
                # each distance ring samples one image row. Standard fix:
                # the projection keeps large-scale colour + lighting (blurred),
                # and a TILED CROP of the photo's real visible ground supplies
                # the high-frequency grain. Rings vanish, material is honest.
                gimg = Image.fromarray(ground.astype(np.uint8))
                low = np.asarray(gimg.filter(ImageFilter.GaussianBlur(14)),
                                 dtype=np.float32)
                # crop the photo's own near-ground band (bottom centre)
                cw = max(64, min(iw, ih) // 3)
                cx1 = max(0, iw // 2 - cw // 2)
                cy1 = max(0, ih - int(ih * 0.30) - cw // 2)
                patch = np.asarray(im.crop((cx1, cy1, cx1 + cw, cy1 + cw))
                                   .resize((512, 512), Image.LANCZOS),
                                   dtype=np.float32)
                # mirror-tile so edges meet, then normalise to a detail mask
                tile = np.concatenate([patch, patch[:, ::-1]], axis=1)
                tile = np.concatenate([tile, tile[::-1]], axis=0)   # 1024^2
                reps = int(np.ceil(G / tile.shape[0]))
                det = np.tile(tile, (reps, reps, 1))[:G, :G]
                det = det / np.maximum(det.mean(axis=(0, 1), keepdims=True), 1e-3)
                final = np.clip(low * (0.62 + 0.38 * det), 0, 255)
                Image.fromarray(final.astype(np.uint8)) \
                    .filter(ImageFilter.UnsharpMask(radius=2, percent=70, threshold=2)) \
                    .save(pdir / f"{slug}_ground.jpg", quality=92)
            except Exception as e:  # noqa: BLE001 — dome falls back to flat pano
                print(f"[pano] depth lift skipped: {e}", flush=True)
            job["status"] = "complete"
            job["stage"] = "done"
            job["pano"] = f"assets/panos/{out.name}"
        except Exception as e:  # noqa: BLE001
            job["status"] = "failed"
            job["error"] = str(e)[:300]

    threading.Thread(target=_pano, daemon=True).start()
    return {"ok": True, "job_id": job_id}


@router.get("/api/game/splat_jobs/{job_id}")
def get_splat_job(job_id: int):
    job = _splat_jobs.get(job_id)
    if not job:
        raise HTTPException(404, "no such splat job")
    return {"ok": True, "job": job}


@router.get("/api/game/health")
def game_health():
    """Game mode works without a GPU. Report what's available."""
    from app.game_export import library as lib
    kinds = []
    try:
        import json as _json
        kinds = list(_json.loads(lib.LIBRARY_JSON.read_text(encoding="utf-8")).keys())
    except Exception:
        pass
    ollama = False
    try:
        from app.orchestrator.llm import OllamaClient
        ollama = OllamaClient().is_alive()
    except Exception:
        pass
    gpu_name = None
    try:
        from app.game_export.generate import gpu_available
        if gpu_available():
            import torch
            gpu_name = torch.cuda.get_device_name(0)
    except Exception:
        pass
    return {"ok": True, "gpu_free": True, "gpu": gpu_name, "ollama": ollama,
            "library_kinds": kinds}
