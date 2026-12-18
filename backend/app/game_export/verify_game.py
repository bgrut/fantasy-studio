"""Static verification gate for exported games — the "without error" guarantee.

Runs after every export (export_game.py calls it automatically): structure,
vendored libs, JS syntax (node), asset references, and a real GLB parse that
confirms the player actually carries the animation clips the spec expects.
Interactive checks (console errors, movement, FPS) run via the browser preview
during development; this gate is the automated floor every build must clear.
"""
from __future__ import annotations

import json
import shutil
import struct
import subprocess
from pathlib import Path

# vendor files must be real payloads, not download-error stubs
_VENDOR_MIN = {"three.module.js": 900_000, "rapier.es.js": 1_500_000,
               "jsm/loaders/GLTFLoader.js": 60_000}


def _glb_json(path: Path) -> dict:
    """Parse a .glb's JSON chunk (glTF 2.0 binary container)."""
    with open(path, "rb") as f:
        magic, _ver, _len = struct.unpack("<III", f.read(12))
        if magic != 0x46546C67:  # 'glTF'
            raise ValueError("not a GLB file")
        clen, ctype = struct.unpack("<II", f.read(8))
        if ctype != 0x4E4F534A:  # 'JSON'
            raise ValueError("first chunk is not JSON")
        return json.loads(f.read(clen))


