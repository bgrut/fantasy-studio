"""Bring CC0 models into the library under the words a sentence would use.

    python tools/cc0_library.py                 # every model in POLYHAVEN not yet on disk
    python tools/cc0_library.py axe shield      # only these kinds
    python tools/cc0_library.py --list          # what would be fetched, nothing downloaded

Poly Haven (polyhaven.com) publishes photoscanned and hand-made models under
CC0: no attribution required, commercial use allowed. Each is packed to one
self-contained GLB (tools/phimport.py does the packing), written to
assets/library/<kind>.glb, registered in assets/library.json, and its true
size in metres is written to assets/library_sizes.json so a bucket is placed
bucket-sized. assets/library/CC0_SOURCES.md records where each one came from.

Nothing here is generated: a model is a file somebody made and gave away.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import phimport  # noqa: E402

LIB = ROOT / "assets" / "library"
SIZES = ROOT / "assets" / "library_sizes.json"
SOURCES = LIB / "CC0_SOURCES.md"

# kind -> Poly Haven asset id. The kind is the word a sentence would use; other
# words for the same thing live in app/game_export/thesaurus.py.
POLYHAVEN = {
    # tools and things carried
    "axe": "wooden_axe", "hatchet": "hatchet", "shovel": "rusted_spade_01", "pickaxe": "picke_dirty_01",
    "sledgehammer": "sledgehammer_01", "crowbar": "crowbar_01", "wrench": "adjustable_wrench",
    "screwdriver": "flathead_screwdriver", "pliers": "pliers", "handsaw": "handsaw_wood", "drill": "Drill_01",
    "trowel": "trowel_01", "machete": "machete", "toolbox": "metal_toolbox", "broom": "wooden_broom",
    "watering can": "watering_can_metal_01", "ladder": "wooden_ladder", "bucket": "wooden_bucket_01",
    "basket": "wicker_basket_01", "sack": "cement_bag", "suitcase": "vintage_suitcase",
    "jerrycan": "metal_jerrycan", "propane tank": "propane_tank", "generator": "portable_generator",
    "tyre": "old_tyre", "flashlight": "vintage_flashlight", "lantern": "Lantern_01", "oil lamp": "vintage_oil_lamp",
    "binoculars": "vintage_binocular", "compass": "seadogs_compass", "magnifying glass": "magnifying_glass_01",
    "pocket watch": "vintage_pocket_watch", "camera": "Camera_01", "radio": "vintage_radio_transceiver",
    "boombox": "boombox", "megaphone": "Megaphone_01", "microscope": "vintage_microscope",
    "medkit": "medical_box", "gas mask": "old_gas_mask", "thermos": "plastic_thermos", "boots": "rubber_boots",
    "gloves": "garden_gloves_01", "lifebuoy": "lifebuoy", "buoy": "ocean_buoy",
    # arms
    "shield": "kite_shield", "war hammer": "ornate_war_hammer", "mace": "ornate_medieval_mace",
    "dagger": "ornate_medieval_dagger", "katana": "antique_katana_01", "pistol": "service_pistol",
    "rifle": "bolt_action_rifle_7_62", "cannon": "cannon_01", "grenade": "stick_grenade",
    # food and the table
    "croissant": "croissant", "lemon": "lemon", "banana": "bananas", "pear": "food_pears_asian_01",
    "avocado": "food_avocado_01", "pomegranate": "food_pomegranate_01", "onion": "yellow_onion",
    "sweet potato": "sweet_potato", "chocolate cake": "strawberry_chocolate_cake", "bottle": "wine_bottles_01",
    "goblet": "brass_goblets", "tea set": "tea_set_01", "kettle": "vintage_electric_kettle",
    "pot": "brass_pot_01", "vase": "ceramic_vase_01", "jug": "jug_01", "spoon": "wooden_spoon",
    # play
    "football": "football", "rugby ball": "american_football", "baseball bat": "baseball_bat",
    "ukulele": "Ukulele_01", "chess set": "chess_set", "dartboard": "dartboard", "gamepad": "gamepad",
    "rubber duck": "rubber_duck_toy", "garden gnome": "garden_gnome",
    # furniture and the street
    "chair": "WoodenChair_01", "stool": "wooden_stool_01", "table": "WoodenTable_01", "bench": "painted_wooden_bench",
    "sofa": "Sofa_01", "cabinet": "vintage_cabinet_01", "four-poster bed": "GothicBed_01",
    "grandfather clock": "vintage_grandfather_clock_01", "clock": "mantel_clock_01", "television": "Television_01",
    "laptop": "classic_laptop", "crate": "wooden_crate_01", "fire hydrant": "fire_hydrant",
    "trash can": "metal_trash_can", "street lamp": "street_lamp_01", "fire pit": "stone_fire_pit",
    "picnic table": "wooden_picnic_table", "road barrier": "concrete_road_barrier", "wheelchair": "wheelchair_01",
    "spinning wheel": "spinning_wheel_01", "horse statue": "horse_statue_01", "gothic statue": "gothic_statue",
    "marble bust": "marble_bust_01", "rat": "street_rat",
}


def fname(kind: str) -> str:
    return kind.replace(" ", "_").replace("-", "_") + ".glb"


def measure(glb: Path) -> dict:
    """True size from the file's own accessors: extents in metres and triangle count."""
    b = glb.read_bytes()
    n = struct.unpack("<I", b[12:16])[0]
    g = json.loads(b[20:20 + n])
    acc = g.get("accessors", [])
    lo, hi, tris = [1e9] * 3, [-1e9] * 3, 0

    def walk(ni, scale):
        node = g["nodes"][ni]
        s = node.get("scale", [1, 1, 1])
        t = node.get("translation", [0, 0, 0])
        sc = [scale[i] * s[i] for i in range(3)]
        if "mesh" in node:
            for pr in g["meshes"][node["mesh"]]["primitives"]:
                a = acc[pr["attributes"]["POSITION"]]
                for i in range(3):
                    lo[i] = min(lo[i], a["min"][i] * sc[i] + t[i] * scale[i])
                    hi[i] = max(hi[i], a["max"][i] * sc[i] + t[i] * scale[i])
                nonlocal_t[0] += (acc[pr["indices"]]["count"] if "indices" in pr else a["count"]) // 3
        for c in node.get("children", []):
            walk(c, sc)

    nonlocal_t = [0]
    for sc in g.get("scenes", [{}]):
        for ni in sc.get("nodes", []):
            walk(ni, [1, 1, 1])
    tris = nonlocal_t[0]
    ext = [round(hi[i] - lo[i], 3) for i in range(3)]
    return {"w": ext[0], "h": ext[1], "d": ext[2], "tris": tris}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    want = {k: v for k, v in POLYHAVEN.items() if not args or k in args}
    if "--list" in sys.argv:
        for k, v in want.items():
            print(f"{k:20} polyhaven.com/a/{v}  {'on disk' if (LIB / fname(k)).exists() else ''}")
        return 0
    res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1k"
    from app.game_export import library
    sizes = json.loads(SIZES.read_text(encoding="utf-8")) if SIZES.exists() else {}
    ok = 0
    for kind, name in want.items():
        dst = LIB / fname(kind)
        try:
            if not dst.exists() or "--force" in sys.argv:
                if library.resolve(kind, any_quality=True) and not dst.exists() and "--force" not in sys.argv:
                    print(f"  keep {kind:20} the library already has one", flush=True)
                    continue
                files = phimport.api(f"/files/{name}")
                g = (files.get("gltf") or {}).get(res)
                if not g:
                    print(f"  FAIL {kind:20} no gltf at {res}", flush=True)
                    continue
                entry = next(iter(g.values()))
                gltf = json.loads(phimport.fetch(entry["url"]).decode("utf-8"))
                binblob, tex = b"", {}
                for rel, meta in (entry.get("include") or {}).items():
                    data = phimport.fetch(meta["url"])
                    if rel.endswith(".bin"):
                        binblob = data
                    else:
                        tex[rel.split("/")[-1]] = data
                dst.write_bytes(phimport.pack_glb(gltf, binblob, tex))
            m = measure(dst)
            m["source"] = f"https://polyhaven.com/a/{name}"
            sizes[kind] = m
            library.register(kind, dst, ready=True)
            print(f"  ok   {kind:20} {dst.stat().st_size / 1e6:5.1f} MB  {m['w']:.2f} x {m['h']:.2f} x {m['d']:.2f} m  {m['tris']} tris", flush=True)
            ok += 1
        except Exception as e:  # noqa: BLE001
            print(f"  FAIL {kind:20} {type(e).__name__}: {e}", flush=True)
    SIZES.write_text(json.dumps(dict(sorted(sizes.items())), indent=1) + "\n", encoding="utf-8")
    lines = ["# CC0 models in the library", "",
             "These files were not generated here. Each is a model its author released under CC0",
             "(public domain: no attribution required, commercial use allowed). Listed anyway, with thanks.", "",
             "| Library word | File | Source |", "|---|---|---|"]
    for k, m in sorted(sizes.items()):
        lines.append(f"| {k} | `{fname(k)}` | {m.get('source', '')} |")
    SOURCES.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{ok}/{len(want)} in the library")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
