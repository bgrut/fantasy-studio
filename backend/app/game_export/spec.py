"""GameSpec — the schema-validated contract between "what the user asked for"
(short prompt or long PRD) and the deterministic game emitters.

Everything is defaulted: a bare `GameSpec()` is already a playable
walk-around-world game. The Ollama extractor (Phase 26.5) only OVERRIDES
fields it can justify from the text — never invents required structure — so a
weak extraction degrades to a working default game, not a broken one.
"""
from __future__ import annotations

import math
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class PlayerSpec(BaseModel):
    """The controllable character."""
    asset: str = ""                      # path to animated .glb (baked anim set)
    name: str = "player"
    height_m: float = Field(1.75, gt=0.2, le=10.0)
    walk_speed: float = Field(2.0, gt=0.0, le=50.0)    # m/s
    run_speed: float = Field(5.0, gt=0.0, le=80.0)
    turn_speed: float = Field(10.0, gt=0.0, le=40.0)   # rad/s smoothing
    jump: bool = False                   # off until foot-plant/land anims exist
    yaw_offset_deg: float = 0.0          # asset facing correction (glTF axes vary)
    attack: Literal["none", "melee", "ranged"] = "none"   # combat verb (Phase 36)
    hp: int = Field(5, ge=1, le=20)
    mode: Literal["walk", "drive", "fly", "swim"] = "walk"  # drive/fly/swim per species
    # BUOYANT (2026-09-03): swim mode was written for whales, sharks and
    # subs — it spawns you MID-WATER and clamps you BELOW the surface. A
    # sailboat given that treatment starts on the seabed looking up through
    # seven metres of ocean, which is exactly how the first sailing game
    # shipped. A surface vessel rides the waterline instead: it spawns on it
    # and cannot dive.
    buoyant: bool = False
    vfx: Optional[str] = None            # Ability VFX element (water/fire/frost/…) — theme-inferred
    car_params: Optional[dict] = None    # 2026-08-04: parametric car built in code (crisp panels)
    # 2026-10-06: a rider on a board: drive physics, the hero upright on a
    # snowboard / skis / skateboard / surfboard / sled the runtime draws
    ride: Optional[str] = None
    # 2026-12-17: who sits the mount. "A wizard rides a horse" is played as the horse (the mount rule) with the
    # wizard in the saddle: the rider's name and rigged model, seated by the runtime
    rider: Optional[str] = None
    # 2026-12-31: the word that was said, when somebody else on the shelf plays the part (a zookeeper by the ranger).
    # name stays the model's, which the rules read; this is what the hero is called when clicked
    called: Optional[str] = None
    rider_asset: Optional[str] = None
    # A COLOUR OF ITS OWN (2026-12-30): set by an edit ("paint the fence red"). tint is '#rrggbb', tint_name the word
    # that was said, tint_part what takes it: None (all of it), "grey" (its metal: armour, steel) or "glow" (flames)
    tint: Optional[str] = None
    tint_name: Optional[str] = None
    tint_part: Optional[str] = None
    # (2026-12-31) the part of the body a garment covers, as two fractions of the figure's height from the feet:
    # overalls [0, 0.74], a coat [0.4, 0.88], trousers [0.04, 0.52]. None: the whole figure.
    tint_band: Optional[List[float]] = None
    # (2027-01-01) what the hero wears or carries besides their clothes, built by the runtime on the hero's own
    # bones: [{"kind": "tricorn"|"strawhat"|"fedora"|"hat"|"cloak"|"shield"|"staff", "color": "#rrggbb",
    # "name": the words that were said, "worn": True when the model already has it and nothing is added}]
    gear: List[dict] = Field(default_factory=list)
    anims: dict = Field(default_factory=lambda: {
        "idle": "idle", "walk": "walk", "run": "run"})  # state -> glTF clip name


class CameraSpec(BaseModel):
    mode: Literal["third_person", "first_person", "orbit"] = "third_person"
    distance_m: float = Field(4.5, gt=0.5, le=50.0)
    height_m: float = Field(2.0, ge=0.0, le=20.0)
    fov_deg: float = Field(50.0, gt=20.0, le=110.0)