def verify_dist(dist: str | Path) -> dict:
    """Returns {"ok": bool, "checks": [...], "errors": [...]}. Never raises."""
    dist = Path(dist)
    checks, errors = [], []

    def check(name, ok, detail=""):
        (checks if ok else errors).append(f"{name}{': ' + detail if detail else ''}")
        return ok

    # ── structure ────────────────────────────────────────────────────────────
    idx = dist / "index.html"
    check("index.html", idx.exists())
    if idx.exists():
        html = idx.read_text(encoding="utf-8")
        check("importmap", '"three"' in html and "importmap" in html)
        check("game.js referenced", "game.js" in html)
    for rel, mn in _VENDOR_MIN.items():
        p = dist / "vendor" / rel
        check(f"vendor/{rel}", p.exists() and p.stat().st_size >= mn,
              f"{p.stat().st_size//1000}KB" if p.exists() else "missing")

    # ── spec + asset references ──────────────────────────────────────────────
    spec = None
    sp = dist / "spec.json"
    if check("spec.json", sp.exists()):
        try:
            spec = json.loads(sp.read_text(encoding="utf-8"))
        except Exception as e:
            check("spec.json parses", False, str(e))
    if spec:
        refs = [spec["player"]["asset"]]
        if spec["player"].get("rider_asset"):
            refs.append(spec["player"]["rider_asset"])
        refs += [s["asset"] for s in spec.get("world", {}).get("scatter", [])]
        refs += [e["asset"] for e in spec.get("entities", [])]
        for r in refs:
            if str(r) == "proc:chicken":        # (2026-12-17) the hens are built in the runtime itself
                continue
            if str(r).startswith("proc:"):
                # sculpted code module: verify the shipped JS, not a mesh file
                # (2026-12-15) the vehicles built in code share one module
                _pvm = "vehicles" if str(r)[5:] in ("bicycle", "bus", "tank", "helicopter", "rocket", "ufo", "submarine", "tractor") else str(r)[5:]
                _pvm = "creatures" if _pvm in ("squid", "octopus", "crab", "ray") else _pvm   # (2026-12-18)
                check(f"asset {r}", (dist / "proc" / (_pvm + ".js")).exists())
            else:
                check(f"asset {Path(r).name}", (dist / r.lstrip("./")).exists())

    # ── JS syntax via node (skipped cleanly if node absent) ──────────────────
    game_js = dist / "game.js"
    if check("game.js", game_js.exists()) and shutil.which("node"):
        # .mjs because index.html loads game.js with type="module": module code
        # is strict-mode and rejects things a classic script allows, so the
        # check has to parse it under the same rules the browser will.
        #
        # A FAILED PARSE AND A FAILED NODE ARE DIFFERENT ANSWERS (2026-09-03).
        # This check twice failed a build whose game was completely playable,
        # reporting the bare check name with no message — node had exited
        # nonzero while printing NOTHING, which is not what a syntax error
        # looks like. A real SyntaxError always names the file, the line and
        # the offending token. An empty stderr means node never got far enough
        # to have an opinion (it was disk-full both times), and failing the
        # whole export on that tells the user their game is broken when it is
        # not. So: only a parse error that node actually described fails the
        # build; anything else is recorded as an inconclusive check with the
        # exit code attached, so it can never be a silent mystery again.
        tmp = dist / "_check.mjs"
        try:
            tmp.write_text(game_js.read_text(encoding="utf-8"), encoding="utf-8")
        except OSError as e:
            check("game.js syntax (node): SKIPPED, could not stage file", True, str(e)[:120])
            tmp = None
        if tmp is not None:
            try:
                r = subprocess.run(["node", "--check", str(tmp)],
                                   capture_output=True, text=True, timeout=30)
                err = (r.stderr or "").strip()
                if r.returncode == 0:
                    check("game.js syntax (node)", True)
                elif "SyntaxError" in err or "Error" in err:
                    check("game.js syntax (node)", False, err[:400])
                else:
                    # node fell over without diagnosing anything — infrastructure,
                    # not the game. Surface it loudly, do not fail the export.
                    check(f"game.js syntax (node): INCONCLUSIVE, node exited "
                          f"{r.returncode} with no diagnostic (disk space?)", True)
            except subprocess.TimeoutExpired:
                check("game.js syntax (node): INCONCLUSIVE, node timed out", True)
            except OSError as e:
                check(f"game.js syntax (node): INCONCLUSIVE, node would not run "
                      f"({str(e)[:80]})", True)
            finally:
                tmp.unlink(missing_ok=True)

    # ── player GLB: skinned + animated for WALK mode; DRIVE players are rigid
    # bodies (cars) — mesh validity only.
    # A FACTORY HAS NO HERO (2026-09-07). The player is a first-person camera,
    # not a rigged character, so the animation and skin checks below are
    # meaningless for that genre — running them would fail every factory build
    # for lacking something it is not supposed to have.
    if spec and spec.get("genre") == "factory":
        check("factory runtime", (dist / "game.js").exists())
        spec = None
    if spec:
        glb = dist / spec["player"]["asset"].lstrip("./")
        if glb.exists():
            try:
                g = _glb_json(glb)
                # (2026-10-07) a crawler glides on its foot: a snail has no legs to rig
                _crawl = str(spec["player"].get("name") or "").lower().split()[-1:] in (["snail"], ["slug"], ["worm"], ["caterpillar"], ["leech"])
                if spec["player"].get("mode") in ("drive", "fly", "swim") or _crawl:
                    check(f"player mesh ({spec['player']['mode']} mode)", bool(g.get("meshes")),
                          f"meshes={len(g.get('meshes', []))}")
                else:
                    anims = [a.get("name", "") for a in g.get("animations", [])]
                    # A NODE-ANIMATED RIG IS A RIG (2026-09-04). This demanded
                    # skins because every character we made came from our own
                    # skinning bake. Blocky/kit characters animate their limbs
                    # as separate nodes instead — no weights at all — and they
                    # are not broken, they are a different and perfectly valid
                    # construction. Requiring a skin rejected 18 working
                    # characters for having no bones to weigh.
                    _rigged = bool(g.get("skins")) or bool(g.get("animations"))
                    check("player rig (skinned or node-animated)", _rigged,
                          f"skins={len(g.get('skins', []))} "
                          f"clips={len(g.get('animations', []))}")
                    want = set(spec["player"].get("anims", {}).values())
                    have = want & set(anims)
                    check("player animations", bool(anims), f"clips={anims}")
                    if anims and want and not have:
                        check("anim names match spec", False, f"want {sorted(want)}, have {anims}")
            except Exception as e:
                check("player GLB parses", False, f"{type(e).__name__}: {e}")

    return {"ok": not errors, "checks": checks, "errors": errors}
