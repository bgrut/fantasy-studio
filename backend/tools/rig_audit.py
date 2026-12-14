"""Who in the library cannot move (2026-12-13).

Run from backend/:  venv/Scripts/python.exe tools/rig_audit.py

Lists every person or animal mesh in assets/library that has no rigged
`<kind>_anim.glb` beside it (a build casts such a mesh as a statue unless the
rig bake succeeds on the spot), every rigged file older than the mesh it was
rigged from, and every rigged file that lacks a skin, an idle or walk clip, or,
for a person, a right hand to hold a weapon in. Reads only the glb JSON chunks;
changes nothing. Review the meshes by picture with
`SUF= KINDS=a,b OUT=sheet.png node tools/shotgate/_herosheet.mjs` before rigging:
the 2026-12-13 audit found a car filed as "guide" and a flower as "rival".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.game_export.generate import guess_pattern          # noqa: E402
from app.game_export.verify_game import _glb_json           # noqa: E402

LIB = Path(__file__).resolve().parents[1] / "assets" / "library"


def main() -> int:
    unrigged, stale, broken = [], [], []
    for p in sorted(LIB.glob("*.glb")):
        s = p.stem
        if s.endswith("_hero"):
            continue
        if s.endswith("_anim"):
            kind = s[:-5].replace("_", " ")
            pat = guess_pattern(kind)
            g = _glb_json(p)
            clips = " ".join(a.get("name", "") for a in g.get("animations", [])).lower()
            bones = [n.get("name", "").lower() for n in g.get("nodes", [])]
            bad = []
            if not g.get("skins"):
                bad.append("no skin")
            bad += [f"no {c} clip" for c in ("idle", "walk") if c not in clips]
            if pat == "biped" and not any("hand_r" in b for b in bones):
                bad.append("no right hand (not a person's rig)")
            if bad:
                broken.append((s, pat, bad))
            continue
        pat = guess_pattern(s.replace("_", " "))
        if pat not in ("biped", "quadruped"):
            continue
        try:
            g = _glb_json(p)
        except Exception as e:
            broken.append((s, pat, [f"unreadable: {type(e).__name__}"]))
            continue
        if g.get("skins") and g.get("animations"):
            continue
        a = LIB / f"{s}_anim.glb"
        if not a.exists():
            unrigged.append((s, pat, round(p.stat().st_size / 1e6, 1)))
        elif a.stat().st_mtime < p.stat().st_mtime:
            stale.append((s, pat))
    print(f"no rigged file ({len(unrigged)}):")
    for s, pat, mb in unrigged:
        print(f"  {s:28s} {pat:10s} {mb} MB")
    print(f"rig older than its mesh ({len(stale)}):")
    for s, pat in stale:
        print(f"  {s:28s} {pat}")
    print(f"rigged but unsound ({len(broken)}):")
    for s, pat, bad in broken:
        print(f"  {s:28s} {pat:10s} {', '.join(bad)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
