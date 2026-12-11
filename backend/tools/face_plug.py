"""Plug the holes in a character's face (2026-12-09).

The botanist had two olive patches on his cheek and brow that survived every
repaint of the texture, because they were never paint. The generated head is
a thick shell, and in two places the shell is punctured: through the puncture
you look across the hollow skull at the inside of the back of the head, which
wears whatever the atlas put there (his vest's olive). A probe with the
material made double-sided showed it: at a patch pixel the first surface that
faces the camera is 15 cm behind the face.

This looks at the head from the front the way a player does, without
perspective, and finds every enclosed spot where the first surface facing the
viewer lies far behind the surface around it (or where there is none at all).
Each such spot gets a plug: a small sheet at the depth of the skin around it,
coloured from the skin around it. The plug's picture is painted into a free
corner of the atlas, its vertices copy the bone weights of the nearest vertex
of the rim, and nothing that was there is moved.

The GLB is edited in place (the old file is kept beside the library under
_retired/face_plug_<date>/).

    python backend/tools/face_plug.py [--dry] [--out prefix] files...
    python backend/tools/face_plug.py --scan          # report every *_anim.glb in the library, change nothing
"""
from __future__ import annotations

import io
import json
import shutil
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
LIB = Path(__file__).resolve().parents[1] / 'assets' / 'library'
RES = 0.0005          # metres a pixel of the front view
BAND = 0.17           # the head is the top of the body
JUMP = 0.035          # a hole's floor is at least this far behind the skin round it
MAX_AREA = 14e-4      # m2; bigger than this is not a puncture, it is the shape of the thing
MIN_AREA = 3e-6
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def _read(path: Path):
    b = path.read_bytes()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n
    bn = struct.unpack('<I', b[off:off + 4])[0]
    return j, bytes(b[off + 8:off + 8 + bn])


def _write(path: Path, j, views: list[bytes]):
    """views: the bytes of every bufferView, in order; offsets are laid out again."""
    out = bytearray()
    for bv, data in zip(j['bufferViews'], views):
        out += b'\0' * ((4 - len(out) % 4) % 4)
        bv['byteOffset'] = len(out)
        bv['byteLength'] = len(data)
        out += data
    out += b'\0' * ((4 - len(out) % 4) % 4)
    j['buffers'][0]['byteLength'] = len(out)
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(out)
    path.write_bytes(b'glTF' + struct.pack('<II', 2, total) + struct.pack('<I', len(js)) + b'JSON' + js
                     + struct.pack('<I', len(out)) + b'BIN\0' + bytes(out))


def _acc(j, blob, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    if bv.get('byteStride') and bv['byteStride'] != np.dtype(CT[a['componentType']]).itemsize * NC[a['type']]:
        raise ValueError('interleaved buffer view')
    n = NC[a['type']]
    return np.frombuffer(blob, CT[a['componentType']], a['count'] * n,
                         bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], n).copy()


def _body(j):
    """The primitive with the most vertices that has a base colour image."""
    best = None
    for mi, m in enumerate(j.get('meshes', [])):
        for p in m['primitives']:
            mat = j['materials'][p['material']] if 'material' in p else None
            tex = (mat or {}).get('pbrMetallicRoughness', {}).get('baseColorTexture')
            if tex is None or 'indices' not in p or p.get('mode', 4) != 4:
                continue
            n = j['accessors'][p['attributes']['POSITION']]['count']
            if best is None or n > best[0]:
                best = (n, p, j['textures'][tex['index']]['source'])
    if best is None:
        raise ValueError('no textured mesh')
    return best[1], best[2]


