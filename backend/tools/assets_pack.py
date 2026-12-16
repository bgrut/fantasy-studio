"""Pack the repository's Git LFS files into one zip for a GitHub Release.

    python backend/tools/assets_pack.py                 # writes dist/assets pack + manifest
    python backend/tools/assets_pack.py --publish TAG   # ...and uploads them as release TAG (library-YYYY-MM-DD:
                                                        # packs in parts; an engine before 1.4.0 reads only assets-*)
    python backend/tools/assets_pack.py --override a.glb,b.glb --publish TAG   # ...with these working-tree files in place of HEAD's

WHY (2026-10-06): the repository is public and its 3D library (~1 GB of
.glb models and the motion-matching database) lives in Git LFS. Every clone
by anyone pulls that gigabyte against the owner's LFS bandwidth (10 GB a
month free, then billed or, without a payment method, blocked until the
month turns over). Release downloads do not count against LFS bandwidth. So
the files are also published as a release asset, the repository's
.lfsconfig stops clones from fetching LFS objects, and tools/fetch_assets.py
fills a fresh checkout from the release instead.

The pack holds exactly the blobs HEAD points at (taken from the local LFS
store, so uncommitted edits in the working tree are not shipped), with a
manifest of path, sha256 and size that fetch_assets.py checks every file
against.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "dist"


def lfs_files() -> list[tuple[str, str]]:
    """(sha256, path) for every LFS file HEAD tracks."""
    out = subprocess.run(["git", "lfs", "ls-files", "-l"], cwd=REPO, capture_output=True,
                         text=True, check=True).stdout
    rows = []
    for line in out.splitlines():
        oid, _mark, path = line.split(" ", 2)
        rows.append((oid, path.strip()))
    return rows


PART_GB = 1.6          # of models per part; a release file may be 2 GiB


def blob(oid: str) -> Path:
    return REPO / ".git" / "lfs" / "objects" / oid[:2] / oid[2:4] / oid


def build(overrides: list[str] | None = None) -> tuple[list[Path], Path]:
    """overrides (2026-10-21): working-tree files packed in place of the version HEAD
    points at. The repository's LFS budget is spent, and GitHub refuses a push whose
    pointers name objects it does not hold, so a model made since then cannot be
    committed; it ships here instead, marked override, and fetch_assets.py installs it
    over the committed one."""
    OUT.mkdir(exist_ok=True)
    overrides = [o.replace("\\", "/") for o in (overrides or [])]
    rows = [r for r in lfs_files() if r[1] not in overrides]
    head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout.strip()
    # IN PARTS (2026-12-16). The library passed 3 GB and its one zip 2.5 GB; a GitHub release file may be
    # 2 GiB at most. The pack is written as numbered parts of at most PART_GB of models each, and the
    # manifest says which part holds which file.
    manifest = {"commit": head, "files": [], "parts": []}
    for old in OUT.glob("fantasy-studio-assets*.zip"):
        old.unlink()
    state = {"z": None, "bytes": 0, "n": 0}

    def put(path: str, data: bytes, entry: dict) -> None:
        if state["z"] is None or state["bytes"] + len(data) > PART_GB * 1e9:
            if state["z"] is not None:
                state["z"].close()
            state["n"] += 1
            name = f"fantasy-studio-assets-{state['n']}.zip"
            manifest["parts"].append(name)
            state["z"] = zipfile.ZipFile(OUT / name, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6)
            state["bytes"] = 0
        state["z"].writestr(path, data)
        state["bytes"] += len(data)
        entry["part"] = manifest["parts"][-1]
        manifest["files"].append(entry)

    for oid, path in rows:
        src = blob(oid)
        if not src.exists():
            raise SystemExit(f"missing LFS object for {path} ({oid}); run git lfs fetch first")
        data = src.read_bytes()
        if hashlib.sha256(data).hexdigest() != oid:
            raise SystemExit(f"LFS object for {path} does not match its oid")
        put(path, data, {"path": path, "sha256": oid, "size": len(data)})
    for path in overrides:
        data = (REPO / path).read_bytes()
        if data.startswith(b"version https://git-lfs"):
            raise SystemExit(f"{path} is a pointer file, not a model")
        put(path, data, {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data), "override": True})
        rows.append(("override", path))
    if state["z"] is not None:
        state["z"].close()
    mpath = OUT / "fantasy-studio-assets.json"
    mpath.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    total = sum(f["size"] for f in manifest["files"])
    zpaths = [OUT / n for n in manifest["parts"]]
    print(f"packed {len(rows)} files, {total / 1e9:.2f} GB -> " + ", ".join(f"{z.name} ({z.stat().st_size / 1e9:.2f} GB)" for z in zpaths) + f" at {head}")
    return zpaths, mpath


def publish(tag: str, zpaths: list[Path], mpath: Path) -> None:
    notes = ("The 3D model library and motion database for Fantasy Studio, packed from Git LFS.\n\n"
             "A clone of this repository no longer downloads them from LFS; after cloning run\n"
             "`python backend/tools/fetch_assets.py` and it fills them in from this release.")
    subprocess.run(["gh", "release", "create", tag, *[str(z) for z in zpaths], str(mpath), "-R", "bgrut/fantasy-studio",
                    "--title", f"Asset pack {tag}", "--notes", notes, "--latest=false"],
                   cwd=REPO, check=True)
    print(f"published release {tag}")


if __name__ == "__main__":
    ov = sys.argv[sys.argv.index("--override") + 1].split(",") if "--override" in sys.argv else []
    z, m = build(ov)
    if "--publish" in sys.argv:
        publish(sys.argv[sys.argv.index("--publish") + 1], z, m)