class ScatterSpec(BaseModel):
    """Instanced props scattered over the world (trees, rocks, lamps...)."""
    asset: str                            # .glb path
    count: int = Field(12, ge=1, le=500)
    min_dist_m: float = Field(4.0, ge=0.0)      # keep-out radius around spawn
    scale_jitter: float = Field(0.25, ge=0.0, le=1.0)
    # BASE SCALE (2026-09-04): asset kits are authored at their own unit
    # scale — a Kenney tree is 1.43 units tall, which planted at our implicit
    # scale of 1.0 is a shrub. The recipe knows how big the thing is meant to
    # be in metres; scale_jitter varies around this rather than around 1.
    scale: float = Field(1.0, gt=0.0, le=40.0)
    collide: bool = True


class PlacedItemSpec(BaseModel):
    """Phase 42 Inspector: an object placed at EXPLICIT world coordinates
    (click-to-place). `kind` is either a built-in procedural prop the runtime
    draws instantly (book/sign/chest/building/rock/beacon/campfire) or any
    noun — resolved through the same casting ladder as entities."""
    kind: str = "book"
    name: str = ""                        # display label ("hint book")
    asset: str = ""                       # resolved GLB for non-procedural kinds
    x: float = 0.0
    z: float = 0.0
    yaw_deg: float = 0.0
    height_m: float = Field(0.0, ge=0.0, le=60.0)   # 0 = kind default
    interact: Optional[str] = None        # press E near it -> this text (hints/lore)
    collide: bool = True
    # RULE CHIPS (Phase 44): every rule here is HONORED by the runtime —
    # safe_zone (hostiles fear it), blocks_enemies (NPCs can't pass),
    # hurts_touch (damages the player standing in it). Never decorative.
    rules: List[str] = Field(default_factory=list)
    # (2026-12-30) a rule the user turned OFF by its chip: the build's default rules do not give it back
    rules_off: List[str] = Field(default_factory=list)
    # A COLOUR OF ITS OWN (2026-12-30): set by an edit ("paint the fence red"). tint is '#rrggbb', tint_name the word
    # that was said, tint_part what takes it: None (all of it), "grey" (its metal: armour, steel) or "glow" (flames)
    tint: Optional[str] = None
    tint_name: Optional[str] = None
    tint_part: Optional[str] = None


class WorldSpec(BaseModel):
    name: str = "park"
    size_m: float = Field(120.0, gt=10.0, le=2000.0)   # square ground extent
    ground_color: List[float] = Field(default_factory=lambda: [0.35, 0.52, 0.28])
    sky: Literal["day", "sunset", "night", "overcast", "mars", "space", "dusk"] = "day"
    weather: Literal["none", "rain", "snow"] = "none"     # Phase 33 dynamics
    wind: float = Field(0.5, ge=0.0, le=1.0)              # prop sway strength
    grass: bool = True                                    # off for cities/snow
    grass_user: Optional[bool] = None                     # (2026-12-30) set by an edit ("remove the grass"): beats every rule that decides grass
    fog: bool = True
    fog_density: Optional[float] = Field(None, ge=0.0, le=1.0)  # 0.5=default, 0.9=thick mist
    water_level: Optional[float] = None   # ocean/lake worlds: water plane height (m)
    splat: Optional[str] = None    # Tier-1 Gaussian-splat world: dist-relative .ply/.splat URL
    splat_fit: Optional[dict] = None  # 137.2 auto-fit: {rotation, scale, position} from bounds
    hdri: Optional[str] = None     # Arc B: dist-relative CC0 HDRI for image-based lighting
    pano: Optional[str] = None     # Phase 140: user scene image -> 360 panorama world backdrop
    pano_depth: Optional[str] = None  # Phase 140B: depth map -> parallax dome displacement
    pano_ground: Optional[str] = None  # Phase 140D: pano floor reprojected as the ground texture
    health_packs: int = Field(0, ge=0, le=12)   # heart pickups scattered on the ground
    # PLATFORMS (2026-09-27): a side-scroller that asks for ledges gets floating
    # islands along its lane, each within a jump of the last, pickups on top
    platforms: bool = False
    # WORLD ARCHETYPE (2026-08-30): the LANDFORM, chosen before regions and
    # before the path corridor. Palette changed a world's colour and
    # silhouette packs changed its shapes, but every world was still the same
    # gently-rolling playfield ringed by mountains — the sameness that survived
    # both. This is the structural axis.
    archetype: Literal["plain", "canyon", "mesa", "dunes", "basin",
                       "peaks", "archipelago", "volcano", "cave"] = "plain"
    placed_items: List[PlacedItemSpec] = Field(default_factory=list)  # Inspector placements
    palette: Optional[PaletteSpec] = None   # film-grade color script
    flora: Optional[str] = None    # prompt's tree word: silhouettes obey it
    scatter: List[ScatterSpec] = Field(default_factory=list)
    level: Optional[dict] = None    # Phase 32 LevelPlan (terrain/path/goal), injected by the exporter

    @field_validator("ground_color")
    @classmethod
    def _rgb3(cls, v):
        if len(v) != 3 or not all(0.0 <= c <= 1.0 for c in v):
            raise ValueError("ground_color must be 3 floats in [0,1]")
        return v