def _raster(P, F, UV, x0, y1, W, H):
    """Front view down +z (the face looks toward -z): the nearest surface that faces the viewer.
    Returns depth (inf where nothing), the triangle and the uv at each pixel."""
    depth = np.full((H, W), np.inf, np.float32)
    tri = np.full((H, W), -1, np.int32)
    uv = np.zeros((H, W, 2), np.float32)
    A, B, C = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
    nz = np.cross(B - A, C - A)[:, 2]
    sx = lambda v: (v[:, 0] - x0) / RES          # the viewer stands at -z looking +z: +x of the body is the image's left
    sy = lambda v: (y1 - v[:, 1]) / RES
    for f in np.nonzero(nz < 0)[0]:
        ax, ay, bx, by, cx, cy = (float(q) for q in (sx(A[f:f+1])[0], sy(A[f:f+1])[0], sx(B[f:f+1])[0], sy(B[f:f+1])[0], sx(C[f:f+1])[0], sy(C[f:f+1])[0]))
        ix0, ix1 = max(0, int(np.floor(min(ax, bx, cx)))), min(W - 1, int(np.ceil(max(ax, bx, cx))))
        iy0, iy1 = max(0, int(np.floor(min(ay, by, cy)))), min(H - 1, int(np.ceil(max(ay, by, cy))))
        if ix1 < ix0 or iy1 < iy0:
            continue
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(ix0, ix1 + 1) + 0.5, np.arange(iy0, iy1 + 1) + 0.5)
        w0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
        w1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not ins.any():
            continue
        z = w0 * A[f, 2] + w1 * B[f, 2] + w2 * C[f, 2]
        sub = depth[iy0:iy1 + 1, ix0:ix1 + 1]
        win = ins & (z < sub)
        if not win.any():
            continue
        sub[win] = z[win]
        tri[iy0:iy1 + 1, ix0:ix1 + 1][win] = f
        u = w0[..., None] * UV[F[f, 0]] + w1[..., None] * UV[F[f, 1]] + w2[..., None] * UV[F[f, 2]]
        uv[iy0:iy1 + 1, ix0:ix1 + 1][win] = u[win]
    return depth, tri, uv


def _harmonic(val, known, fill, it=600):
    """Fill `fill` pixels of val from the `known` ones round them by relaxing Laplace's equation."""
    v = val.copy()
    v[fill] = v[known].mean() if known.any() else 0
    k = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]], np.float32) / 4
    live = known | fill
    for _ in range(it):
        num = ndi.convolve(np.where(live, v, 0), k, mode='nearest')
        den = ndi.convolve(live.astype(np.float32), k, mode='nearest')
        nv = np.where(den > 0, num / np.maximum(den, 1e-6), v)
        v[fill] = nv[fill]
    return v


