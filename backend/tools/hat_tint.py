"""A hat's crown in its brim's colour (2026-12-09).

The wizard's photo wears a deep blue pointed hat. His repainted head came back
with the brim still blue and the crown brown: the painter was shown the cone
from the front with nothing blue in view and took it for leather. The folds
and the light on the cone are right; only the hue is wrong.

This finds the brim (the widest row of the head above the face), takes every
triangle that stands wholly above it as the crown, and gives the crown's
texels the brim's own colour, keeping each texel's lightness against the
crown's average so the folds stay. Texels already near the brim's hue are
left. Only the base colour image changes.

The old file is kept under assets/library/_retired/hat_tint_<date>/.

A bare head painted as a cap is the same fault the other way up. The pirate
captain's photo has black hair tied back; his head came back with the hair
painted cream, a nightcap over a black beard. --hair gives the pale texels of
the scalp (above the brow, round the sides and behind, never the face) the
colour of the darkest hair the head already has, his beard's.

    python backend/tools/hat_tint.py [--dry] [--to r,g,b] files...      # a crown in its brim's colour (or --to, the photo's)
    python backend/tools/hat_tint.py --hair [--dry] [--to r,g,b] files... # a pale scalp in the beard's colour
"""
from __future__ import annotations

import colorsys
import datetime
import io
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from face_plug import LIB, _acc, _body, _read, _write  # noqa: E402