class PaletteSpec(BaseModel):
    """A FILM-GRADE COLOR SCRIPT (2026-08-25). What separates a world with
    identity from a preset is palette commitment: two to four hues that sky,
    fog, sun and accents all obey. Every reference frame worth chasing — the
    neon night racer, the violet festival, the peach low-poly sunset — is a
    lighting decision, not a geometry one. All fields optional; whatever is
    absent falls back to the sky preset, and the runtime seed-jitters the
    result so even two builds of one prompt light differently."""
    sky: Optional[str] = None            # '#rrggbb'
    fog: Optional[str] = None
    sun_color: Optional[str] = None
    accent: Optional[str] = None         # mission color: beacon, ring, glow
    sun_azimuth_deg: Optional[float] = Field(None, ge=0, le=360)
    sun_elevation_deg: Optional[float] = Field(None, ge=4, le=88)
    sun_intensity: Optional[float] = Field(None, ge=0.2, le=4.5)
    ambient: Optional[float] = Field(None, ge=0.1, le=1.0)
    exposure: Optional[float] = Field(None, ge=0.4, le=1.3)


class EntitySpec(BaseModel):
    """Non-player entity. hostile = chases and attacks the player (combat)."""
    asset: str = ""                       # resolved from the asset library by name
    name: str = "entity"
    # guard (2026-08-05, the heist kit): patrols a beat and only attacks when
    # it SEES you — vision cone + alert meter, crouch to sneak past. This is
    # what makes burglar/heist games real games instead of chase games.
    # guide (2026-08-05): a Pokémon-style mentor who HAILS you and speaks the
    # current objective in character, so a game explains itself through a
    # person instead of a HUD line nobody reads.
    # escort (2026-08-25): walks from the spawn to the goal on its own legs,
    # waits when the player falls behind, and can be killed — the most common
    # mission shape in open-world games: protect someone who moves.
    behavior: Literal["static", "wander", "follow", "hostile", "vehicle",
                      "flee", "guard", "guide", "escort", "suspect", "customer", "herd"] = "wander"
    # customer (2026-10-06): a service game's patron. Walks in, queues at the
    # counter with an order over their head, waits as long as their patience
    # lasts, and leaves happy (to a table) or not (out of the door).
    # suspect (2026-09-29): a mystery's person of interest. Stands where the
    # scene put them, answers when questioned (E), and can be named (Y).
    # role: who a person IS in the story ("the butler"), shown over their head
    # and in their testimony; the name stays the body that plays them.
    role: Optional[str] = None
    # spectral (2026-09-16): drawn as a ghost, whatever mesh plays it; hovers, flickers, slow
    spectral: bool = False
    # afraid (2027-01-02): one who goes about their day until a foe comes near, then runs from it. Not quarry:
    # the hero does not hunt them and they do not count toward a goal
    afraid: bool = False
    count: int = Field(1, ge=1, le=64)
    speed: float = Field(1.5, ge=0.0, le=40.0)
    height_m: float = Field(1.0, gt=0.1, le=10.0)
    hp: int = Field(3, ge=1, le=50)       # hostile only
    # (2026-12-30) where it was added, when an edit added it at a clicked spot: [x, z]
    at: Optional[List[float]] = None
    # A COLOUR OF ITS OWN (2026-12-30): set by an edit ("paint the fence red"). tint is '#rrggbb', tint_name the word
    # that was said, tint_part what takes it: None (all of it), "grey" (its metal: armour, steel) or "glow" (flames)
    tint: Optional[str] = None
    tint_name: Optional[str] = None
    tint_part: Optional[str] = None


