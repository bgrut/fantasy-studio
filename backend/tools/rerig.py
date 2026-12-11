"""Re-rig a finished library hero without repainting it.

A finished `<kind>_anim.glb` carries a coat, a projected front and painted views that took
minutes of SDXL each; rebuilding it from the static mesh would throw all of that away to
change twenty-one bones. This takes the finished file's OWN mesh (bind pose, as shipped),
rigs and retargets it afresh with the current auto-rig, and grafts only the new skeleton,
skin weights and clips back onto the finished file. Mesh, UVs, material and texture bytes
are carried over untouched.

    python tools/rerig.py --out DIR kind [kind ...]      rig into DIR for review
    python tools/rerig.py --install DIR kind [...]       retire the library's file, install DIR's

Needs the Blender bridge (the bake starts it). The library is only written by --install.
"""
from __future__ import annotations
import json, struct, sys, shutil, time
from pathlib import Path
import numpy as np

BACK = Path(__file__).resolve().parents[1]
LIB = BACK / "assets" / "library"
CT = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load(p: Path):
    b = p.read_bytes(); jl = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + jl]), b[20 + jl + 8:]


def read(g, blob, i):
    a = g["accessors"][i]; bv = g["bufferViews"][a["bufferView"]]
    dt = np.dtype("<" + CT[a["componentType"]]); n = NC[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0); size = dt.itemsize * n
    stride = bv.get("byteStride") or size
    if stride == size:
        return np.frombuffer(blob, dt, a["count"] * n, off).reshape(a["count"], n).copy()
    return np.stack([np.frombuffer(blob, dt, n, off + k * stride) for k in range(a["count"])]).copy()


