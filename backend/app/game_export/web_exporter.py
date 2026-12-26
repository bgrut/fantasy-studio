"""three.js web-game emitter: GameSpec + asset files → self-contained dist/.

Deterministic assembly only — templates are hand-written under runtime/, the
spec is injected as JSON, asset files are copied in and paths rewritten to
dist-relative. No network at build OR run time (vendored three.js + Rapier).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from .spec import GameSpec

BACKEND_ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path(__file__).resolve().parent / "runtime"


def _splat_points(path: Path, max_pts: int = 120_000):
    """Sample gaussian centers from a .ply (3DGS) or .splat file as an [N,3]
    float array. Returns None for formats we can't parse (.ksplat)."""
    import numpy as np
    ext = path.suffix.lower()
    if ext == ".splat":
        # antimatter15 format: 32-byte stride, first 12 bytes = float32 xyz
        raw = np.fromfile(path, dtype=np.uint8).reshape(-1, 32)
        pts = raw[:, :12].copy().view(np.float32).reshape(-1, 3)
    elif ext == ".ply":
        with open(path, "rb") as f:
            header = b""
            while not header.endswith(b"end_header\n"):
                line = f.readline()
                if not line:
                    return None
                header += line
            txt = header.decode("ascii", errors="ignore")
            if "binary_little_endian" not in txt:
                return None
            import re as _re
            m = _re.search(r"element vertex (\d+)", txt)
            props = [ln.split()[-1] for ln in txt.splitlines()
                     if ln.startswith("property float")]
            if not m or "x" not in props:
                return None
            n = int(m.group(1))
            data = np.fromfile(f, dtype=np.float32, count=n * len(props))
        data = data.reshape(-1, len(props))
        ix = [props.index(a) for a in ("x", "y", "z")]
        pts = data[:, ix]
    else:
        return None
    if len(pts) > max_pts:
        pts = pts[:: max(1, len(pts) // max_pts)]
    return pts


def _splat_fit(path: Path) -> dict | None:
    """Rotation/scale/position that turns a raw splat into a walkable
    diorama: source-aware up-axis fix (sidecar <file>.meta.json written by
    imagine/train), robust 2-98 percentile bounds (ignores floater outliers),
    object-scale splats blown up to ~40m, bottom seated at ground level."""
    import json
    import math

    import numpy as np
    pts = _splat_points(path)
    if pts is None or len(pts) < 100:
        return None

    # up-axis is solved from GEOMETRY, not provenance (the provenance guess
    # put a shrine upside-down overhead): among the 4 X-axis orientations,
    # the correct one has its gaussian mass sitting LOW — floors, ground
    # planes and structure bases are the densest regions of any scene. Same
    # insight as the vehicle wheels-down solver.
    s2 = math.sqrt(0.5)
    cands = [
        (np.stack([pts[:, 0], pts[:, 1], pts[:, 2]], axis=1),
         [0.0, 0.0, 0.0, 1.0]),                       # identity
        (np.stack([pts[:, 0], pts[:, 2], -pts[:, 1]], axis=1),
         [-s2, 0.0, 0.0, s2]),                        # rotX -90 (z-up src)
        (np.stack([pts[:, 0], -pts[:, 2], pts[:, 1]], axis=1),
         [s2, 0.0, 0.0, s2]),                         # rotX +90
        (np.stack([pts[:, 0], -pts[:, 1], -pts[:, 2]], axis=1),
         [1.0, 0.0, 0.0, 0.0]),                       # rotX 180 (y-down src)
    ]
    best = None
    for cpts, quat in cands:
        p2 = np.percentile(cpts[:, 1], 2)
        p98 = np.percentile(cpts[:, 1], 98)
        if p98 - p2 <= 1e-6:
            continue
        cz_norm = float((cpts[:, 1].mean() - p2) / (p98 - p2))
        if best is None or cz_norm < best[0]:
            best = (cz_norm, cpts, quat)
    if best is None:
        return None
    _, pts, rot = best

    lo = np.percentile(pts, 2, axis=0)
    hi = np.percentile(pts, 98, axis=0)
    ext = float(max(hi - lo))
    if ext <= 1e-6:
        return None
    # object-scale gaussians (TRELLIS ~1 unit) become a large set piece
    # (~55m). Verified limit: stretching a ~100k-gaussian object to full
    # world size (110m+) turns to blur up close — splats can't add detail
    # under magnification. True world-scale splats come from the Tier 2
    # video-training route. Capture-scale scenes (>15m) are left 1:1.
    scale = round(min(55.0 / ext, 90.0), 3) if ext < 15.0 else 1.0
    cx = float((lo[0] + hi[0]) / 2) * scale
    cz = float((lo[2] + hi[2]) / 2) * scale
    py = -float(lo[1]) * scale - 0.4    # seat the 2%-bottom just below ground
    return {"rotation": rot, "scale": scale,
            "position": [round(-cx, 3), round(py, 3), round(-cz, 3)]}


def export_web_game(spec: GameSpec, out_dir: str | Path, verbose: bool = True) -> Path:
    """Emit the playable game into `out_dir` (created/overwritten). Returns the
    dist path. Raises on missing player asset — a game without a player is a
    build error, not a warning."""
    out = Path(out_dir)
    dist = out / "dist"
    assets = dist / "assets"
    if assets.exists():          # purge stale assets from prior exports
        shutil.rmtree(assets)
    assets.mkdir(parents=True, exist_ok=True)

    # A FACTORY SHIPS ITS OWN WEIGHT (2026-09-07). The adventure payload — the
    # PBR texture pack, character bakes, panoramas, HDRIs — is hundreds of MB
    # that the factory runtime never loads: it draws its own geometry with
    # flat materials. Copying it filled the disk mid-build, and even when it
    # fits it is dead weight in the download.
    _factory = (getattr(spec, "genre", "adventure") or "adventure") == "factory"

    # ── PBR texture pack (Phase 77): SDXL-generated seamless surfaces ───────
    tex_src = RUNTIME.parent.parent.parent / "assets" / "textures"
    # a factory carries only its own two small rock maps (the seam beds),
    # not the adventure's ground set
    if _factory and (tex_src / "factory").is_dir():
        _fdst = dist / "textures"
        _fdst.mkdir(parents=True, exist_ok=True)
        for f in sorted((tex_src / "factory").iterdir()):
            if f.is_file() and f.suffix.lower() in (".jpg", ".png"):
                shutil.copy2(f, _fdst / f.name)
    if tex_src.is_dir() and not _factory:
        tex_dst = dist / "textures"
        if tex_dst.exists():
            shutil.rmtree(tex_dst)
        # TOP-LEVEL FILES ONLY (2026-09-15). The runtime loads textures as
        # textures/<name>.jpg and <name>_n.jpg; the subfolders hold the SDXL
        # sources (a 36 MB EXR normal, a 32 MB height map) that nothing in a
        # build reads, and copying the tree whole made a 60 MB city a 144 MB
        # download.
        tex_dst.mkdir(parents=True, exist_ok=True)
        for f in sorted(tex_src.iterdir()):
            if f.is_file() and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                shutil.copy2(f, tex_dst / f.name)

    # SCANNED STONE AND DEADWOOD (2026-12-25): the mossed boulders, stumps and bough the runtime sets
    # beside the way in green country (Poly Haven scans, CC0, assets/scans). Not for a factory or a room
    _scan_src = RUNTIME.parent.parent.parent / "assets" / "scans"
    _lvl0 = (spec.world.level or {}) if getattr(spec.world, "level", None) else {}
    if _scan_src.is_dir() and not _factory and not _lvl0.get("interior"):
        _sdst = dist / "scans"
        _sdst.mkdir(parents=True, exist_ok=True)
        for f in sorted(_scan_src.iterdir()):
            if f.is_file() and f.suffix.lower() == ".glb":
                shutil.copy2(f, _sdst / f.name)

    # ── interior furniture props (Phase 95): rooms load props/<name>.glb ────
    lvl_d = (spec.world.level or {}) if getattr(spec.world, "level", None) else {}
    interior = lvl_d.get("interior")
    needed = set()
    if interior:
        needed |= {f[0] for f in interior.get("furniture", [])}
    if lvl_d.get("pois"):
        # POI clusters (moon plan 2.1) draw from a fixed prop set
        needed |= {"crate", "log", "stump", "barrel"}
    if lvl_d.get("enterable"):
        needed |= {f[0] for f in lvl_d["enterable"]["plan"].get("furniture", [])}
    for _e in lvl_d.get("enterables") or []:          # city heist: many venues
        needed |= {f[0] for f in _e["plan"].get("furniture", [])}
    # STRUCTURES, NOT JUST SCATTER (2026-09-05). Points of interest — ruins,
    # shrines, camps — were built from procedural grey BOXES, so the only
    # constructed thing in any world was six stone stubs in a ring. That is
    # why every world reads as bare terrain with decoration on it, and why
    # adding props changed the dressing without changing the place. These kit
    # pieces let a POI be an actual ruin, crypt cluster, village square or
    # crashed craft. Keep in step with STRUCT_KIT in the runtime — the runtime
    # falls back to stones for anything not shipped, so a mismatch degrades
    # rather than breaks.
    _STRUCT_KIT = {
        "grave":  ["gy_crypt-small", "gy_crypt-a", "gy_gravestone-cross",
                   "gy_gravestone-bevel", "gy_cross-wood", "gy_iron-fence-bar",
                   "gy_altar-stone"],
        "town":   ["tw_fountain-round", "tw_cart", "tw_banner-red",
                   "tw_fence", "tw_fence-curved"],
        "castle": ["ca_flag", "ca_rocks-large", "ca_siege-catapult", "ca_gate"],
        "camp":   ["sv_tent", "sv_campfire-pit", "sv_box-large", "sv_fence",
                   "sv_barrel"],
        "space":  ["sp_rock_crystalsLargeA", "sp_craft_speederA", "sp_barrels",
                   "sp_rock_largeA"],
    }
    _STYLE_STRUCT = {
        "noir": "grave", "storybook": "grave", "horror": "grave",
        "kawaii": "town", "watercolor": "town", "comic": "town",
        "cartoon": "town", "anime": "town",
        "claymation": "castle", "papercraft": "castle", "lowpoly": "castle",
        "dunescape": "camp", "illustrated": "camp",
        "synthwave": "space", "pixel": "town",
    }
    _kit = _STYLE_STRUCT.get(getattr(spec, "style", "default") or "default")
    if _kit:
        needed |= set(_STRUCT_KIT[_kit])
    if needed:
        props_src = RUNTIME.parent.parent.parent / "assets" / "props"
        props_dst = dist / "props"
        props_dst.mkdir(parents=True, exist_ok=True)
        for name in needed:
            src = props_src / f"{name}.glb"
            if src.exists():
                shutil.copy2(src, props_dst / src.name)

    # ── PEDESTRIANS (r4, 2026-07-30): city levels bundle the lightweight
    # walker (7.8MB bake of man_anim: decimated + 512px JPEG textures) so
    # the runtime can clone ambient sidewalk walkers. Baked once by
    # scripts/_bake_walker.py; silently skipped when absent.
    try:
        _lv = getattr(spec.world, "level", None) or {}
        if isinstance(_lv, dict) and _lv.get("osm"):
            # 2026-08-07: one walker meant one silhouette repeated ninety
            # times down a block — recolouring it only ever made a colour
            # wheel of the same person. Every walker_*.glb baked into the
            # library ships, and the runtime picks between them per
            # pedestrian. Each is ~1.4MB, so four cost less than the single
            # 7.8MB original did.
            _wlib = BACKEND_ROOT / "assets" / "library"
            _wnames = []
            for _wsrc in sorted(_wlib.glob("walker*.glb")):
                shutil.copy2(_wsrc, dist / "assets" / _wsrc.name)
                _wnames.append(_wsrc.name)
            # the runtime cannot list a directory over HTTP, so the manifest
            # is what tells it which variants are actually there
            # (2026-09-29) walker.glb is the base body in its underwear: it
            # ships as the fallback, but a crowd draws from the dressed ones
            if len(_wnames) > 1 and "walker.glb" in _wnames:
                _wnames.remove("walker.glb")
            # (2026-10-30) a crowd is passers-by: the courier's white cycling suit read as a
            # figure undressed, and the thug carries a bat through a night market. They ship
            # (a game may still use them), but the crowd draws from the everyday people
            _everyday = [w for w in _wnames if w not in ("walker_courier.glb", "walker_thug.glb")]
            if len(_everyday) >= 3:
                _wnames = _everyday
            if _wnames:
                (dist / "assets" / "walkers.json").write_text(
                    json.dumps(_wnames), encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

    # ── SCENE PANORAMA (Phase 140): bundle the user's image-derived 360
    # panorama — the runtime shows it as the world backdrop AND lights the
    # scene with it, so meshes match the dropped image
    if getattr(spec.world, "pano", None):
        pn_src = Path(spec.world.pano)
        if not pn_src.is_absolute():
            pn_src = BACKEND_ROOT / spec.world.pano
        if pn_src.exists():
            (dist / "pano").mkdir(parents=True, exist_ok=True)
            shutil.copy2(pn_src, dist / "pano" / pn_src.name)
            spec.world.pano = f"pano/{pn_src.name}"
            # Phase B: sibling depth map -> parallax dome (auto-detected)
            d_src = pn_src.with_name(pn_src.stem + "_d.png")
            if d_src.exists():
                shutil.copy2(d_src, dist / "pano" / d_src.name)
                spec.world.pano_depth = f"pano/{d_src.name}"
            # Phase C (the mint answer): a lifted SPLAT sibling beats the
            # dome — bundle it with an IDENTITY fit (it was synthesized in
            # world coordinates; the auto-fit solver must not touch it)
            # GROUND PROJECTION RETIRED (2026-08-05, verified 4 playtests):
            # an eye-level photo contains NO data about the floor beneath the
            # camera — the panorama's nadir is pure invention, so projecting
            # it down produced the radial 'funnel smear' the user reported
            # every single round. The photo owns the horizon and above; the
            # sharp caption-matched PBR ground owns underfoot, which is also
            # what real splat games do (near-field floor is real geometry).
            # Bake kept on disk for the future layered-inpaint approach.
            _USE_PANO_GROUND = False
            g_src = pn_src.with_name(pn_src.stem + "_ground.jpg")
            if _USE_PANO_GROUND and g_src.exists():
                shutil.copy2(g_src, dist / "pano" / g_src.name)
                spec.world.pano_ground = f"pano/{g_src.name}"
            s_src = pn_src.with_name(pn_src.stem + "_splat.ply")
            if s_src.exists() and not spec.world.splat:
                (dist / "splats").mkdir(parents=True, exist_ok=True)
                shutil.copy2(s_src, dist / "splats" / s_src.name)
                spec.world.splat = f"splats/{s_src.name}"
                spec.world.splat_fit = {"rotation": [0.0, 0.0, 0.0, 1.0],
                                        "scale": 1.0,
                                        "position": [0.0, 0.0, 0.0]}
        else:
            spec.world.pano = None

    # ── OWNERSHIP MANIFEST (best-in-class plan, 2026-07-28): every export
    # carries receipts — the full license chain proving the game is the
    # user's to sell. This is a product feature: no competitor can print it.
    # (2026-09-30) THE MANIFEST LISTS WHAT SHIPPED: the kits whose props are in
    # the folder, community characters with their authors, material the user
    # supplied, and the exact credit lines the licences ask for.
    _rows = [
        "| Game engine (the Fantasy Studio runtime, interface kit and shaders) | MIT, text below |",
        "| three.js (renderer) | MIT |",
        "| Physics (Rapier) | Apache-2.0 |",
        "| N8AO ambient occlusion | CC0 |",
        "| Fonts: Bricolage Grotesque, Instrument Sans, DM Mono, Cinzel, IM Fell English, Share Tech Mono, Bebas Neue, Bangers, Fredoka, Creepster, Russo One, Lora, Josefin Sans | SIL Open Font License 1.1 (licence files in vendor/fonts) |",
        "| Font: Special Elite | Apache License 2.0 (vendor/fonts/Apache-SpecialElite.txt) |",
        "| Fonts: Playfair Display, Fraunces, Space Grotesk, Syne, Unbounded, Abril Fatface, Pirata One, UnifrakturMaguntia, "
        "Rubik Mono One, Press Start 2P, VT323, Silkscreen, Caveat, Amatic SC, Righteous, Monoton, Cormorant, EB Garamond, "
        "Libre Baskerville, Archivo Black, Oswald, Anton, Big Shoulders Display, Chakra Petch, Orbitron, Audiowide, Comfortaa, "
        "Baloo 2, Patrick Hand, Kalam, Rye, Sancreek, Metamorphous, Uncial Antiqua, Almendra, Grenze Gotisch, Nosifer, "
        "Butcherman, Shrikhand (github.com/google/fonts) | SIL Open Font License 1.1 (licence files in vendor/fonts) |",
        "| Fonts: Crimson Pro, Young Serif, DM Serif Display, Bodoni Moda, Yeseva One, Gloock, Spectral, Limelight, Federant, "
        "Macondo, MedievalSharp, Eagle Lake, Cinzel Decorative, Eater, Jolly Lodger, Griffy, Gochi Hand, Reenie Beanie, "
        "Gloria Hallelujah, Shadows Into Light, Covered By Your Grace, Indie Flower, Sniglet, Bubblegum Sans, Grandstander, "
        "Exo 2, Michroma, Oxanium, Turret Road, Quantico, Teko, Saira, Barlow Condensed, League Gothic, Familjen Grotesk, "
        "Hanken Grotesk, Darker Grotesque, IBM Plex Mono, Courier Prime, Major Mono Display, Pixelify Sans "
        "(github.com/google/fonts) | SIL Open Font License 1.1 (licence files in vendor/fonts) |",
        "| Font: Permanent Marker | Apache License 2.0 (vendor/fonts/Apache-PermanentMarker.txt) |",
        "| PBR textures | Generated locally (Stable Diffusion XL); yours |",
        "| Ground scans: rock (rocky_trail), soil (forest_ground_04), forest floor (forest_leaves_04), sand (sand_01), grass (leafy_grass), cliff (rock_face_03), sandstone (cliff_side), masonry (stone_wall) | Poly Haven, CC0 |",
        "| Characters and 3D assets | Generated locally (SDXL, Microsoft TRELLIS.2 or TripoSR, all permissive); yours |",
        "| Character motion | CMU Graphics Lab Motion Capture Database (free for commercial products; credit below) |",
        "| Character motion (standing, locomotion) | 100STYLE dataset, CC BY 4.0 (credit below) |",
    ]
    _credits = ["The motion data used in this product was obtained from mocap.cs.cmu.edu. "
                "The database was created with funding from NSF EIA-0196217.",
                "Motion from the 100STYLE dataset by Ian Mason, Sebastian Starke and Taku Komura "
                "(https://www.ianxmason.com/100style/, doi:10.5281/zenodo.8127870), licensed under "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Retargeted to these "
                "characters and trimmed."]
    try:
        _kits = {"k_": "Kenney Nature Kit", "sp_": "Kenney Space Kit", "tw_": "Kenney Fantasy Town Kit",
                 "gy_": "Kenney Graveyard Kit", "sv_": "Kenney Survival Kit", "ca_": "Kenney Castle Kit",
                 "pr_": "Kenney Pirate Kit", "kc_": "Kenney Blocky Characters", "ph_": "Poly Haven models"}
        _shipped = [p.name for d_ in (dist / "props", dist / "assets") if d_.exists() for p in d_.glob("*.glb")]
        for _pre, _kit in _kits.items():
            if any(n.startswith(_pre) for n in _shipped):
                _rows.append(f"| {_kit} | CC0, public domain |")
        if (dist / "vendor" / "gaussian-splats-3d.module.js").exists() and any(
                p.suffix.lower() in (".splat", ".ply", ".ksplat") for p in (dist / "assets").glob("*")):
            _rows.append("| Gaussian-splat renderer | MIT |")
            _rows.append("| Splat scenery | supplied by you: its rights are yours to check |")
        if getattr(spec.world, "pano", None):
            _rows.append("| Panorama scenery | supplied by you: its rights are yours to check |")
        if (dist / "hdri").exists() or any((dist / "assets").glob("*.hdr")):
            _rows.append("| HDRI environment | Poly Haven, CC0 |")
        _lv = getattr(spec.world, "level", None) or {}
        if isinstance(_lv, dict) and _lv.get("osm"):
            _rows.append("| City street layout | OpenStreetMap data, ODbL 1.0 (credit below) |")
            _credits.append("Map data © OpenStreetMap contributors, available under the Open Database "
                            "License (openstreetmap.org/copyright).")
        _srcf = RUNTIME.parent.parent.parent / "assets" / "library_sources.json"
        if _srcf.exists():
            _src = json.loads(_srcf.read_text(encoding="utf-8"))
            for n in _shipped:
                _k = n[:-4]
                for _suf in ("_anim", "_hero"):
                    if _k.endswith(_suf):
                        _k = _k[: -len(_suf)]
                _k = _k.replace("_", " ")
                if _k in _src:
                    _s = _src[_k]
                    _rows.append(f"| {_k} (character) | {_s.get('license', 'CC-BY-4.0')}, by {_s.get('author', 'anonymous')} ({_s.get('source', '')}) |")
                    _credits.append(f"\"{_k}\" by {_s.get('author', 'anonymous')}, {_s.get('license', 'CC-BY-4.0')}, {_s.get('url', '')}")
    except Exception:  # noqa: BLE001
        pass
    (dist / "LICENSES.md").write_text(
        f"# {spec.title or 'Your Game'}: License Manifest\n\n"
        "This game was generated with Fantasy Studio, locally, on your machine, and it is yours:\n"
        "use it, change it, sell it and publish it however you like, with no royalty and no\n"
        "credit owed to Fantasy Studio. The third-party parts in this folder are open source or\n"
        "public domain, listed below with the credit lines their licences ask for; keep this\n"
        "file with the game.\n\n"
        "| Component | License |\n|---|---|\n" + "\n".join(dict.fromkeys(_rows)) + "\n\n"
        "## Credits\n\n" + "\n\n".join(dict.fromkeys(_credits)) + "\n\n"
        "No cloud services were used to build this game.\n\n"
        "## The game engine's licence (MIT)\n\n" + _MIT_RUNTIME + "\n",
        encoding="utf-8")

    # ── HDRI IBL (Arc B slice, 2026-07-28): bundle the CC0 Poly Haven HDRI
    # matching the sky mood — real captured light for every PBR material.
    # Flat/stylized looks skip it (their pipeline strips photo response).
    if getattr(spec.world, "hdri", None) is None and spec.style in ("default", "horror"):
        _mood = {"day": "day", "sunset": "sunset", "dusk": "sunset",
                 "night": "night", "overcast": "overcast"}.get(spec.world.sky)
        if _mood:
            _h = BACKEND_ROOT / "assets" / "hdri" / f"{_mood}.hdr"
            if _h.exists():
                (dist / "hdri").mkdir(parents=True, exist_ok=True)
                shutil.copy2(_h, dist / "hdri" / _h.name)
                spec.world.hdri = f"hdri/{_h.name}"

    # ── Gaussian-splat world (Phase 136, additive): bundle the file the
    # spec points at; the runtime lazy-loads the renderer only when present
    _splat_done = (str(getattr(spec.world, "splat", "") or "")
                   .replace("\\", "/").startswith("splats/")
                   and (dist / str(spec.world.splat)).exists())
    if getattr(spec.world, "splat", None) and not _splat_done:
        sp_src = Path(spec.world.splat)
        if not sp_src.is_absolute():
            sp_src = BACKEND_ROOT / spec.world.splat
        if sp_src.exists():
            (dist / "splats").mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp_src, dist / "splats" / sp_src.name)
            # PHASE 137.2: auto-fit — raw splats land tiny/sideways (TRELLIS
            # is object-scale + z-up). Compute rotation/scale/lift from the
            # actual point cloud so every splat becomes a walkable diorama.
            try:
                spec.world.splat_fit = _splat_fit(sp_src)
            except Exception as e:  # noqa: BLE001 — fit is best-effort
                if verbose:
                    print(f"[export] splat fit skipped: {e}")
            spec.world.splat = f"splats/{sp_src.name}"
        else:
            spec.world.splat = None            # missing file: normal world

    # ── vendored runtime libs ────────────────────────────────────────────────
    vend_src = RUNTIME / "vendor"
    vend_dst = dist / "vendor"
    if vend_dst.exists():
        shutil.rmtree(vend_dst)
    shutil.copytree(vend_src, vend_dst)
    # sculpted proc modules ride next to vendor: tiny JS, always shipped, so
    # a spec can cast proc:<n> without the exporter knowing which games use it
    _proc_src = RUNTIME / "proc"
    if _proc_src.exists():
        _proc_dst = dist / "proc"
        if _proc_dst.exists():
            shutil.rmtree(_proc_dst)
        shutil.copytree(_proc_src, _proc_dst)
    # THE MOTION DATABASE (2026-10-03): a hero who walks is moved by motion
    # matching (proc/mm.js) over one shared database of captured locomotion
    # (tools/mmdb.py, ~6 MB); a factory or a car, a swimmer or a flyer never
    # loads it, so only a walking player's game carries it
    _mm_src = RUNTIME.parent.parent.parent / "assets" / "mocap" / "mm"
    _mm_dst = dist / "mm"
    if _mm_dst.exists():
        shutil.rmtree(_mm_dst)
    if (not _factory and (getattr(spec.player, "mode", "walk") or "walk") == "walk"
            and (_mm_src / "mm_db.bin").exists()):
        shutil.copytree(_mm_src, _mm_dst)

    # ── copy assets, rewrite spec paths to dist-relative ────────────────────
    rt = spec.runtime_json()

    def bring(src_path: str, tag: str) -> str:
        if str(src_path).startswith("proc:"):
            return str(src_path)          # code module — shipped via dist/proc
        src = Path(src_path)
        if not src.exists():
            raise FileNotFoundError(f"{tag} asset missing: {src}")
        # TEXTURE SLIMMING (2026-08-25): generated characters ship 4096x4096
        # PNGs — the knight carried 47MB of texture in a 50MB GLB. At boot the
        # runtime decodes dozens of images concurrently and under that
        # pressure Chrome's createImageBitmap starts FAILING; GLTFLoader logs
        # "Couldn't load texture blob:" and the hero renders chalk-white.
        # (Verified: each image decodes fine alone on an idle page — it is
        # the pile-up that kills them, so the fix is shrinking the pile.)
        # Slimming at EXPORT means every game ever built inherits it and the
        # library masters stay full-resolution for bakes.
        if src.suffix.lower() == ".glb":
            try:
                slim = _slim_glb_cached(src, verbose=verbose)
                if slim is not None:
                    src = slim
            except Exception as _se:  # noqa: BLE001 — slimming is an optimization
                if verbose:
                    print(f"[export] slim skipped for {src.name}: {_se}")
        dst = assets / Path(src_path).name
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        return f"./assets/{Path(src_path).name}"

    if not spec.player.asset:
        raise ValueError("GameSpec.player.asset is required for export")
    rt["player"]["asset"] = bring(spec.player.asset, "player")
    if getattr(spec.player, "rider_asset", None):
        rt["player"]["rider_asset"] = bring(spec.player.rider_asset, "rider")
    for i, sct in enumerate(spec.world.scatter):
        rt["world"]["scatter"][i]["asset"] = bring(sct.asset, f"scatter[{i}]")
    for i, ent in enumerate(spec.entities):
        rt["entities"][i]["asset"] = bring(ent.asset, f"entity[{i}]")
    for i, ob in enumerate(spec.objectives):
        if getattr(ob, "asset", None):       # collect steps with a generated mesh
            rt["objectives"][i]["asset"] = bring(ob.asset, f"objective[{i}]")
    for i, it in enumerate(spec.world.placed_items):
        if it.asset:                         # procedural props ship no file
            rt["world"]["placed_items"][i]["asset"] = bring(it.asset, f"placed[{i}]")

    # ── render templates ─────────────────────────────────────────────────────
    # WHICH RUNTIME (2026-09-07). A spec picks its genre and the genre picks
    # its runtime. Everything up to this point — casting, assets, level, props,
    # style — is shared, which is the point: the factory genre is a different
    # GAME, not a different pipeline.
    _genre = getattr(spec, "genre", "adventure") or "adventure"
    _htmlTpl = "factory.index.html.tpl" if _genre == "factory" else "index.html.tpl"
    _jsTpl = "factory.js.tpl" if _genre == "factory" else "main.js.tpl"

    html = (RUNTIME / _htmlTpl).read_text(encoding="utf-8")
    (dist / "index.html").write_text(
        html.replace("__TITLE__", spec.title), encoding="utf-8")

    js = (RUNTIME / _jsTpl).read_text(encoding="utf-8")
    (dist / "game.js").write_text(
        js.replace("__GAME_SPEC__", json.dumps(rt)), encoding="utf-8")
    # machine-readable copy of the injected spec — read by verify_game + debugging
    (dist / "spec.json").write_text(json.dumps(rt, indent=2), encoding="utf-8")
    # seeded EMPTY so the runtime's boot-time fetch never 404s — a 404
    # logs a console error, and the shot gate reads console errors as a
    # broken build (2026-08-25). The scene audit overwrites it if it
    # finds anything to fix.
    (dist / "audit_fixes.json").write_text('{"fixes": []}', encoding="utf-8")

    if verbose:
        n = sum(1 for _ in dist.rglob("*") if _.is_file())
        mb = sum(f.stat().st_size for f in dist.rglob("*") if f.is_file()) / 1e6
        print(f"[game] exported '{spec.title}' -> {dist} ({n} files, {mb:.1f} MB)")
    return dist


# The runtime copied into every exported game is the maker's to ship: the
# studio's LICENSE grants it under MIT as part of an exported game.
_MIT_RUNTIME = """Copyright (c) 2026 Brandon Grutkowski / FantasyLab AI

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE."""

_SLIM_LIMIT = 3_000_000       # embedded images above this get re-encoded
_SLIM_MAXDIM = 2048


def _slim_glb_cached(src, verbose: bool = True):
    """Return a cached slim variant of a GLB whose embedded textures exceed
    _SLIM_LIMIT, or None when the file is already lean. Pure stdlib + PIL:
    the GLB container is length-prefixed chunks, and bufferViews are
    sequential slices, so rewriting images is a copy with new offsets."""
    import json as _json
    import struct as _struct
    import io as _io
    from PIL import Image as _Img

    src = Path(src)
    cache_dir = src.parent / "_webcache"
    st = src.stat()
    cached = cache_dir / f"{src.stem}_{int(st.st_mtime)}_{st.st_size}.glb"
    if cached.exists():
        return cached

    data = src.read_bytes()
    if data[:4] != b"glTF":
        return None
    off = 12
    js = None
    bin_ = b""
    while off < len(data):
        clen, ctype = _struct.unpack("<II", data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = _json.loads(chunk)
        elif ctype == 0x004E4942:
            bin_ = chunk
        off += 8 + clen
    if not js or not js.get("images"):
        return None

    views = js.get("bufferViews", [])
    img_views = {}
    for ii, im in enumerate(js["images"]):
        bv = im.get("bufferView")
        if bv is None:
            continue
        if views[bv]["byteLength"] > _SLIM_LIMIT:
            img_views[bv] = ii
    if not img_views:
        return None

    replacements = {}
    for bv_i, img_i in img_views.items():
        bv = views[bv_i]
        blob = bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        img = _Img.open(_io.BytesIO(blob))
        img.load()
        if max(img.size) > _SLIM_MAXDIM:
            sc = _SLIM_MAXDIM / max(img.size)
            img = img.resize((max(1, int(img.width * sc)),
                              max(1, int(img.height * sc))), _Img.LANCZOS)
        has_alpha = img.mode in ("RGBA", "LA") and img.getextrema()[-1][0] < 250
        out = _io.BytesIO()
        if has_alpha:
            img.save(out, "PNG", optimize=True)
            mime = "image/png"
        else:
            img.convert("RGB").save(out, "JPEG", quality=88)
            mime = "image/jpeg"
        nb = out.getvalue()
        if len(nb) < len(blob):
            replacements[bv_i] = nb
            js["images"][img_i]["mimeType"] = mime
    if not replacements:
        return None

    # rebuild the BIN chunk view by view; offsets move, indices do not
    new_bin = bytearray()
    for vi, bv in enumerate(views):
        while len(new_bin) % 4:
            new_bin += b"\x00"
        payload = replacements.get(vi)
        if payload is None:
            payload = bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
        bv["byteOffset"] = len(new_bin)
        bv["byteLength"] = len(payload)
        new_bin += payload
    js["buffers"][0]["byteLength"] = len(new_bin)

    jb = _json.dumps(js, separators=(",", ":")).encode()
    while len(jb) % 4:
        jb += b" "
    while len(new_bin) % 4:
        new_bin += b"\x00"
    total = 12 + 8 + len(jb) + 8 + len(new_bin)
    out = bytearray()
    out += _struct.pack("<III", 0x46546C67, 2, total)
    out += _struct.pack("<II", len(jb), 0x4E4F534A) + jb
    out += _struct.pack("<II", len(new_bin), 0x004E4942) + bytes(new_bin)

    cache_dir.mkdir(exist_ok=True)
    # sweep stale cache entries for this stem so mtime bumps don't accumulate
    for old in cache_dir.glob(f"{src.stem}_*.glb"):
        if old != cached:
            try: old.unlink()
            except OSError: pass
    cached.write_bytes(bytes(out))
    if verbose:
        print(f"[export] slimmed {src.name}: "
              f"{len(data) / 1e6:.1f}MB -> {len(out) / 1e6:.1f}MB")
    return cached