class ObjectiveSpec(BaseModel):
    """A MISSION STEP. Objectives are an ordered sequence (quest log):
    collect N -> defeat N -> reach the beacon. Genres compose from these.
    Phase 61 genre verbs: eliminate = battle royale (defeat ALL rivals while a
    shrinking storm zone hurts anyone outside it); score = sports (drive the
    ball into the goal N times). defend (2026-09-27) = tower defence: hold the
    keep named by `label` through `count` WAVES that walk the road to it,
    raising towers with the gold their kills pay. accuse (2026-09-29) = a
    mystery's last step: name `label` (the killer) among the suspects, after
    the clues of the collect step before it."""
    kind: Literal["collect", "defeat", "reach", "race", "survive",
                  "eliminate", "score", "hunt", "capture", "escort",
                  "defend", "accuse", "serve", "repair", "ride", "herd"] = "collect"   # herd (2026-10-26): drive N animals into the pen   # ride (2026-10-22): catch N waves on a board
    # repair (2026-10-06): `count` broken things (`label`: "broken panels",
    # "generators") stand about the level; hold E at one until it comes back.
    # serve (2026-10-06): a service game. `count` orders filled for the
    # customers at the counter, each brewed at its station first.
    label: str = "stars"
    count: int = Field(5, ge=1, le=600)   # survive: SECONDS to hold out (waves escalate)
    asset: Optional[str] = None   # collect steps: generated mesh spawned instead of the orb
    # (2026-12-15) collect steps: how big the pickup is across, when its model was measured (library_sizes.json):
    # a lemon is not the size of a bucket. None keeps the runtime's 0.55 m
    size_m: Optional[float] = None


class EventSpec(BaseModel):
    """A STORY BEAT: when <condition>, do <reactions>. This is the verb that
    turns the objective checklist into a narrative — ambushes, alarms,
    deadlines, reversals — without any new mission types. Conditions and
    actions are tiny string grammars parsed by the runtime dispatcher, so
    the LLM can only compose primitives the engine actually has:
      when:  collected>=N | kills>=N | time>N | hp<=N | alert
      then:  popup:TEXT | spawn:NAME xN | alertguards |
             timer:SECONDS:LABEL:lose|win | win:TEXT | lose:TEXT
    Each event fires once."""
    when: str = ""
    then: List[str] = Field(default_factory=list)


class GameSpec(BaseModel):
    title: str = "Fantasy Studio Game"
    player: PlayerSpec = Field(default_factory=PlayerSpec)
    camera: CameraSpec = Field(default_factory=CameraSpec)
    world: WorldSpec = Field(default_factory=WorldSpec)
    entities: List[EntitySpec] = Field(default_factory=list)
    objectives: List[ObjectiveSpec] = Field(default_factory=list)
    events: List[EventSpec] = Field(default_factory=list)   # story beats
    # CAMPAIGN SCOPE (2026-08-25): levels of one project share one hero. The
    # exported hub already gets this from its URL layout; in the STUDIO a
    # project level opens as an ordinary job URL, so the runtime needs the
    # project identity IN the spec or progression silently resets while the
    # creator iterates — which is exactly when they are testing the campaign.
    project_tag: Optional[str] = None
    reward: Optional[str] = None          # "winner gets a banana" → shown on the win screen
    intro: Optional[str] = None           # narrative layer: 1-2 line quest intro (START screen)
    win_text: Optional[str] = None        # narrative layer: victory line (win screen)
    # the story (story.py, 2026-10-12): narrator, chapter, tagline, prologue
    # lines, first_move, one beat per objective, epilogue
    story: Optional[dict] = None
    # STYLE PRESET (Phase 44): USER-SELECTED, never LLM-guessed — one global
    # render/post pack applied coherently to the whole game
    # GENRE (2026-09-07): which RUNTIME renders this spec. "adventure" is the
    # world you walk through; "factory" is the world you build in. They share
    # the export pipeline, the asset library and the verification gate — the
    # game is the only thing that differs.
    genre: Literal["adventure", "factory"] = "adventure"
    # THE WORDS (2026-09-10): a factory prompt's nouns over the same dynamics.
    # Optional; the runtime swaps whole words on screen and nothing in the
    # simulation knows. Keys: resource, deposit, ores (three), refined,
    # combined, product, currency, extractor, refiner, combiner, assembler,
    # outlet, carrier. Any subset is fine; missing words keep the default.
    theme: Optional[dict] = None
    # THE SENTENCE THAT MADE IT (2026-09-10): shown on the reveal, so the first
    # thing a player reads is the prompt itself
    prompt: Optional[str] = None
    # A CITY (2026-09-29): the factory's worldlet built as a town instead of a
    # production line. {"target": population to reach, "noun": "city"|"town"|
    # "village"}. None keeps the factory.
    city: Optional[dict] = None
    worlds: Optional[list] = None            # a demo that ships several worlds lists them here
    style: Literal["default", "cartoon", "sketch", "anime", "horror", "pixel",
                   "lowpoly", "illustrated", "dunescape", "watercolor",
                   "claymation", "noir", "storybook", "kawaii", "comic",
                   "papercraft", "synthwave"] = "default"
    # VIEW PRESET (Phase 45): 3d = classic third person; topdown = orthographic
    # 2D-Zelda camera; side = orthographic side-scroller (gameplay projected to
    # the z=0 plane). User-selected, like style.
    view: Literal["3d", "topdown", "side"] = "3d"
    seed: int = 7                         # deterministic scatter placement
    # LOCKED LAYERS (pivot Move 1): sections the user has approved — edits
    # carry them forward verbatim, the LLM can never re-roll them. Entries:
    # "player" | "world" | "objectives" | "entities" | "entities:<name>".
    locked: List[str] = Field(default_factory=list)
    # QUALITY PACK (pivot Move 5): a named grade the whole game wears —
    # exposure/fog/light tuned as one coherent look. User-selected, never
    # LLM-guessed (same contract as style/view).
    grade: Literal["none", "cinematic", "noir", "golden", "retro"] = "none"

    def runtime_json(self) -> dict:
        """The subset injected into the JS runtime as __GAME_SPEC__ (asset
        paths rewritten to dist-relative by the exporter, not here)."""
        return self.model_dump()