def find_holes(P, F, UV, img):
    """-> (front-view albedo, list of holes). Each hole: mask (bool HxW), depth (HxW, filled), rgb (HxW3, filled)."""
    Hb = P[:, 1].max() - P[:, 1].min()
    top = P[:, 1].max() - Hb * BAND
    hv = P[:, 1] > top
    hf = hv[F].any(1)
    Fh = F[hf]
    hp = P[np.unique(Fh)]
    # the skull, not the hat's brim: the middle 80% of the head's vertices in x
    xl, xh = np.percentile(hp[:, 0], [2, 98])
    pad = 0.01
    x0, x1 = xl - pad, xh + pad
    y0, y1 = top, P[:, 1].max() + pad
    W, H = int((x1 - x0) / RES), int((y1 - y0) / RES)
    depth, tri, uv = _raster(P, Fh, UV, x0, y1, W, H)
    depth = depth[:, ::-1]; tri = tri[:, ::-1]; uv = uv[:, ::-1]            # seen from the front: the body's +x is on the left
    cov = np.isfinite(depth)
    th, tw = img.shape[:2]
    tx = np.clip((uv[..., 0] * tw).astype(int), 0, tw - 1)
    ty = np.clip((uv[..., 1] * th).astype(int), 0, th - 1)
    rgb = img[ty, tx].copy()
    rgb[~cov] = 0
    # what you see through a puncture is the inside of the back of the skull: a surface that faces you from
    # behind the middle of the head. Ears, the collar behind the neck and the far brim are behind the middle
    # too, but they run out to the silhouette; a puncture is walled in by the face on every side.
    mid = (np.abs(hp[:, 0] - (xl + xh) / 2) < (xh - xl) * 0.3)
    zl, zh = np.percentile(hp[mid, 2], [3, 97])
    zc = (zl + zh) / 2
    cand = ~cov | (depth > zc)
    lab, n = ndi.label(cand)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    holes = []
    for k in range(1, n + 1):
        if k in edge:
            continue
        m = lab == k
        area = m.sum() * RES * RES
        if not (MIN_AREA <= area <= MAX_AREA):
            continue
        grow = ndi.binary_dilation(m, iterations=6)
        ring = grow & ~m & cov & ~cand
        if ring.sum() < 0.8 * (grow & ~m).sum():
            continue
        # the skin the hole is in is the farthest surface round it; a brim or a fringe hanging over the rim is nearer, and is not asked
        rd = depth[ring]
        skin = np.percentile(rd, 75)
        floor = depth[m & cov]
        if floor.size and np.median(floor) - skin < JUMP:
            continue
        big = ndi.binary_dilation(m, iterations=14)
        known = big & cov & ~cand & ~ndi.binary_dilation(cand, iterations=1) & (np.abs(depth - skin) < 0.015)
        sheet = ndi.binary_dilation(m, iterations=4)        # the plug laps 2 mm under the rim
        fill = sheet & ~known
        d = _harmonic(depth, known, fill)
        # colour: the skin round it, carried in; the hole's own rim texels are stretched and dark, so start two pixels out
        ys, xs = np.nonzero(big)
        ya, yb, xa, xb = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        crop = np.ascontiguousarray(rgb[ya:yb, xa:xb])
        bad = (~known[ya:yb, xa:xb]).astype(np.uint8) * 255
        painted = cv2.inpaint(crop, bad, 5, cv2.INPAINT_TELEA)
        col = rgb.copy()
        col[ya:yb, xa:xb] = painted
        yy, xx = np.nonzero(m)
        holes.append({'mask': m, 'sheet': sheet, 'known': known, 'depth': d, 'rgb': col, 'area_cm2': area * 1e4,
                      'at': (float(x1 - (xx.mean() + .5) * RES), float(y1 - (yy.mean() + .5) * RES), float(skin)),
                      'through': bool((~cov[m]).mean() > 0.5), 'frame': (x1, y1)})
    return rgb, cov, holes


def _free_rects(UV, F, tw, th, sizes):
    """Places in the atlas no triangle uses, one for each (w, h) asked."""
    occ = np.zeros((th, tw), np.uint8)
    pts = (UV[F] * [tw, th]).round().astype(np.int32)
    for i in range(0, len(pts), 4096):
        cv2.fillPoly(occ, list(pts[i:i + 4096]), 1)
        cv2.polylines(occ, list(pts[i:i + 4096]), True, 1, 1)
    occ = cv2.dilate(occ, np.ones((9, 9), np.uint8))
    out = []
    for w, h in sizes:
        ii = cv2.integral(occ)
        s = ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]
        ys, xs = np.nonzero(s == 0)
        if not len(ys):
            out.append(None)
            continue
        k = np.argmin(ys * tw + xs)
        x, y = int(xs[k]), int(ys[k])
        occ[y:y + h, x:x + w] = 1
        out.append((x, y))
    return out