class Out:
    def __init__(self):
        self.blob = bytearray(); self.views = []; self.accs = []

    def view(self, data: bytes, target=None):
        while len(self.blob) % 4: self.blob.append(0)
        v = {"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)}
        if target: v["target"] = target
        self.blob += data; self.views.append(v); return len(self.views) - 1

    def acc(self, arr, typ, comp, minmax=False, normalized=False, target=None):
        arr = np.ascontiguousarray(arr, dtype=np.dtype("<" + CT[comp]))
        a = {"bufferView": self.view(arr.tobytes(), target), "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if normalized: a["normalized"] = True
        if minmax:
            a["min"] = [float(x) for x in arr.reshape(arr.shape[0], -1).min(0)]; a["max"] = [float(x) for x in arr.reshape(arr.shape[0], -1).max(0)]
        self.accs.append(a); return len(self.accs) - 1

    def copy(self, g, blob, i, target=None, minmax=False):
        a = g["accessors"][i]
        return self.acc(read(g, blob, i), a["type"], a["componentType"], minmax=minmax or ("min" in a), normalized=a.get("normalized", False), target=target)


def write_glb(p: Path, g, blob: bytes):
    js = json.dumps(g, separators=(",", ":")).encode("utf-8"); js += b" " * (-len(js) % 4)
    blob = bytes(blob) + b"\0" * (-len(blob) % 4)
    p.write_bytes(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob)


def skinned_prim(g):
    for ni, n in enumerate(g["nodes"]):
        if "mesh" in n and "skin" in n:
            m = g["meshes"][n["mesh"]]
            if len(m["primitives"]) != 1: raise RuntimeError("more than one primitive")
            return ni, n["mesh"], m["primitives"][0]
    raise RuntimeError("no skinned mesh")


def strip(fin: Path, dst: Path):
    """The finished file's mesh as a static: no skin, no bones, no clips."""
    g, blob = load(fin); _, mi, pr = skinned_prim(g)
    pr = dict(pr); pr["attributes"] = {k: v for k, v in pr["attributes"].items() if k in ("POSITION", "NORMAL", "TEXCOORD_0")}
    g2 = {k: g[k] for k in ("asset", "accessors", "bufferViews", "buffers", "materials", "textures", "images", "samplers") if k in g}
    g2["meshes"] = [{"name": "Hero", "primitives": [pr]}]; g2["nodes"] = [{"name": "Hero", "mesh": 0}]; g2["scenes"] = [{"nodes": [0]}]; g2["scene"] = 0
    write_glb(dst, g2, blob)
    P = read(g, blob, pr["attributes"]["POSITION"])
    return float((P.max(0) - P.min(0)).max())


def graft(fin: Path, new: Path, dst: Path) -> dict:
    from scipy.spatial import cKDTree
    F, fb = load(fin); N, nb = load(new)
    _, _, fp = skinned_prim(F); nmi, _, npr = skinned_prim(N)
    PF = read(F, fb, fp["attributes"]["POSITION"]).astype(np.float64); PN = read(N, nb, npr["attributes"]["POSITION"]).astype(np.float64)
    H = float(PF[:, 1].max() - PF[:, 1].min())
    # how the fresh rig's space sits against the finished file's: the same, or turned about, or shifted
    best = None; tree = cKDTree(PN)
    for yaw in (0.0, 180.0):
        R = np.diag([1.0, 1.0, 1.0]) if yaw == 0 else np.diag([-1.0, 1.0, -1.0])
        Q = PF @ R.T; s = float((PN[:, 1].max() - PN[:, 1].min()) / max(Q[:, 1].max() - Q[:, 1].min(), 1e-9)); Q = Q * s
        t = 0.5 * (PN.max(0) + PN.min(0)) - 0.5 * (Q.max(0) + Q.min(0)); Q = Q + t
        d, idx = tree.query(Q[::max(1, len(Q) // 4000)])
        if best is None or float(d.max()) < best[0]: best = (float(d.max()), yaw, R, s, t)
    res, yaw, R, s, t = best
    A = np.eye(4); A[:3, :3] = R * s; A[:3, 3] = t
    # the boxes only say roughly; the vertices say exactly (a few rounds of nearest-point fitting)
    S = PF[::max(1, len(PF) // 20000)]
    for _ in range(12):
        Q = S @ A[:3, :3].T + A[:3, 3]; d, idx = tree.query(Q)
        if float(np.median(d)) < 1e-6 * H: break
        keep = d <= max(float(np.percentile(d, 60)), 1e-9)          # what the rig step dropped has no twin: fit on what it kept
        Sk, T = S[keep], PN[idx[keep]]
        mu_s, mu_t = Sk.mean(0), T.mean(0); Xs, Xt = Sk - mu_s, T - mu_t
        U, D, Vt = np.linalg.svd(Xt.T @ Xs / len(Sk)); sg = np.eye(3)
        if np.linalg.det(U) * np.linalg.det(Vt) < 0: sg[2, 2] = -1
        Rk = U @ sg @ Vt; sk_ = float(np.trace(np.diag(D) @ sg) / max((Xs ** 2).sum() / len(Sk), 1e-12))
        A = np.eye(4); A[:3, :3] = Rk * sk_; A[:3, 3] = mu_t - sk_ * Rk @ mu_s
    # the rig step drops vertices no triangle uses, flecked faces and inner faces; what it dropped
    # takes its nearest kept neighbour's weights. The surface itself must be the same surface.
    d, idx = tree.query(PF @ A[:3, :3].T + A[:3, 3]); res = float(np.median(d)); same = float((d < 1e-4 * H).mean())
    if res > 1e-5 * H or same < 0.70 or float(d.max()) > 0.03 * H:
        raise RuntimeError(f"the fresh rig's mesh does not match the finished one ({same:.3f} of the vertices match, worst {float(d.max()) / H:.4f} of the height)")
    JN = read(N, nb, npr["attributes"]["JOINTS_0"]); WN = read(N, nb, npr["attributes"]["WEIGHTS_0"]).astype(np.float32)
    wa = N["accessors"][npr["attributes"]["WEIGHTS_0"]]
    if wa["componentType"] != 5126: WN = WN / (255.0 if wa["componentType"] == 5121 else 65535.0)
    J = JN[idx]; W = WN[idx]; W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    o = Out(); attrs = {}
    for k, ai in fp["attributes"].items():
        if k in ("JOINTS_0", "WEIGHTS_0"): continue
        attrs[k] = o.copy(F, fb, ai, target=34962, minmax=(k == "POSITION"))
    attrs["JOINTS_0"] = o.acc(J, "VEC4", 5121 if int(J.max()) < 256 else 5123, target=34962)
    attrs["WEIGHTS_0"] = o.acc(W, "VEC4", 5126, target=34962)
    prim = {k: v for k, v in fp.items() if k not in ("attributes", "indices")}; prim["attributes"] = attrs
    if "indices" in fp: prim["indices"] = o.copy(F, fb, fp["indices"], target=34963)
    images = []
    for im in F.get("images", []):
        im2 = dict(im)
        if "bufferView" in im:
            bv = F["bufferViews"][im["bufferView"]]; o0 = bv.get("byteOffset", 0); im2["bufferView"] = o.view(fb[o0:o0 + bv["byteLength"]])
        images.append(im2)
    nodes = [dict(n) for n in N["nodes"]]
    for n in nodes:
        if "mesh" in n: n["mesh"] = 0
    rig = next((i for i, n in enumerate(nodes) if n.get("name") == "HeroRig"), None)
    roots = list(N["scenes"][N.get("scene", 0)]["nodes"])
    if rig is not None and nmi in roots and rig in roots:      # the finished files hang the mesh under the rig
        roots.remove(nmi); nodes[rig]["children"] = [nmi] + list(nodes[rig].get("children", []))
    sk = dict(N["skins"][0])
    IBM = read(N, nb, sk["inverseBindMatrices"]).astype(np.float64).reshape(-1, 4, 4).transpose(0, 2, 1)
    moved = not np.allclose(A, np.eye(4), atol=1e-5)
    if moved:
        targeted = {c["target"].get("node") for a in N.get("animations", []) for c in a["channels"]}
        if rig is None or rig in targeted or any(k in nodes[rig] for k in ("translation", "rotation", "scale", "matrix")):
            raise RuntimeError("the fresh rig sits elsewhere and its root cannot carry the correction")
        IBM = IBM @ A; nodes[rig]["matrix"] = [float(x) for x in np.linalg.inv(A).T.reshape(-1)]
    sk["inverseBindMatrices"] = o.acc(IBM.transpose(0, 2, 1).reshape(-1, 16), "MAT4", 5126)
    amap = {}; anims = []
    for a in sorted(N.get("animations", []), key=lambda a: a.get("name", "")):
        a2 = {"name": a.get("name"), "channels": a["channels"], "samplers": []}
        for sp in a["samplers"]:
            s2 = dict(sp)
            for key in ("input", "output"):
                if sp[key] not in amap: amap[sp[key]] = o.copy(N, nb, sp[key], minmax=(key == "input"))
                s2[key] = amap[sp[key]]
            a2["samplers"].append(s2)
        anims.append(a2)
    G = {"asset": F["asset"], "scene": 0, "scenes": [{"name": "Scene", "nodes": roots}], "nodes": nodes,
         "meshes": [{"name": F["meshes"][0].get("name", "Hero"), "primitives": [prim]}], "skins": [sk], "animations": anims,
         "accessors": o.accs, "bufferViews": o.views, "buffers": [{"byteLength": len(o.blob) + (-len(o.blob) % 4)}]}
    for k in ("materials", "textures", "samplers", "extensionsUsed", "extensionsRequired"):
        if k in F: G[k] = F[k]
    if images: G["images"] = images
    write_glb(dst, G, o.blob)
    return {"verts": int(len(PF)), "same": round(same, 4), "worst": round(float(d.max()) / H, 4), "yaw": yaw, "moved": bool(moved), "clips": [a["name"] for a in anims], "bones": len(sk["joints"])}


def rerig(kind: str, out: Path, verbose=True) -> dict:
    sys.path.insert(0, str(BACK))
    from app.game_export import bake
    fin = LIB / f"{kind}_anim.glb"
    if not fin.exists(): return {"kind": kind, "err": "no finished rig"}
    work = out / "_work"; work.mkdir(parents=True, exist_ok=True)
    st = work / f"{kind}.glb"; longest = strip(fin, st)
    if not bake.ensure_bridge(verbose): return {"kind": kind, "err": "no Blender bridge"}
    new = work / f"{kind}_anim.glb"
    bake.bake_anim_set(st, new, height_m=longest, verbose=verbose)
    r = graft(fin, new, out / f"{kind}_anim.glb"); r["kind"] = kind
    return r


def install(kind: str, src: Path, tag: str) -> str:
    new = src / f"{kind}_anim.glb"; cur = LIB / f"{kind}_anim.glb"
    if not new.exists(): return f"{kind}: nothing to install"
    ret = LIB / "_retired" / tag; ret.mkdir(parents=True, exist_ok=True)
    if cur.exists() and not (ret / cur.name).exists(): shutil.copy2(cur, ret / cur.name)
    shutil.copy2(new, cur)
    return f"{kind}: installed ({cur.stat().st_size} bytes), the old rig is in _retired/{tag}"


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("--out", "--install"):
        print(__doc__); sys.exit(1)
    d = Path(a[1]); d.mkdir(parents=True, exist_ok=True)
    for k in a[2:]:
        if a[0] == "--install":
            print(install(k, d, "rerig_" + time.strftime("%Y-%m-%d")), flush=True); continue
        t = time.time()
        try:
            print("RERIG", json.dumps(rerig(k, d)), round(time.time() - t), "s", flush=True)
        except Exception as e:
            print("RERIG", json.dumps({"kind": k, "err": f"{type(e).__name__}: {str(e)[:200]}"}), flush=True)