# NEAR-MISS NORMALIZATION (2026-07-07): the LLM says "sunrise" and the enum
# says sunset — rejecting the whole spec over an obvious synonym silently
# degraded races to keyword fallback. Map the synonyms, don't fail on them.
_SKY_ALIASES = {"sunrise": "sunset", "dawn": "sunset", "evening": "sunset",
                "golden hour": "sunset", "morning": "day", "noon": "day",
                "midnight": "night", "dark": "night", "starry": "night",
                "starry night": "night", "night sky": "night", "stars": "night",
                "moonlit": "night", "moonlight": "night",
                "cloudy": "overcast", "stormy": "overcast", "foggy": "overcast",
                "twilight": "dusk", "moon": "space", "alien": "mars"}
_WEATHER_ALIASES = {"blizzard": "snow", "snowy": "snow", "snowing": "snow",
                    "rainy": "rain", "raining": "rain", "drizzle": "rain",
                    "storm": "rain", "clear": "none", "sunny": "none",
                    "windy": "none", "fog": "none"}
_BEHAVIOR_ALIASES = {"rival": "vehicle", "racer": "vehicle", "race": "vehicle",
                     "pet": "follow", "companion": "follow", "ally": "follow",
                     "friendly": "wander", "roam": "wander", "neutral": "wander",
                     "enemy": "hostile", "monster": "hostile", "attack": "hostile",
                     "aggressive": "hostile", "idle": "static",
                     "patrol": "guard", "sentry": "guard", "watchman": "guard",
                     "mentor": "guide", "guide": "guide", "professor": "guide",
                     "elder": "guide", "trainer": "guide", "narrator": "guide",
                     "handler": "guide", "informant": "guide", "fence": "guide",
                     "security": "guard", "cop": "guard", "police": "guard",
                     "prop": "static", "object": "static"}
_KIND_ALIASES = {"find": "collect", "gather": "collect", "pick": "collect",
                 "steal": "collect", "rob": "collect", "loot": "collect",
                 "burgle": "collect", "swipe": "collect", "grab": "collect",
                 "kill": "defeat", "destroy": "defeat", "fight": "defeat",
                 "escape": "reach", "goto": "reach", "arrive": "reach",
                 "explore": "reach", "win": "race", "hold": "survive",
                 "endure": "survive"}