def tint(path: Path, to=None, dry=False, out=None) -> bool:
    j, blob = _read(path)
    prim, src = _body(j)
    at = prim['attributes']
    P = _acc(j, blob, at['POSITION']).astype(np.float64)
    F = _acc(j, blob, prim['indices']).reshape(-1, 3).astype(np.int64)
    UV = _acc(j, blob, at['TEXCOORD_0']).astype(np.float64)
    ibv = j['bufferViews'][j['images'][src]['bufferView']]
    img = np.array(Image.open(io.BytesIO(blob[ibv.get('byteOffset', 0):ibv.get('byteOffset', 0) + ibv['byteLength']])).convert('RGB'))
    th, tw = img.shape[:2]
    H = P[:, 1].max() - P[:, 1].min()
    top = P[:, 1].max()
    # the brim: the widest 5 mm slice of the top third, between the shoulders' height and the tip
    ys = np.arange(top - H * 0.30, top - 0.02, 0.005)
    wid = np.array([np.ptp(P[(P[:, 1] >= y) & (P[:, 1] < y + 0.005), 0]) if ((P[:, 1] >= y) & (P[:, 1] < y + 0.005)).sum() > 8 else 0 for y in ys])
    neck = ys[np.argmin(np.where(wid > 0, wid, 9))]                   # arms out or not, the neck is the narrowest
    ok = ys > neck
    brim_y = ys[ok][np.argmax(wid[ok])]
    brim_w = wid[ok].max()
    above = (P[:, 1] > brim_y + 0.012)[F].all(1)
    rim = ((P[:, 1] > brim_y - 0.012) & (P[:, 1] < brim_y + 0.012) & (np.abs(P[:, 0] - np.median(P[P[:, 1] > brim_y, 0])) > brim_w * 0.3))[F].all(1)
    if above.sum() < 50 or rim.sum() < 20:
        print(f'  {path.name}: no hat with a brim found, left'); return False

    def texels(sel):
        m = np.zeros((th, tw), np.uint8)
        pts = (UV[F[sel]] * [tw, th]).round().astype(np.int32)
        cv2.fillPoly(m, list(pts), 1)
        return m.astype(bool)
    crown, brim = texels(above), texels(rim)
    # the brim's colour is its coloured half: its underside is in shadow and its edge is worn pale, and neither is the felt
    bt = img[brim].astype(np.float64)
    bs = bt.max(1) - bt.min(1)
    bc = np.median(bt[bs >= np.percentile(bs, 60)], axis=0) if to is None else np.array(to, float)
    cc = img[crown].astype(np.float64)
    hb = colorsys.rgb_to_hsv(*(bc / 255))
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float64)      # H in 0..180
    dh = np.abs(((hsv[..., 0] * 2 - hb[0] * 360) + 180) % 360 - 180)
    off = crown & (dh > 35) & (hsv[..., 1] > 40)                          # coloured, and not the brim's colour
    share = off.sum() / max(1, crown.sum())
    print(f'  {path.name}: brim at y {brim_y:.2f}, brim colour {bc.round().astype(int).tolist()}, crown {np.median(cc, 0).round().astype(int).tolist()}, {share:.0%} of the crown off-colour')
    if share < 0.25:
        print('    the crown already wears the brim\'s colour, left'); return False
    if dry:
        return True
    lum = img.astype(np.float64) @ [0.299, 0.587, 0.114]
    # the folds, gently: a dark felt multiplied up to its highlights turns electric, so the lit side
    # is lifted less than the leather's was and pales toward grey as it lifts, the way cloth does
    gain = np.clip((lum / max(1.0, np.median(lum[off]))) ** 0.6, 0.5, 1.7)
    new = bc[None, None, :] * gain[..., None]
    pale = np.clip(gain - 1, 0, 1)[..., None] * 0.5
    new = np.clip(new * (1 - pale) + (new @ [0.299, 0.587, 0.114])[..., None] * 1.6 * pale, 0, 255)
    # a soft edge, so the join with whatever the crown touches is not a cut line
    w = cv2.GaussianBlur(cv2.dilate(off.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.2)
    w = np.where(crown | cv2.dilate(crown.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), w, 0)[..., None]
    img2 = (img * (1 - w) + new * w).round().astype(np.uint8)
    buf = io.BytesIO()
    if j['images'][src].get('mimeType') == 'image/png':
        Image.fromarray(img2).save(buf, 'PNG')
    else:
        Image.fromarray(img2).save(buf, 'JPEG', quality=95, subsampling=0)
    keep = LIB / '_retired' / f'hat_tint_{datetime.date.today().isoformat()}'
    keep.mkdir(parents=True, exist_ok=True)
    if not (keep / path.name).exists():
        shutil.copy2(path, keep / path.name)
    views = [blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']] for bv in j['bufferViews']]
    views[j['images'][src]['bufferView']] = buf.getvalue()
    _write(path, j, views)
    print('    crown repainted')
    return True


def hair(path: Path, to=None, dry=False) -> bool:
    j, blob = _read(path)
    prim, src = _body(j)
    at = prim['attributes']
    P = _acc(j, blob, at['POSITION']).astype(np.float64)
    F = _acc(j, blob, prim['indices']).reshape(-1, 3).astype(np.int64)
    UV = _acc(j, blob, at['TEXCOORD_0']).astype(np.float64)
    ibv = j['bufferViews'][j['images'][src]['bufferView']]
    img = np.array(Image.open(io.BytesIO(blob[ibv.get('byteOffset', 0):ibv.get('byteOffset', 0) + ibv['byteLength']])).convert('RGB'))
    th, tw = img.shape[:2]
    H = P[:, 1].max() - P[:, 1].min()
    top = P[:, 1].max()
    head = P[:, 1] > top - H * 0.14
    hp = P[head]
    cx = np.median(hp[:, 0]); zc = (np.percentile(hp[:, 2], 3) + np.percentile(hp[:, 2], 97)) / 2
    hw = (np.percentile(hp[:, 0], 97) - np.percentile(hp[:, 0], 3)) / 2
    # the scalp: above the brow, or out at the sides, or behind the middle of the head (the face looks toward -z)
    scalp_v = head & ((P[:, 1] > top - H * 0.045) | (np.abs(P[:, 0] - cx) > hw * 0.6) | (P[:, 2] > zc))
    face_v = head & ~scalp_v

    def texels(sel):
        m = np.zeros((th, tw), np.uint8)
        cv2.fillPoly(m, list((UV[F[sel]] * [tw, th]).round().astype(np.int32)), 1)
        return m.astype(bool)
    scalp = texels(scalp_v[F].any(1))          # a triangle with a foot on the scalp: paleness keeps the skin out
    face = texels(face_v[F].all(1))
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV).astype(np.float64)
    # island edges are not inside any triangle's fill, and they are where the pale shows as a thread
    scalp = cv2.dilate(scalp.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~face
    pale = scalp & (hsv[..., 2] > 120) & (hsv[..., 1] < 90)
    share = pale.sum() / max(1, scalp.sum())
    dark = face & (hsv[..., 2] < 70)
    if to is None and dark.sum() < 400:
        print(f'  {path.name}: no dark hair on the face to take a colour from, left'); return False
    bc = np.array(to, float) if to is not None else np.median(img[dark].astype(np.float64), axis=0)
    print(f'  {path.name}: {share:.0%} of the scalp pale, hair colour {bc.round().astype(int).tolist()}')
    if share < 0.25:
        print('    the scalp is not a pale cap, left'); return False
    if dry:
        return True
    lum = img.astype(np.float64) @ [0.299, 0.587, 0.114]
    gain = np.clip((lum / max(1.0, np.median(lum[pale]))) ** 1.5, 0.45, 1.9)      # the folds of the cap become the lie of the hair
    new = np.clip(np.maximum(bc, 14)[None, None, :] * gain[..., None], 0, 255)
    w = cv2.GaussianBlur(pale.astype(np.float32), (0, 0), 1.5)
    w = np.where(cv2.dilate(scalp.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool), w, 0)[..., None]
    img2 = (img * (1 - w) + new * w).round().astype(np.uint8)
    buf = io.BytesIO()
    if j['images'][src].get('mimeType') == 'image/png':
        Image.fromarray(img2).save(buf, 'PNG')
    else:
        Image.fromarray(img2).save(buf, 'JPEG', quality=95, subsampling=0)
    keep = LIB / '_retired' / f'hat_tint_{datetime.date.today().isoformat()}'
    keep.mkdir(parents=True, exist_ok=True)
    if not (keep / path.name).exists():
        shutil.copy2(path, keep / path.name)
    views = [blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']] for bv in j['bufferViews']]
    views[j['images'][src]['bufferView']] = buf.getvalue()
    _write(path, j, views)
    print('    scalp repainted')
    return True


def main():
    args = sys.argv[1:]
    to = [float(q) for q in args[args.index('--to') + 1].split(',')] if '--to' in args else None
    for f in [Path(a) for a in args if a.endswith('.glb')]:
        (hair if '--hair' in args else tint)(f, to=to, dry='--dry' in args)


if __name__ == '__main__':
    main()