def plug(path: Path, dry=False, out: str | None = None, verbose=True) -> int:
    j, blob = _read(path)
    prim, src = _body(j)
    at = prim['attributes']
    P = _acc(j, blob, at['POSITION']).astype(np.float64)
    # (2026-12-10) a figure stored one unit tall (the archer: its node carries the scale) is measured as a
    # person 1.75 m tall, so the hole sizes and the plug's laps mean what they mean on everyone else; what
    # is written back is in the file's own units
    Hb0 = P[:, 1].max() - P[:, 1].min()
    unit = 1.0
    if 0.85 < Hb0 <= 1.2 and (P[:, 0].max() - P[:, 0].min()) < Hb0 * 1.1 and (P[:, 2].max() - P[:, 2].min()) < Hb0 * 0.5:
        unit = 1.75 / Hb0
        P = P * unit
    if not (1.2 < P[:, 1].max() - P[:, 1].min() < 2.6) or 'TEXCOORD_0' not in at:
        if verbose: print(f'  {path.name}: not a standing figure, left')
        return 0
    F = _acc(j, blob, prim['indices']).reshape(-1, 3).astype(np.int64)
    UV = _acc(j, blob, at['TEXCOORD_0']).astype(np.float64)
    ibv = j['bufferViews'][j['images'][src]['bufferView']]
    img = np.array(Image.open(io.BytesIO(blob[ibv.get('byteOffset', 0):ibv.get('byteOffset', 0) + ibv['byteLength']])).convert('RGB'))
    th, tw = img.shape[:2]
    rgb, cov, holes = find_holes(P, F, UV, img)
    if out:
        Image.fromarray(rgb).save(out + '_before.png')
        mk = rgb.copy()
        for h in holes:
            mk[ndi.binary_dilation(h['mask'], iterations=2) & ~h['mask']] = (255, 0, 255)
        Image.fromarray(mk).save(out + '_holes.png')
    if verbose or holes:
        print(f'  {path.name}: {len(holes)} hole(s)' + ''.join(
            f"\n    {h['area_cm2']:.2f} cm2 at x {h['at'][0]:+.3f} y {h['at'][1]:.3f}" + (' (right through)' if h['through'] else '') for h in holes))
    if not holes or dry:
        return len(holes)
    # one sheet per hole: a grid of the front view's pixels, every second one
    step = 2
    sizes, grids = [], []
    for h in holes:
        ys, xs = np.nonzero(h['sheet'])
        ya, yb, xa, xb = ys.min() - step, ys.max() + step + 1, xs.min() - step, xs.max() + step + 1
        grids.append((ya, yb, xa, xb))
        sizes.append((xb - xa + 16, yb - ya + 16))
    # (2026-12-10) a face-first atlas is packed tight: where the plug's picture does not fit at full size it
    # is painted at a half, a third or a quarter (it is only the skin round the hole, carried in)
    shrink = 1
    for shrink in (1, 2, 3, 4, 6):
        spots = _free_rects(UV, F, tw, th, [(-(-(w - 16) // shrink) + 16, -(-(h_ - 16) // shrink) + 16) for w, h_ in sizes])
        if not any(s is None for s in spots):
            break
    if any(s is None for s in spots):
        print(f'  {path.name}: no room in the atlas for a plug, left'); return 0
    if shrink > 1 and verbose: print(f'    the plug is painted at 1/{shrink} size: the atlas is full')
    kd_pts = P
    newP, newN, newUV, newF, src_v = [], [], [], [], []
    base = len(P)
    for h, (ya, yb, xa, xb), (ax, ay) in zip(holes, grids, spots):
        x1f, y1f = h['frame']
        # paint the plug's picture, with its edge carried out into the margin so mips do not pull the atlas's black in
        tile = h['rgb'][ya:yb, xa:xb]
        if shrink > 1:
            tile = cv2.resize(tile, (-(-tile.shape[1] // shrink), -(-tile.shape[0] // shrink)), interpolation=cv2.INTER_AREA)
        tile = cv2.copyMakeBorder(tile, 8, 8, 8, 8, cv2.BORDER_REPLICATE)
        img[ay:ay + tile.shape[0], ax:ax + tile.shape[1]] = tile
        gy = np.arange(ya, yb, step); gx = np.arange(xa, xb, step)
        idx = -np.ones((len(gy), len(gx)), np.int64)
        d = h['depth']
        for iy, y in enumerate(gy):
            for ix, x in enumerate(gx):
                if not (0 <= y < d.shape[0] and 0 <= x < d.shape[1]) or not h['sheet'][y, x]:
                    continue
                lap = 0.0 if h['mask'][y, x] or ndi.binary_dilation(h['mask'], iterations=1)[y, x] else 0.0008   # under the rim, not through it
                idx[iy, ix] = base + len(newP)
                newP.append((x1f - (x + .5) * RES, y1f - (y + .5) * RES, d[y, x] + lap))
                newUV.append(((ax + 8 + (x - xa + .5) / shrink) / tw, (ay + 8 + (y - ya + .5) / shrink) / th))
        for iy in range(len(gy) - 1):
            for ix in range(len(gx) - 1):
                a, b, c, e = idx[iy, ix], idx[iy, ix + 1], idx[iy + 1, ix + 1], idx[iy + 1, ix]
                if min(a, b, c, e) < 0:
                    continue
                newF += [(a, b, c), (a, c, e)]
    newP = np.array(newP); newUV = np.array(newUV); newF = np.array(newF, np.int64)
    if not len(newF):
        return 0
    # every new triangle must face the viewer at -z
    A, B, C = (newP[newF[:, k] - base] for k in range(3))
    flip = np.cross(B - A, C - A)[:, 2] > 0
    newF[flip] = newF[flip][:, [0, 2, 1]]
    nrm = np.zeros_like(newP)
    A, B, C = (newP[newF[:, k] - base] for k in range(3))
    fn = np.cross(B - A, C - A)
    for k in range(3):
        np.add.at(nrm, newF[:, k] - base, fn)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    # bones (and anything else a vertex carries) from the nearest vertex of the head
    from scipy.spatial import cKDTree
    head = np.nonzero(P[:, 1] > P[:, 1].max() - (P[:, 1].max() - P[:, 1].min()) * BAND)[0]
    near = head[cKDTree(P[head]).query(newP)[1]]
    views = [blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']] for bv in j['bufferViews']]
    for name, ai in at.items():
        a = j['accessors'][ai]
        old = _acc(j, blob, ai)
        if name == 'POSITION': add = newP / unit
        elif name == 'NORMAL': add = nrm
        elif name == 'TEXCOORD_0': add = newUV
        else: add = old[near]
        full = np.concatenate([old, add.astype(old.dtype)])
        views[a['bufferView']] = full.tobytes()
        a['count'] = len(full); a.pop('byteOffset', None)
        if name == 'POSITION':
            a['min'] = full.min(0).tolist(); a['max'] = full.max(0).tolist()
    ia = j['accessors'][prim['indices']]
    oldF = _acc(j, blob, prim['indices'])
    if len(P) + len(newP) > np.iinfo(oldF.dtype).max:
        print(f'  {path.name}: index type too small, left'); return 0
    fullF = np.concatenate([oldF.ravel(), newF.ravel().astype(oldF.dtype)])
    views[ia['bufferView']] = fullF.tobytes()
    ia['count'] = len(fullF); ia.pop('byteOffset', None)
    buf = io.BytesIO()
    if j['images'][src].get('mimeType') == 'image/png':
        Image.fromarray(img).save(buf, 'PNG')
    else:
        Image.fromarray(img).save(buf, 'JPEG', quality=95, subsampling=0)
    views[j['images'][src]['bufferView']] = buf.getvalue()
    import datetime
    keep = LIB / '_retired' / f'face_plug_{datetime.date.today().isoformat()}'
    keep.mkdir(parents=True, exist_ok=True)
    if not (keep / path.name).exists():
        shutil.copy2(path, keep / path.name)
    _write(path, j, views)
    if out:
        P2 = np.concatenate([P, newP]); F2 = np.concatenate([F, newF]); UV2 = np.concatenate([UV, newUV])
        rgb2, _, left = find_holes(P2, F2, UV2, img)
        Image.fromarray(rgb2).save(out + '_after.png')
        print(f'    after: {len(left)} hole(s) left')
    print(f'    plugged with {len(newP)} vertices, {len(newF)} triangles')
    return len(holes)


def main():
    args = sys.argv[1:]
    dry = '--dry' in args or '--scan' in args
    out = args[args.index('--out') + 1] if '--out' in args else None
    files = [Path(a) for a in args if a.endswith('.glb')]
    if '--scan' in args:
        files = sorted(LIB.glob('*_anim.glb'))
    n = 0
    for f in files:
        try:
            k = plug(f, dry=dry, out=(out if len(files) == 1 else (out + '_' + f.stem if out else None)), verbose='--scan' not in args)
            n += 1 if k else 0
        except Exception as e:
            print(f'  {f.name}: skipped ({type(e).__name__}: {e})')
    print(f'{n} of {len(files)} with holes' + (' (nothing changed)' if dry else ''))


if __name__ == '__main__':
    main()