def spec_from_dict(data: dict) -> GameSpec:
    """Validate an extractor/user dict into a GameSpec, normalizing near-miss
    enum values first. Raises ValueError with a readable message; callers fall
    back to defaults rather than emitting a broken game."""
    try:
        w = data.get("world")
        if isinstance(w, dict):
            s = str(w.get("sky", "")).lower().strip()
            _VALID_SKY = {"day", "sunset", "night", "overcast", "mars", "space", "dusk"}
            if s in _SKY_ALIASES:
                w["sky"] = _SKY_ALIASES[s]
            elif s and s not in _VALID_SKY:
                # multiword / creative values ("deep starry night") — take the
                # first token that maps to something real
                for tok in s.split():
                    if tok in _VALID_SKY:
                        w["sky"] = tok
                        break
                    if tok in _SKY_ALIASES:
                        w["sky"] = _SKY_ALIASES[tok]
                        break
            we = str(w.get("weather", "")).lower().strip()
            if we in _WEATHER_ALIASES:
                w["weather"] = _WEATHER_ALIASES[we]
        for e in (data.get("entities") or []):
            if isinstance(e, dict):
                b = str(e.get("behavior", "")).lower().strip()
                if b in _BEHAVIOR_ALIASES:
                    e["behavior"] = _BEHAVIOR_ALIASES[b]
        for o in (data.get("objectives") or []):
            if isinstance(o, dict):
                k = str(o.get("kind", "")).lower().strip()
                if k in _KIND_ALIASES:
                    o["kind"] = _KIND_ALIASES[k]
    except Exception:
        pass                                # normalization is best-effort
    try:
        st = str(data.get("style", "")).lower().strip()
        _STYLE_ALIASES = {"low-poly": "lowpoly", "low poly": "lowpoly",
                          "flat": "lowpoly", "toon": "cartoon",
                          "cel": "cartoon", "cel-shaded": "cartoon",
                          "pixel art": "pixel", "retro": "pixel",
                          "8-bit": "pixel", "8bit": "pixel",
                          "scary": "horror", "spooky": "horror",
                          "photoreal": "default", "realistic": "default"}
        if st in _STYLE_ALIASES:
            data["style"] = _STYLE_ALIASES[st]
        vw = str(data.get("view", "")).lower().strip()
        _VIEW_ALIASES = {"top-down": "topdown", "top down": "topdown",
                         "overhead": "topdown", "bird's eye": "topdown",
                         "2d": "topdown", "isometric": "topdown",
                         "side-scroller": "side", "sidescroller": "side",
                         "side scroller": "side", "platformer": "side",
                         "side view": "side", "third person": "3d",
                         "third_person": "3d", "first person": "3d"}
        if vw in _VIEW_ALIASES:
            data["view"] = _VIEW_ALIASES[vw]
    except Exception:
        pass
    # ONE BAD NUMBER LOST THE WHOLE GAME (2026-10-22). "a tiny ant explores a
    # giant kitchen" came back from the model with the ant, the kitchen, the
    # sugar cube and a spider, and a hero 0.05 m tall; the schema wants more
    # than 0.2, the extractor discarded the entire answer and the keyword
    # fallback built a man in a park. A value out of range is now clamped to
    # the nearest legal one and a value of the wrong kind falls back to its
    # field's default; only what cannot be repaired that way still raises.
    last = None
    for _ in range(12):
        try:
            return GameSpec.model_validate(data)
        except Exception as e:  # pydantic.ValidationError
            last = e
            if not _repair(data, e):
                break
    raise ValueError(f"invalid GameSpec: {last}") from last


def _repair(data: dict, err) -> bool:
    """Mend the fields a ValidationError names in place; False when none could be."""
    fixed = False
    for d in (getattr(err, "errors", lambda: [])() or []):
        loc, typ, ctx = list(d.get("loc") or ()), d.get("type", ""), d.get("ctx") or {}
        if not loc:
            continue
        parent, ok = data, True
        for k in loc[:-1]:
            try:
                parent = parent[k]
            except (KeyError, IndexError, TypeError):
                ok = False
                break
        if not ok or not isinstance(parent, (dict, list)):
            continue
        key = loc[-1]
        try:
            val = parent[key]
        except (KeyError, IndexError, TypeError):
            continue
        num = isinstance(val, (int, float)) and not isinstance(val, bool)
        if num and typ in ("greater_than", "greater_than_equal", "less_than", "less_than_equal"):
            b = float(next(iter(ctx.values())))
            if isinstance(val, int):
                nv = {"greater_than": math.floor(b) + 1, "greater_than_equal": math.ceil(b),
                      "less_than": math.ceil(b) - 1, "less_than_equal": math.floor(b)}[typ]
            else:
                eps = max(abs(b) * 1e-3, 1e-3)
                nv = {"greater_than": b + eps, "greater_than_equal": b,
                      "less_than": b - eps, "less_than_equal": b}[typ]
            parent[key] = nv
            fixed = True
        elif isinstance(parent, dict):
            parent.pop(key, None)          # the field's default stands in
            fixed = True
        elif isinstance(parent, list) and isinstance(key, int) and len(loc) >= 2:
            parent.pop(key)                # a list item that cannot be read at all
            return True                    # (later indices in this error list have shifted)
    return fixed
