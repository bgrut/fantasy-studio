// FLORA (2026-10-01): forests that read as forests. The old region forest
// was a cylinder under a few icospheres, 300 at most; the owner asked for
// the dense, crisp kind of woodland where a valley holds hundreds of
// thousands of trees. Three parts:
//
// 1. Trees are GROWN, not stamped: a trunk and limbs as tapered tubes on a
//    bending path, branching by the golden angle, with leaf (or needle, or
//    frond) cards at the tips drawn on a canvas here, so nothing is
//    downloaded and everything is this world's colour. Normals on the cards
//    point out of the crown, so the crown shades as one soft volume rather
//    than a pile of flat planes.
// 2. Up close every tree is that geometry. Past NEAR metres it is a picture
//    of itself: each variant is rendered from eight sides under this
//    world's own sun, sky and environment into an atlas, and a far tree is
//    one camera-facing quad showing the side the camera is on. Near and far
//    dissolve into each other with complementary screen-space dithering, so
//    the hand-over has no pop and no blend sorting.
// 3. Far trees cost one quad and five floats each, so the land past the
//    playfield can carry a whole forest to the horizon.
//
// +Y up, metres. Imported by main.js; nothing here reads SPEC directly.
import * as THREE from 'three';

const TAU = Math.PI * 2;
const GOLDEN = Math.PI * (3 - Math.sqrt(5));

export function mulberry(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ── textures ───────────────────────────────────────────────────────────────
// A 2x2 atlas of foliage clusters (four variations), alpha outside the leaves.
function hsl(h, s, l, a = 1) {
  return `hsla(${((h % 1) + 1) % 1 * 360},${Math.max(0, Math.min(1, s)) * 100}%,${Math.max(0, Math.min(1, l)) * 100}%,${a})`;
}

function foliageAtlas(kind, leaf, seed) {
  const N = 1024, Q = N / 2;
  const c = document.createElement('canvas'); c.width = c.height = N;
  const g = c.getContext('2d');
  const r = mulberry(seed);
  g.clearRect(0, 0, N, N);
  for (let qi = 0; qi < 4; qi++) {
    const ox = (qi % 2) * Q, oy = Math.floor(qi / 2) * Q;
    g.save(); g.beginPath(); g.rect(ox, oy, Q, Q); g.clip();
    const cx = ox + Q / 2, cy = oy + Q / 2;
    if (kind === 'pine') {
      // a conifer branchlet: a twig up the middle with side shoots, every
      // shoot furred with short needles, dark inside and lighter at the tips
      g.lineCap = 'round';
      const bx = cx + (r() - 0.5) * Q * 0.05, by = oy + Q * 0.97, ty = oy + Q * 0.04;
      const shoots = [[bx, by, bx + (r() - 0.5) * Q * 0.1, ty, 1.0]];
      for (let s = 0; s < 9; s++) {
        const t = 0.15 + (s / 9) * 0.75;
        const px = bx + (shoots[0][2] - bx) * t, py = by + (ty - by) * t;
        const side = s % 2 ? 1 : -1;
        const a = -Math.PI / 2 + side * (0.75 + r() * 0.35);
        const L = Q * (0.38 - t * 0.22) * (0.85 + r() * 0.3);
        shoots.push([px, py, px + Math.cos(a) * L, py + Math.sin(a) * L, 0.7]);
      }
      for (const pass of [0, 1]) {
        for (const [x0, y0, x1, y1, w] of shoots) {
          const a0 = Math.atan2(y1 - y0, x1 - x0);
          const n = Math.round(60 * w);
          for (let i = 0; i < n; i++) {
            const t = 0.05 + (i / n) * 0.95;
            const px = x0 + (x1 - x0) * t, py = y0 + (y1 - y0) * t;
            for (const side of [-1, 1]) {
              const na = a0 + side * (0.6 + r() * 0.5) * (pass ? 0.8 : 1.1);
              const nl = Q * (0.045 + 0.045 * (1 - t) + r() * 0.02) * (pass ? 0.85 : 1.05);
              const sh = (r() - 0.5) * 0.06;
              const lum = leaf.l + sh + (pass ? 0.04 + t * 0.05 : -0.05);
              g.strokeStyle = hsl(leaf.h + sh * 0.3, leaf.s + sh, lum);
              g.lineWidth = pass ? 2.0 : 3.2;
              g.beginPath(); g.moveTo(px, py);
              g.lineTo(px + Math.cos(na) * nl, py + Math.sin(na) * nl); g.stroke();
            }
          }
        }
      }
      g.strokeStyle = hsl(0.07, 0.3, 0.16); g.lineWidth = 4;
      for (const [x0, y0, x1, y1] of shoots) { g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + (x1 - x0) * 0.5, y0 + (y1 - y0) * 0.5); g.stroke(); }
    } else if (kind === 'bamboo') {
      // a bamboo spray: a thin twig with long slender leaves fanning off it and drooping
      const bx = ox + Q * 0.08, by = cy + Q * 0.05;
      g.strokeStyle = hsl(leaf.h + 0.03, leaf.s * 0.7, leaf.l * 0.9); g.lineWidth = 4;
      g.beginPath(); g.moveTo(bx, by); g.lineTo(ox + Q * 0.9, cy - Q * 0.05); g.stroke();
      for (let i = 0; i < 11; i++) {
        const t = 0.15 + i / 11 * 0.8, px = bx + (Q * 0.82) * t, py = by - Q * 0.1 * t;
        const side = i % 2 ? 1 : -1, L = Q * (0.32 + r() * 0.14), ang = side * (0.5 + r() * 0.5) + 0.35;
        const ex = px + Math.cos(ang) * L, ey = py + Math.sin(ang) * L;
        const sh = (r() - 0.5) * 0.1;
        g.fillStyle = hsl(leaf.h + sh * 0.4, leaf.s + sh, leaf.l + sh + (side > 0 ? -0.04 : 0.03));
        const nx = -(ey - py) / L * Q * 0.035, ny = (ex - px) / L * Q * 0.035;
        g.beginPath(); g.moveTo(px, py);
        g.quadraticCurveTo((px + ex) / 2 + nx, (py + ey) / 2 + ny, ex, ey);
        g.quadraticCurveTo((px + ex) / 2 - nx, (py + ey) / 2 - ny, px, py);
        g.fill();
      }
    } else if (kind === 'palm') {
      // one frond: a rib with long leaflets falling off it
      const bx = ox + Q * 0.06, by = cy;
      g.strokeStyle = hsl(leaf.h - 0.02, leaf.s * 0.6, leaf.l * 0.8); g.lineWidth = 6;
      g.beginPath(); g.moveTo(bx, by); g.lineTo(ox + Q * 0.97, cy); g.stroke();
      // SEPARATE LEAFLETS (2026-10-13): sixty-two broad leaflets a side merged
      // into one solid blade, and a palm read as a banana plant. Fewer, slim,
      // swept toward the tip, with the sky between them.
      for (let i = 0; i < 40; i++) {
        const t = i / 40, px = bx + (Q * 0.9) * t;
        for (const side of [-1, 1]) {
          const ll = Q * 0.44 * Math.sin(Math.PI * Math.min(1, t * 1.1 + 0.06)) * (0.85 + r() * 0.3);
          const sh = (r() - 0.5) * 0.1;
          g.fillStyle = hsl(leaf.h + sh * 0.3, leaf.s + sh, leaf.l + sh);
          g.beginPath(); g.moveTo(px, by);
          g.quadraticCurveTo(px + ll * 0.3, by + side * ll * 0.55, px + ll * 0.62, by + side * ll * 0.95);
          g.quadraticCurveTo(px + ll * 0.27, by + side * ll * 0.5, px + Q * 0.015, by);
          g.fill();
        }
      }
    } else {
      // a broadleaf cluster: leaves from a few twigs, darker ones underneath
      const twigs = 4 + Math.floor(r() * 3);
      const tips = [];
      g.lineCap = 'round';
      for (let tw = 0; tw < twigs; tw++) {
        const a = -Math.PI / 2 + (r() - 0.5) * 2.4;
        const len = Q * (0.22 + r() * 0.2);
        const ex = cx + Math.cos(a) * len, ey = cy + Q * 0.22 + Math.sin(a) * len;
        g.strokeStyle = hsl(0.07, 0.3, 0.2); g.lineWidth = 3;
        g.beginPath(); g.moveTo(cx, cy + Q * 0.3); g.lineTo(ex, ey); g.stroke();
        tips.push([ex, ey, a]);
      }
      for (let layer = 0; layer < 2; layer++) {
        const n = layer === 0 ? 55 : 75;
        for (let i = 0; i < n; i++) {
          const [tx, ty, ta] = tips[Math.floor(r() * tips.length)];
          const rr = Q * (0.04 + r() * 0.2);
          const pa = ta + (r() - 0.5) * 2.6;
          const px = tx + Math.cos(pa) * rr * 0.9, py = ty + Math.sin(pa) * rr * 0.9;
          const L = Q * (0.07 + r() * 0.05) * (leaf.size || 1), W = L * (leaf.width || 0.45);
          const ang = pa + (r() - 0.5) * 0.9;
          const sh = (r() - 0.5) * 0.1;
          const lum = leaf.l + sh - (layer === 0 ? 0.08 : 0) + (r() < 0.15 ? 0.08 : 0);
          g.save(); g.translate(px, py); g.rotate(ang);
          const grd = g.createLinearGradient(0, -W, 0, W);
          grd.addColorStop(0, hsl(leaf.h + sh * 0.4, leaf.s + sh, lum + 0.05));
          grd.addColorStop(1, hsl(leaf.h + sh * 0.4, leaf.s + sh, lum - 0.06));
          g.fillStyle = grd;
          g.beginPath(); g.moveTo(0, 0);
          g.bezierCurveTo(L * 0.3, -W, L * 0.75, -W * 0.8, L, 0);
          g.bezierCurveTo(L * 0.75, W * 0.8, L * 0.3, W, 0, 0);
          g.fill();
          g.strokeStyle = hsl(leaf.h, leaf.s * 0.7, lum + 0.1, 0.55); g.lineWidth = 1.2;
          g.beginPath(); g.moveTo(0, 0); g.lineTo(L * 0.92, 0); g.stroke();
          g.restore();
        }
      }
    }
    g.restore();
  }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}

// ── geometry ───────────────────────────────────────────────────────────────
class Builder {
  constructor() { this.p = []; this.n = []; this.u = []; this.i = []; this.c = []; this.s = []; }
  get vc() { return this.p.length / 3; }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2));
    g.setAttribute('sway', new THREE.Float32BufferAttribute(this.c, 1));
    // self-shadow baked per vertex: deep in the crown and at the foot of the
    // trunk is darker, so a crown has an inside and a trunk stands in its
    // own shade
    while (this.s.length < this.vc) this.s.push(1);
    g.setAttribute('shade', new THREE.Float32BufferAttribute(this.s, 1));
    g.setIndex(this.i);
    return g;
  }
}

// a tapered tube along points [{p, r}]
function tube(b, path, sides, sway0, sway1) {
  const base = b.vc;
  let len = 0;
  const T = new THREE.Vector3(), N = new THREE.Vector3(), B = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  for (let k = 0; k < path.length; k++) {
    const pk = path[k].p;
    const nxt = path[Math.min(k + 1, path.length - 1)].p, prv = path[Math.max(k - 1, 0)].p;
    T.subVectors(nxt, prv).normalize();
    if (k === 0) {
      N.crossVectors(T, Math.abs(T.y) > 0.95 ? new THREE.Vector3(1, 0, 0) : up).normalize();
    } else {                                // parallel transport keeps the seam straight
      N.sub(T.clone().multiplyScalar(N.dot(T))).normalize();
    }
    B.crossVectors(T, N);
    if (k > 0) len += pk.distanceTo(path[k - 1].p);
    const sw = sway0 + (sway1 - sway0) * (k / (path.length - 1));
    for (let s = 0; s <= sides; s++) {
      const a = (s / sides) * TAU;
      const ca = Math.cos(a), sa = Math.sin(a);
      const nx = N.x * ca + B.x * sa, ny = N.y * ca + B.y * sa, nz = N.z * ca + B.z * sa;
      const rr = path[k].r;
      b.p.push(pk.x + nx * rr, pk.y + ny * rr, pk.z + nz * rr);
      b.n.push(nx, ny, nz);
      b.u.push(s / sides, len / (TAU * Math.max(path[0].r, 0.05)) * 0.5);
      b.c.push(sw);
      b.s.push(0.62 + 0.38 * Math.min(1, Math.max(0, pk.y / 2.5)));
    }
  }
  const row = sides + 1;
  for (let k = 0; k < path.length - 1; k++) {
    for (let s = 0; s < sides; s++) {
      const a = base + k * row + s, c = a + row;
      b.i.push(a, c, a + 1, a + 1, c, c + 1);
    }
  }
}

// a foliage card: centre c, size w x h, facing n, long axis along ax, atlas quadrant q
function card(b, c, w, h, n, ax, q, crown, sway, rotUV, seg) {
  const A = ax.clone().normalize();
  const S = new THREE.Vector3().crossVectors(n, A).normalize();
  const base = b.vc;
  const u0 = (q % 2) * 0.5, v0 = Math.floor(q / 2) * 0.5;
  const corners = [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]];
  for (const [sx, sy] of corners) {
    const x = c.x + S.x * sx * w + A.x * sy * h;
    const y = c.y + S.y * sx * w + A.y * sy * h;
    const z = c.z + S.z * sx * w + A.z * sy * h;
    b.p.push(x, y, z);
    // crown normals: out of the crown's centre, a little skyward
    const o = new THREE.Vector3(x - crown.x, (y - crown.y) * 0.8 + 0.35, z - crown.z);
    const dc = o.length() / Math.max(crown.r || 3, 0.5);
    o.normalize();
    b.n.push(o.x, o.y, o.z);
    // a frond's rib is drawn across its quadrant: rotUV lays it along the card
    // seg = [a, b]: this card shows only that stretch of the rib (a frond laid
    // along its curve in pieces, one picture end to end, 2026-10-13)
    if (rotUV && seg) b.u.push(u0 + (seg[0] + (sy + 0.5) * (seg[1] - seg[0])) * 0.5, v0 + (sx + 0.5) * 0.5);
    else if (rotUV) b.u.push(u0 + (sy + 0.5) * 0.5, v0 + (sx + 0.5) * 0.5);
    else b.u.push(u0 + (sx + 0.5) * 0.5, v0 + (sy + 0.5) * 0.5);
    b.c.push(sway);
    const k = Math.min(1, Math.max(0, (dc - 0.25) / 0.75));
    b.s.push(0.42 + 0.58 * k * k * (3 - 2 * k));
  }
  b.i.push(base, base + 1, base + 2, base, base + 2, base + 3);
}

function randUnitPerp(d, r) {
  const a = new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5);
  return a.sub(d.clone().multiplyScalar(a.dot(d))).normalize();
}

function growBroadleaf(r, P) {
  const bark = new Builder(), leaf = new Builder();
  const tips = [];
  const H = P.height, maxDepth = P.depth;
  function branch(o, d, len, rad, depth, az) {
    const steps = depth === 0 ? 9 : Math.max(2, 5 - depth);
    const path = [];
    const p = o.clone(), dir = d.clone();
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      path.push({ p: p.clone(), r: Math.max(rad * (1 - t * (depth === 0 ? 0.55 : 0.8)), 0.012) });
      dir.addScaledVector(randUnitPerp(dir, r), P.kink * (depth === 0 ? 0.35 : 1));
      dir.y += (depth === 0 ? 0.04 : P.lift) - P.droop * t;
      dir.normalize();
      p.addScaledVector(dir, len / steps);
    }
    tube(bark, path, depth === 0 ? 9 : depth === 1 ? 6 : depth === 2 ? 4 : 3,
         depth === 0 ? 0 : 0.15 * depth, depth === 0 ? 0.12 : 0.3 + 0.25 * depth);
    if (depth >= P.leafFrom) tips.push(path);
    if (depth < maxDepth) {
      const kids = depth === 0 ? P.limbs : P.twigs;
      const from = depth === 0 ? P.crownStart : 0.3;
      for (let k = 0; k < kids; k++) {
        const t = from + (1 - from) * ((k + 0.5) / kids) * (0.92 + r() * 0.08);
        const fi = t * steps, i0 = Math.min(Math.floor(fi), steps - 1);
        const at = path[i0].p.clone().lerp(path[i0 + 1].p, fi - i0);
        const pd = path[i0 + 1].p.clone().sub(path[i0].p).normalize();
        az += GOLDEN + (r() - 0.5) * 0.4;
        const side = new THREE.Vector3(Math.cos(az), 0, Math.sin(az));
        side.sub(pd.clone().multiplyScalar(side.dot(pd))).normalize();
        const ang = P.spread[0] + r() * (P.spread[1] - P.spread[0]);
        const nd = pd.clone().multiplyScalar(Math.cos(ang)).addScaledVector(side, Math.sin(ang)).normalize();
        const nl = len * P.lenRatio * (1 - t * 0.45) * (0.8 + r() * 0.4);
        const nr = path[i0].r * P.radRatio;
        branch(at, nd, nl, nr, depth + 1, az * 1.7);
      }
    }
  }
  const lean = new THREE.Vector3((r() - 0.5) * 0.12, 1, (r() - 0.5) * 0.12).normalize();
  branch(new THREE.Vector3(0, -0.3, 0), lean, H * P.trunkFrac, P.trunkR, 0, r() * TAU);
  // BUTTRESSES (2026-10-10): a rainforest giant stands on fins of root that
  // run from a man's height up the trunk out across the floor; each is a
  // root swept from the trunk down and out, thick where it leaves the trunk
  if (P.buttress) {
    let az = r() * TAU;
    for (let k = 0; k < P.buttress; k++) {
      az += TAU / P.buttress + (r() - 0.5) * 0.5;
      const out = new THREE.Vector3(Math.cos(az), 0, Math.sin(az));
      const hb = H * (0.045 + r() * 0.03), reach = P.trunkR * (2.0 + r() * 1.3);
      const path = [];
      for (let s = 0; s <= 7; s++) {
        const t = s / 7, sweep = 1 - Math.pow(1 - t, 2.2);         // steep off the trunk, long along the floor
        const p = lean.clone().multiplyScalar(hb * (1 - t) - 0.3 * t).addScaledVector(out, P.trunkR * 0.7 + reach * sweep);
        path.push({ p, r: Math.max(P.trunkR * 0.5 * (1 - t * 0.8), 0.04) });
      }
      tube(bark, path, 5, 0, 0.05);
    }
  }
  if (P.leaves) {
    const crown = new THREE.Vector3();
    let nC = 0;
    for (const path of tips) for (const q of path) { crown.add(q.p); nC++; }
    crown.multiplyScalar(1 / Math.max(nC, 1));
    crown.r = 0.5;
    for (const path of tips) for (const q of path) crown.r = Math.max(crown.r, q.p.distanceTo(crown));
    // AN UMBRELLA, NOT A BALL (2026-10-05): an acacia's leaves lie in one flat
    // layer over its spread limbs, so the cards are pressed up into a thin
    // slab at the height of the highest twigs and turned to face the sky
    let topY = -Infinity;
    if (P.flat) for (const path of tips) for (const q of path) topY = Math.max(topY, q.p.y);
    for (const path of tips) {
      const n = P.cardsPer;
      for (let k = 0; k < n; k++) {
        const t = 0.35 + 0.65 * ((k + r()) / n);
        const fi = t * (path.length - 1), i0 = Math.min(Math.floor(fi), path.length - 2);
        const at = path[i0].p.clone().lerp(path[i0 + 1].p, fi - i0);
        at.add(new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(P.card * 0.5));
        if (P.flat) {
          // the slab sags a little toward its rim, as a real crown does
          const rim = Math.hypot(at.x - crown.x, at.z - crown.z) / Math.max(crown.r, 1);
          at.y = topY - r() * P.flat - rim * rim * P.flat * 0.8;
        }
        const nrm = P.flat ? new THREE.Vector3((r() - 0.5) * (P.tilt || 0.5), 1, (r() - 0.5) * (P.tilt || 0.5)).normalize()   // tilt: how far the cards lean off the sky
                           : new THREE.Vector3(r() - 0.5, r() * 0.8, r() - 0.5).normalize();
        const ax = randUnitPerp(nrm, r);
        const s = P.card * (0.75 + r() * 0.5);
        card(leaf, at, s, s, nrm, ax, Math.floor(r() * 4), crown, 1.0);
      }
    }
  }
  // LIANAS (2026-10-10): vines hang from the crown in a jungle, slack and
  // swaying, some to the floor, some cut off part way
  if (P.lianas && tips.length) {
    for (let k = 0; k < P.lianas; k++) {
      const tp = tips[Math.floor(r() * tips.length)];
      const top = tp[Math.min(tp.length - 1, 1 + Math.floor(r() * (tp.length - 1)))].p.clone();
      const bottom = r() < 0.6 ? -0.2 : top.y * (0.25 + r() * 0.4);
      const drift = new THREE.Vector3(r() - 0.5, 0, r() - 0.5).multiplyScalar(1.6);
      const path = [];
      for (let s = 0; s <= 10; s++) {
        const t = s / 10;
        const p = top.clone().addScaledVector(drift, Math.sin(Math.PI * t) * 0.6 + t * 0.4);
        p.y = top.y + (bottom - top.y) * t;
        path.push({ p, r: 0.028 + r() * 0.012 });
      }
      tube(bark, path, 4, 0.35, 0.8);
    }
  }
  return { bark: bark.geometry(true), leaf: P.leaves ? leaf.geometry(true) : null };
}

function growPine(r, P) {
  const bark = new Builder(), leaf = new Builder();
  const H = P.height;
  const lean = new THREE.Vector3((r() - 0.5) * 0.05, 1, (r() - 0.5) * 0.05).normalize();
  const path = [];
  for (let s = 0; s <= 10; s++) {
    const t = s / 10;
    // a redwood is a column, not a cone, and flares into its roots
    const flare = P.flare ? 1 + (P.flare - 1) * Math.max(0, 1 - s / 1.6) : 1;
    path.push({ p: lean.clone().multiplyScalar(-0.3 + H * t), r: Math.max(P.trunkR * (1 - t * (P.taper || 0.97)) * flare, 0.015) });
  }
  tube(bark, path, 8, 0, 0.25);
  const crown = lean.clone().multiplyScalar(H * 0.55);
  const y0 = H * P.crownStart, whorls = Math.round((H - y0) / P.whorlGap);
  let az = r() * TAU;
  for (let w = 0; w <= whorls; w++) {
    const t = w / Math.max(whorls, 1);
    const y = y0 + (H * 0.97 - y0) * t;
    const L = (P.branchLen * Math.pow(1 - t, 0.85) + 0.35) * (0.85 + r() * 0.3);
    const k = P.perWhorl - (t > 0.75 ? 2 : 0);
    for (let i = 0; i < k; i++) {
      az += TAU / k + (r() - 0.5) * 0.5;
      const droop = P.droop * (0.6 + r() * 0.8);
      const d = new THREE.Vector3(Math.cos(az), -droop, Math.sin(az)).normalize();
      const o = lean.clone().multiplyScalar(y);
      const bp = [];
      const p = o.clone(), dd = d.clone();
      for (let s = 0; s <= 2; s++) {
        bp.push({ p: p.clone(), r: Math.max(0.05 * (1 - t * 0.6) * (1 - s / 2.2), 0.008) });
        dd.y += 0.09; dd.normalize();
        p.addScaledVector(dd, L / 2);
      }
      // the wood stops inside the foliage: a bare stick past the needles
      // read as a coat-hanger
      // (2026-10-17) and it stops well inside: the first quarter of every
      // branch was bare wood, so each trunk wore rings of sticks
      const wood = bp.map((q, s) => ({ p: bp[0].p.clone().lerp(q.p, 0.55), r: q.r }));
      tube(bark, wood, 3, 0.2, 0.7);
      // needle sprays laid along the branch from the trunk out, crossed planes each
      // this whorl's own crown: the trunk at its height, as wide as its branches
      // FULLER CROWNS (2026-10-17): two flat planes per spray read as a fern
      // frond from below and left the trunk showing from above, a forest of
      // toothpicks. The sprays start at the trunk, sit closer, are larger
      // inside, and the inner ones carry a third plane tilted the other way,
      // so a branch has depth from the side
      const cw = o.clone(); cw.r = L + 0.4;
      const sprays = Math.max(2, Math.round(L / 0.8));
      for (let s = 0; s < sprays; s++) {
        const tt = 0.06 + 0.94 * ((s + 0.5) / sprays);
        const at = bp[0].p.clone().lerp(bp[2].p, tt);
        const ax = bp[2].p.clone().sub(bp[0].p).normalize();
        const w2 = P.card * (1.15 - tt * 0.4) * (0.9 + r() * 0.2);
        const nUp = new THREE.Vector3(0, 1, 0).sub(ax.clone().multiplyScalar(ax.y)).normalize();
        card(leaf, at, w2, w2 * 1.15, nUp, ax, Math.floor(r() * 4), cw, 0.7 + tt * 0.3);
        const side = new THREE.Vector3().crossVectors(ax, nUp).normalize();
        const nSide = side.clone().lerp(nUp, 0.35).normalize();
        card(leaf, at, w2 * 0.85, w2, nSide, ax, Math.floor(r() * 4), cw, 0.7 + tt * 0.3);
        if (tt < 0.6) card(leaf, at, w2 * 0.8, w2 * 0.95, side.negate().lerp(nUp, 0.35).normalize(), ax, Math.floor(r() * 4), cw, 0.7 + tt * 0.3);
      }
    }
  }
  // the leader at the very top
  const top = lean.clone().multiplyScalar(H * 0.98);
  crown.r = H * 0.5;
  card(leaf, top, P.card * 0.7, P.card * 1.1, new THREE.Vector3(1, 0, 0), lean, 0, crown, 1.0);
  card(leaf, top, P.card * 0.7, P.card * 1.1, new THREE.Vector3(0, 0, 1), lean, 1, crown, 1.0);
  return { bark: bark.geometry(true), leaf: leaf.geometry(true) };
}

// A BAMBOO CLUMP (2026-10-08): "a samurai walks through a bamboo forest in the
// rain" grew an oak wood. Bamboo is a clump of tall, thin, glossy green culms
// ringed at every node, bare below and arching outward at the top under
// sprays of slender drooping leaves.
function growBamboo(r, P) {
  const bark = new Builder(), leaf = new Builder();
  const n = P.culms;
  for (let c = 0; c < n; c++) {
    const a = r() * TAU, d = Math.sqrt(r()) * 0.75;
    const base = new THREE.Vector3(Math.cos(a) * d, -0.2, Math.sin(a) * d);
    const H = P.height * (0.65 + r() * 0.35), R0 = 0.035 + r() * 0.03;
    const out = new THREE.Vector3(Math.cos(a), 0, Math.sin(a)).multiplyScalar(0.06 + r() * 0.08);
    const path = [];
    const segs = Math.max(8, Math.round(H / 0.42));
    const at = (t) => base.clone().add(new THREE.Vector3(0, H * t, 0)).addScaledVector(out, H * t * t * 1.4);
    for (let i = 0; i <= segs; i++) {
      const t = i / segs, node = i % 1 === 0 && i > 0 && i < segs;
      path.push({ p: at(t), r: R0 * (1 - t * 0.55) * (node && i % 2 === 0 ? 1.12 : 1) });
    }
    tube(bark, path, 6, 0, 0.35);
    // leaf sprays on the upper half, reaching out and drooping
    const crown = at(0.8); crown.r = H * 0.25;
    for (let k = 0; k < 9; k++) {
      const t = 0.45 + r() * 0.52, p0 = at(t);
      const az = r() * TAU, dir = new THREE.Vector3(Math.cos(az), -0.25 - r() * 0.3, Math.sin(az)).normalize();
      const w2 = P.card * (0.8 + r() * 0.5);
      const ctr = p0.clone().addScaledVector(dir, w2 * 0.5);
      const nUp = new THREE.Vector3(0, 1, 0).sub(dir.clone().multiplyScalar(dir.y)).normalize();
      card(leaf, ctr, w2 * 0.7, w2, nUp, dir, Math.floor(r() * 4), crown, 0.6 + t * 0.4, true);
      const nS = new THREE.Vector3().crossVectors(dir, nUp).normalize().lerp(nUp, 0.4).normalize();
      card(leaf, ctr, w2 * 0.55, w2, nS, dir, Math.floor(r() * 4), crown, 0.6 + t * 0.4, true);
    }
  }
  return { bark: bark.geometry(true), leaf: leaf.geometry(true) };
}

function growPalm(r, P) {
  const bark = new Builder(), leaf = new Builder();
  const H = P.height;
  const bend = new THREE.Vector3(Math.cos(r() * TAU), 0, Math.sin(r() * TAU)).multiplyScalar(H * (0.12 + r() * 0.12));
  const path = [];
  for (let s = 0; s <= 16; s++) {
    const t = s / 16;
    const p = new THREE.Vector3(0, -0.3 + H * t, 0).addScaledVector(bend, t * t);
    // the ringed trunk of a palm
    path.push({ p, r: P.trunkR * (1 - t * 0.35) * (s % 2 ? 0.94 : 1.0) });
  }
  tube(bark, path, 8, 0, 0.35);
  const top = path[path.length - 1].p;
  const crown = top.clone();
  crown.r = P.frondLen;
  const fronds = P.fronds;
  for (let f = 0; f < fronds; f++) {
    const az = (f / fronds) * TAU + r() * 0.4;
    const dir = new THREE.Vector3(Math.cos(az), 0.35 + r() * 0.5, Math.sin(az)).normalize();
    const segs = 5;
    let prev = top.clone();
    const d = dir.clone();
    const L = P.frondLen * (0.8 + r() * 0.35);
    for (let s = 0; s < segs; s++) {
      d.y -= 0.22; d.normalize();
      const next = prev.clone().addScaledVector(d, L / segs);
      const mid = prev.clone().lerp(next, 0.5);
      const side = new THREE.Vector3(-d.z, 0, d.x).normalize();
      const nrm = new THREE.Vector3().crossVectors(d, side).normalize();
      if (nrm.y < 0) nrm.negate();
      // a frond is a V of two cards along its rib, tilted either way, so it
      // reads from the side and from above, and in the distance pictures.
      // ONE FROND, END TO END (2026-10-13): every segment showed the whole
      // frond picture, five overlapping, and a crown read as a lumpy
      // broadleaf (a pirate's island looked like acacias); each segment now
      // shows its own stretch of one frond, leaflets running unbroken to the tip
      const fw = P.frondW;
      for (const tilt of [0.5, -0.5]) {
        const nk = nrm.clone().applyAxisAngle(d, tilt);
        card(leaf, mid, fw * 0.8, L / segs * 1.04, nk, d.clone(), f % 4, crown, 0.4 + s / segs, true, [s / segs, (s + 1) / segs]);
      }
      prev = next;
    }
  }
  return { bark: bark.geometry(true), leaf: leaf.geometry(true) };
}

function growBush(r, P) {
  const bark = new Builder(), leaf = new Builder();
  const crown = new THREE.Vector3(0, P.height * 0.45, 0);
  crown.r = P.height * 0.75;
  const stems = 5 + Math.floor(r() * 4);
  for (let s = 0; s < stems; s++) {
    const az = r() * TAU;
    const d = new THREE.Vector3(Math.cos(az) * 0.5, 1, Math.sin(az) * 0.5).normalize();
    const path = [];
    for (let k = 0; k <= 3; k++) path.push({ p: d.clone().multiplyScalar(P.height * 0.85 * k / 3).add(new THREE.Vector3(0, -0.1, 0)), r: 0.03 * (1 - k / 3.5) });
    tube(bark, path, 4, 0.1, 0.6);
  }
  const n = P.cards;
  for (let k = 0; k < n; k++) {
    const u = r() * TAU, v = Math.acos(1 - r() * 1.2);
    const rr = P.height * 0.55 * (0.55 + r() * 0.45);
    const at = new THREE.Vector3(Math.sin(v) * Math.cos(u) * rr * 1.25, P.height * 0.4 + Math.cos(v) * rr * 0.8, Math.sin(v) * Math.sin(u) * rr * 1.25);
    const nrm = at.clone().sub(crown).normalize().lerp(new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5), 0.6).normalize();
    const s = P.card * (0.7 + r() * 0.6);
    card(leaf, at, s, s, nrm, randUnitPerp(nrm, r), Math.floor(r() * 4), crown, 0.6);
  }
  return { bark: bark.geometry(true), leaf: leaf.geometry(true) };
}

// ── stone, cactus, crystal (2026-10-01): the forest's detail for every world ─
// a 3D value noise from the variant's own seed
function noise3(r) {
  const P = new Uint8Array(512);
  for (let i = 0; i < 256; i++) P[i] = i;
  for (let i = 255; i > 0; i--) { const j = Math.floor(r() * (i + 1)); const t = P[i]; P[i] = P[j]; P[j] = t; }
  for (let i = 0; i < 256; i++) P[i + 256] = P[i];
  const h = (x, y, z) => P[(P[(P[x & 255] + y) & 255] + z) & 255] / 127.5 - 1;
  const s = t => t * t * (3 - 2 * t);
  return (x, y, z) => {
    const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
    const u = s(x - xi), v = s(y - yi), w = s(z - zi);
    const l = (a, b, t) => a + (b - a) * t;
    return l(l(l(h(xi, yi, zi), h(xi + 1, yi, zi), u), l(h(xi, yi + 1, zi), h(xi + 1, yi + 1, zi), u), v),
             l(l(h(xi, yi, zi + 1), h(xi + 1, yi, zi + 1), u), l(h(xi, yi + 1, zi + 1), h(xi + 1, yi + 1, zi + 1), u), v), w);
  };
}

// a rock: a displaced sphere, flattened where it sits, with a few facets cut
// in so it reads as stone and not as a potato; strata for canyon country
function growRock(r, P) {
  const n3 = noise3(r);
  const g = new THREE.IcosahedronGeometry(1, P.detail || 4);
  const pos = g.attributes.position;
  const sx = P.size * (0.8 + r() * 0.5), sy = P.size * P.flat * (0.7 + r() * 0.5), sz = P.size * (0.8 + r() * 0.5);
  const cuts = [];
  for (let c = 0; c < (P.facets || 5); c++) {
    const nrm = new THREE.Vector3(r() - 0.5, r() * 0.8 - 0.2, r() - 0.5).normalize();
    cuts.push([nrm, 0.62 + r() * 0.25]);
  }
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // (2026-10-15) the finer two octaves crumpled a fine icosphere into folds
    // (adjacent faces up to opposite): the photographed normal map carries the
    // fine relief, the mesh only the form
    let d = 1 + 0.32 * n3(v.x * 1.6 + 7, v.y * 1.6, v.z * 1.6) + 0.08 * n3(v.x * 4.5, v.y * 4.5 + 3, v.z * 4.5)
              + 0.015 * n3(v.x * 11, v.y * 11, v.z * 11 + 5);
    if (P.strata) d += 0.05 * Math.sin(v.y * P.strata * 6.0 + n3(v.x * 2, 0, v.z * 2) * 2);
    v.multiplyScalar(d);
    // (2026-10-15) a soft cut: clamped hard to the plane, the cut's edge ran
    // along the triangles in a saw-tooth that a snow cap picked out tooth by
    // tooth; the last tenth eases into the plane, so the edge is a worn arris
    for (const [nrm, k] of cuts) { const e = v.dot(nrm), k0 = k - 0.1;
      if (e > k0) v.addScaledVector(nrm, k0 + 0.1 * Math.tanh((e - k0) / 0.1) - e); }
    v.set(v.x * sx, v.y * sy, v.z * sz);
    // seated in the ground. (2026-10-15) squashed to 15% the base folded over
    // itself and the folds shaded as dark teeth along every boulder's foot;
    // what lies under the ground line is hidden anyway, so it is only eased
    if (v.y < -sy * 0.25) v.y = -sy * 0.25 + (v.y + sy * 0.25) * 0.6;
    pos.setXYZ(i, v.x, v.y + sy * 0.2, v.z);
  }
  g.computeVertexNormals();
  // STONE, NOT A GEM (2026-10-14): the icosphere comes unwelded, so every
  // triangle shaded flat and a boulder read as a cut low-poly jewel. Each
  // corner now takes the mean of the faces meeting there that lie within
  // fifty degrees of its own, so the weathered surface rounds off and the
  // cleavage cuts keep their crisp edges.
  {
    const nr = g.attributes.normal, faces = new Map(), cos50 = Math.cos(65 * Math.PI / 180);
    const key = i => Math.round(pos.getX(i) * 1e4) + ',' + Math.round(pos.getY(i) * 1e4) + ',' + Math.round(pos.getZ(i) * 1e4);
    const keys = new Array(pos.count);
    for (let i = 0; i < pos.count; i++) { const k = keys[i] = key(i); let l = faces.get(k); if (!l) faces.set(k, l = []); l.push(nr.getX(i), nr.getY(i), nr.getZ(i)); }
    const out = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      const l = faces.get(keys[i]), ox = nr.getX(i), oy = nr.getY(i), oz = nr.getZ(i);
      let sx2 = 0, sy2 = 0, sz2 = 0;
      for (let j = 0; j < l.length; j += 3) if (l[j] * ox + l[j + 1] * oy + l[j + 2] * oz > cos50) { sx2 += l[j]; sy2 += l[j + 1]; sz2 += l[j + 2]; }
      const len = Math.hypot(sx2, sy2, sz2) || 1;
      out[i * 3] = sx2 / len; out[i * 3 + 1] = sy2 / len; out[i * 3 + 2] = sz2 / len;
    }
    nr.array.set(out); nr.needsUpdate = true;
  }
  const n = pos.count;
  g.setAttribute('sway', new THREE.Float32BufferAttribute(new Float32Array(n), 1));
  const sh = new Float32Array(n);
  for (let i = 0; i < n; i++) sh[i] = 0.7 + 0.3 * Math.min(1, Math.max(0, (pos.getY(i) + sy * 0.2) / (sy * 0.8)));
  g.setAttribute('shade', new THREE.Float32BufferAttribute(sh, 1));
  return { bark: g, leaf: null };
}

// a saguaro: a ribbed column with arms that turn up
function growCactus(r, P) {
  const bark = new Builder();
  const ribs = 12;
  const column = (path, rad) => {
    const base = bark.vc;
    const sides = ribs * 2;
    for (let k = 0; k < path.length; k++) {
      const pk = path[k].p, t = k / (path.length - 1);
      const tipR = rad * (t > 0.9 ? Math.sqrt(Math.max(0, 1 - (t - 0.9) / 0.1)) * 0.9 + 0.1 : 1);
      for (let s = 0; s <= sides; s++) {
        const a = (s / sides) * TAU;
        // A RIBBED COLUMN, NOT A PIPE (2026-10-10): at nine per cent the ribs
        // vanished at any distance; deeper, and sharp at the crest
        const cr = Math.cos(a * ribs), rib = 1 + 0.16 * (Math.sign(cr) * Math.pow(Math.abs(cr), 0.6));
        const ca = Math.cos(a), sa = Math.sin(a);
        const dir = path[k].d;
        // a frame around the column's own direction
        const nx = new THREE.Vector3(1, 0, 0); if (Math.abs(dir.x) > 0.9) nx.set(0, 0, 1);
        const N = nx.sub(dir.clone().multiplyScalar(nx.dot(dir))).normalize(), B = new THREE.Vector3().crossVectors(dir, N);
        const ox = (N.x * ca + B.x * sa), oy = (N.y * ca + B.y * sa), oz = (N.z * ca + B.z * sa);
        bark.p.push(pk.x + ox * tipR * rib, pk.y + oy * tipR * rib, pk.z + oz * tipR * rib);
        bark.n.push(ox, oy, oz); bark.u.push(s / sides, t * 3); bark.c.push(0.05);
        bark.s.push(0.72 + 0.28 * (0.5 + 0.5 * Math.cos(a * ribs)));
      }
    }
    const row = sides + 1;
    for (let k = 0; k < path.length - 1; k++) for (let s = 0; s < sides; s++) {
      const a = base + k * row + s, c = a + row;
      bark.i.push(a, c, a + 1, a + 1, c, c + 1);
    }
  };
  const H = P.height, R0 = P.r;
  const main = [];
  for (let k = 0; k <= 12; k++) main.push({ p: new THREE.Vector3(0, -0.2 + H * k / 12, 0), d: new THREE.Vector3(0, 1, 0) });
  column(main, R0);
  const arms = P.arms;
  for (let a = 0; a < arms; a++) {
    const az = r() * TAU, y0 = H * (0.35 + r() * 0.3), out = R0 * (2.2 + r() * 1.2), up = H * (0.25 + r() * 0.25);
    const arm = [];
    const dirOut = new THREE.Vector3(Math.cos(az), 0, Math.sin(az));
    for (let k = 0; k <= 10; k++) {
      const t = k / 10;
      const bend = Math.min(1, t * 1.8);
      const p = new THREE.Vector3(0, y0, 0).addScaledVector(dirOut, out * Math.sin(bend * Math.PI / 2))
        .add(new THREE.Vector3(0, Math.max(0, t - 0.35) / 0.65 * up, 0));
      const d = dirOut.clone().multiplyScalar(Math.cos(bend * Math.PI / 2) + 0.05).add(new THREE.Vector3(0, Math.sin(bend * Math.PI / 2), 0)).normalize();
      arm.push({ p, d });
    }
    column(arm, R0 * 0.62);
  }
  return { bark: bark.geometry(), leaf: null };
}

// a crystal cluster: hexagonal prisms with pointed ends, leaning out
function growCrystal(r, P) {
  const parts = [];
  const n = 4 + Math.floor(r() * 5);
  for (let i = 0; i < n; i++) {
    const h = P.size * (0.6 + r() * 1.2), w = h * (0.12 + r() * 0.08);
    const c = new THREE.CylinderGeometry(w, w, h, 6, 1); c.translate(0, h / 2, 0);
    const tip = new THREE.ConeGeometry(w, w * 2.4, 6); tip.translate(0, h + w * 1.2, 0);
    const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler((r() - 0.5) * 0.9, r() * TAU, (r() - 0.5) * 0.9));
    m.setPosition((r() - 0.5) * P.size * 0.3, -0.1, (r() - 0.5) * P.size * 0.3);
    parts.push(c.toNonIndexed().applyMatrix4(m), tip.toNonIndexed().applyMatrix4(m));
  }
  const g = mergeAll(parts);
  const cnt = g.attributes.position.count;
  g.setAttribute('sway', new THREE.Float32BufferAttribute(new Float32Array(cnt), 1));
  g.setAttribute('shade', new THREE.Float32BufferAttribute(new Float32Array(cnt).fill(1), 1));
  return { bark: g, leaf: null };
}
function mergeAll(gs) {
  let total = 0; for (const g of gs) total += g.attributes.position.count;
  const p = new Float32Array(total * 3), nm = new Float32Array(total * 3), uv = new Float32Array(total * 2);
  let o = 0;
  for (const g of gs) {
    g.computeVertexNormals();
    p.set(g.attributes.position.array, o * 3); nm.set(g.attributes.normal.array, o * 3);
    if (g.attributes.uv) uv.set(g.attributes.uv.array, o * 2);
    o += g.attributes.position.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(p, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(nm, 3));
  out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  const idx = []; for (let i = 0; i < total; i++) idx.push(i); out.setIndex(idx);
  return out;
}

// kelp: a few stalks rising from the seabed, fronds all the way up
function growKelp(r, P) {
  const bark = new Builder(), leaf = new Builder();
  // kelp is lit along its length, not shaded like a tree's crown
  const crown = new THREE.Vector3(0, P.height * 0.5, 0); crown.r = 0.35;
  const strands = 3 + Math.floor(r() * 3);
  for (let s = 0; s < strands; s++) {
    const ox = (r() - 0.5) * 0.8, oz = (r() - 0.5) * 0.8;
    const H = P.height * (0.6 + r() * 0.5);
    const lean = new THREE.Vector3((r() - 0.5) * 0.5, 1, (r() - 0.5) * 0.5).normalize();
    const path = [];
    for (let k = 0; k <= 8; k++) {
      const t = k / 8;
      const p = new THREE.Vector3(ox, -0.1, oz).addScaledVector(lean, H * t);
      p.x += Math.sin(t * 3.1 + s) * 0.35 * t; p.z += Math.cos(t * 2.7 + s) * 0.3 * t;
      path.push({ p, r: 0.035 * (1 - t * 0.6) });
    }
    tube(bark, path, 3, 0.2, 1.0);
    for (let k = 1; k < path.length; k++) {
      const t = k / (path.length - 1);
      const ax = path[k].p.clone().sub(path[k - 1].p).normalize();
      for (const side of [0, 1]) {
        const a = r() * TAU;
        const nrm = new THREE.Vector3(Math.cos(a), 0, Math.sin(a));
        nrm.sub(ax.clone().multiplyScalar(nrm.dot(ax))).normalize();
        card(leaf, path[k].p, P.card * (0.9 + r() * 0.4), P.card * 1.6, nrm, ax, Math.floor(r() * 4), crown, 0.5 + 0.5 * t, true);
      }
    }
  }
  return { bark: bark.geometry(), leaf: leaf.geometry() };
}

const KINDS = {
  kelp: (r) => ({ grow: growKelp, height: 5 + r() * 5, card: 1.0 }),
  coral: (r) => ({ grow: growBroadleaf, height: 4.5 + r() * 2.5, trunkFrac: 0.3, trunkR: 0.22, depth: 3,
    limbs: 6, twigs: 3, crownStart: 0.15, spread: [0.45, 0.95], lenRatio: 0.85, radRatio: 0.72,
    kink: 0.3, lift: 0.12, droop: 0, leafFrom: 9, leaves: false, cardsPer: 0, card: 1 }),
  coral2: (r) => ({ grow: growBroadleaf, height: 3.2 + r() * 1.8, trunkFrac: 0.25, trunkR: 0.26, depth: 2,
    limbs: 8, twigs: 4, crownStart: 0.1, spread: [0.3, 0.8], lenRatio: 0.95, radRatio: 0.78,
    kink: 0.2, lift: 0.2, droop: 0, leafFrom: 9, leaves: false, cardsPer: 0, card: 1 }),
  rock: (r) => ({ grow: growRock, size: 0.9 + r() * 0.8, flat: 0.6, facets: 5, detail: 4 }),
  boulder: (r) => ({ grow: growRock, size: 2.2 + r() * 1.6, flat: 0.55, facets: 6, detail: 6 }),
  mesa: (r) => ({ grow: growRock, size: 4 + r() * 3, flat: 0.9, facets: 7, detail: 6, strata: 2.5 }),
  cactus: (r) => ({ grow: growCactus, height: 4.5 + r() * 3.5, r: 0.3 + r() * 0.08, arms: Math.floor(r() * 4) }),
  crystal: (r) => ({ grow: growCrystal, size: 1.4 + r() * 1.2 }),
  broadleaf: (r) => ({ grow: growBroadleaf, height: 9 + r() * 6, trunkFrac: 0.5, trunkR: 0.28 + r() * 0.1, depth: 3,
    limbs: 6 + Math.floor(r() * 3), twigs: 4, crownStart: 0.42, spread: [0.55, 1.05], lenRatio: 0.62, radRatio: 0.55,
    kink: 0.16, lift: 0.07, droop: 0.05, leafFrom: 2, leaves: true, cardsPer: 5, card: 1.5 }),
  oak: (r) => ({ grow: growBroadleaf, height: 8 + r() * 4, trunkFrac: 0.38, trunkR: 0.42 + r() * 0.12, depth: 3,
    limbs: 7, twigs: 4, crownStart: 0.35, spread: [0.85, 1.35], lenRatio: 0.78, radRatio: 0.55,
    kink: 0.24, lift: 0.02, droop: 0.06, leafFrom: 2, leaves: true, cardsPer: 5, card: 1.7 }),
  // an apple tree (2026-10-12): short, a low wide crown on a stout trunk, pruned open
  apple: (r) => ({ grow: growBroadleaf, height: 4.4 + r() * 1.2, trunkFrac: 0.3, trunkR: 0.17 + r() * 0.04, depth: 3,
    limbs: 6, twigs: 4, crownStart: 0.3, spread: [0.9, 1.4], lenRatio: 0.8, radRatio: 0.55,
    kink: 0.22, lift: 0.04, droop: 0.1, leafFrom: 2, leaves: true, cardsPer: 5, card: 0.9 }),
  birch: (r) => ({ grow: growBroadleaf, height: 11 + r() * 5, trunkFrac: 0.7, trunkR: 0.18 + r() * 0.05, depth: 3,
    limbs: 7, twigs: 3, crownStart: 0.45, spread: [0.35, 0.75], lenRatio: 0.45, radRatio: 0.5,
    kink: 0.12, lift: 0.04, droop: 0.12, leafFrom: 2, leaves: true, cardsPer: 5, card: 1.2 }),
  pine: (r) => ({ grow: growPine, height: 13 + r() * 9, trunkR: 0.3 + r() * 0.1, crownStart: 0.28 + r() * 0.12,
    whorlGap: 1.05, branchLen: 3.4 + r() * 0.8, perWhorl: 6, droop: 0.22, card: 1.6 }),
  spruce: (r) => ({ grow: growPine, height: 16 + r() * 8, trunkR: 0.32 + r() * 0.08, crownStart: 0.12,
    whorlGap: 0.95, branchLen: 3.0 + r() * 0.6, perWhorl: 6, droop: 0.38, card: 1.45 }),
  // A REDWOOD (2026-10-07): "a towering redwood forest" grew oaks you could
  // see over. A coast redwood is a red-barked column forty to sixty metres
  // tall, bare for half its height, flared at the foot, with short drooping
  // boughs in a narrow crown far overhead.
  redwood: (r) => ({ grow: growPine, height: 40 + r() * 18, trunkR: 1.25 + r() * 0.5, taper: 0.82, flare: 1.45,
    crownStart: 0.48 + r() * 0.1, whorlGap: 1.5, branchLen: 3.4 + r() * 1.1, perWhorl: 5, droop: 0.32, card: 2.0 }),
  bamboo: (r) => ({ grow: growBamboo, height: 9 + r() * 5, culms: 9 + Math.floor(r() * 6), card: 1.5 }),
  palm: (r) => ({ grow: growPalm, height: 8 + r() * 5, trunkR: 0.22, fronds: 11 + Math.floor(r() * 4), frondLen: 4.6, frondW: 2.2 }),
  dead: (r) => ({ grow: growBroadleaf, height: 7 + r() * 5, trunkFrac: 0.55, trunkR: 0.24 + r() * 0.1, depth: 3,
    limbs: 5, twigs: 3, crownStart: 0.4, spread: [0.6, 1.2], lenRatio: 0.6, radRatio: 0.5,
    kink: 0.38, lift: 0.05, droop: 0.04, leafFrom: 9, leaves: false, cardsPer: 0, card: 1 }),
  bush: (r) => ({ grow: growBush, height: 1.1 + r() * 0.8, cards: 46, card: 0.75 }),
  // THE RAINFOREST (2026-10-10): "a dense jungle" grew a temperate wood. An
  // emergent kapok stands thirty metres and more on buttress roots, its
  // trunk bare to a wide high crown; the canopy trees under it are hung with
  // lianas; the floor is ferns, grown as a palm with no stem
  kapok: (r) => ({ grow: growBroadleaf, height: 28 + r() * 10, trunkFrac: 0.72, trunkR: 0.75 + r() * 0.25, depth: 3,
    limbs: 6, twigs: 4, crownStart: 0.78, spread: [0.95, 1.35], lenRatio: 0.85, radRatio: 0.5,
    // (2026-10-17) a layered dome several metres deep, cards tilted to show from below:
    // at a 1.2 m slab of sky-facing cards it was a pancake seen edge-on from the floor
    kink: 0.14, lift: 0.06, droop: 0.03, leafFrom: 2, leaves: true, cardsPer: 9, card: 2.5, flat: 3.0, tilt: 1.5,
    buttress: 5 + Math.floor(r() * 3), lianas: 5 + Math.floor(r() * 4) }),
  canopy: (r) => ({ grow: growBroadleaf, height: 14 + r() * 7, trunkFrac: 0.6, trunkR: 0.34 + r() * 0.1, depth: 3,
    limbs: 6 + Math.floor(r() * 3), twigs: 4, crownStart: 0.55, spread: [0.6, 1.1], lenRatio: 0.7, radRatio: 0.55,
    kink: 0.18, lift: 0.06, droop: 0.06, leafFrom: 2, leaves: true, cardsPer: 6, card: 1.7,
    buttress: r() < 0.5 ? 3 : 0, lianas: 3 + Math.floor(r() * 4) }),
  // (the stem starts 0.3 m under the soil, so a fern's height is mostly buried)
  fern: (r) => ({ grow: growPalm, height: 0.45 + r() * 0.12, trunkR: 0.03, fronds: 12 + Math.floor(r() * 6), frondLen: 1.5 + r() * 0.7, frondW: 0.62 }),
  // the savanna's tree: a short trunk that forks low into limbs reaching out
  // and up, under one flat umbrella of leaves wider than the tree is tall
  acacia: (r) => ({ grow: growBroadleaf, height: 7 + r() * 3, trunkFrac: 0.34, trunkR: 0.24 + r() * 0.08, depth: 3,
    limbs: 4 + Math.floor(r() * 2), twigs: 4, crownStart: 0.6, spread: [0.75, 1.1], lenRatio: 0.95, radRatio: 0.6,
    kink: 0.2, lift: 0.1, droop: 0.02, leafFrom: 2, leaves: true, cardsPer: 7, card: 1.5, flat: 0.75 }),
};

// ── materials ──────────────────────────────────────────────────────────────
// opts.live: wind and the near/far dissolve (the trees in the world);
// opts.foliage: one normal for both faces of a card, and light through it
// CROSS-FADE BY COVERAGE (2026-10-21). The user: "still some work to do with pixelation". The
// near trees and their far cards changed over through a screen-door dither, a checkerboard of
// discarded pixels; with nothing temporal to smooth it, a whole band of every forest was a
// stippled mesh. When the scene is multisampled (o.a2c) the hand-over is written as alpha
// and alpha-to-coverage spreads it over each pixel's samples, which the resolve turns into
// a smooth fade. Without multisampling the dither stays, as before.
let _A2C = false;
function patchTree(mat, U, opts) {
  const live = !!opts.live, fol = !!opts.foliage, tri = !!opts.triplanar;
  if (live && _A2C) { mat.alphaToCoverage = true; mat.defines = Object.assign({}, mat.defines, { FS_A2C: '' }); }
  const triN = tri && mat.userData.triN ? mat.userData.triN : null;
  mat.onBeforeCompile = (sh) => {
    if (triN) sh.uniforms.uTriN = { value: triN };
    sh.uniforms.uWind = U.wind;
    sh.uniforms.uNear = U.near;
    sh.uniforms.uSunDir = U.sunDir;
    sh.uniforms.uSunCol = U.sunCol;
    sh.uniforms.uSnow = U.snow;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute float sway;
        attribute float shade;
        uniform float uWind;
        varying vec3 vBase;
        varying vec3 vWPos;
        varying vec3 vWN;
        varying vec3 vObjP;
        varying vec3 vObjN;
        varying float vShade;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>
        vShade = shade;
        vObjP = position; vObjN = objectNormal;
        {
          #ifdef USE_INSTANCING
            mat4 im = modelMatrix * instanceMatrix;
          #else
            mat4 im = modelMatrix;
          #endif
          vBase = (im * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
          ${live ? `
          float ph = vBase.x * 0.31 + vBase.z * 0.23;
          float hgt = max(position.y, 0.0);
          float bend = sway * (0.035 + 0.012 * hgt) * (sin(uWind * 1.6 + ph) + 0.4 * sin(uWind * 3.7 + ph * 2.1));
          float flutter = sway * sway * 0.05 * sin(uWind * 9.0 + position.x * 3.0 + position.z * 2.0 + ph);
          transformed.x += bend + flutter;
          transformed.z += bend * 0.6 - flutter * 0.5;
          transformed.y += flutter * 0.4;` : ''}
          vWPos = (im * vec4(transformed, 1.0)).xyz;
          vWN = normalize(mat3(im) * objectNormal);
        }`);
    let fs = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uNear;
        uniform vec3 uSunDir, uSunCol;
        uniform float uSnow;
        varying vec3 vBase;
        varying vec3 vWPos;
        varying vec3 vWN;
        varying vec3 vObjP;
        varying vec3 vObjN;
        varying float vShade;
        ${triN ? 'uniform sampler2D uTriN;' : ''}
        float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
        float _fsFade = 1.0;`)
      .replace('#include <map_fragment>', (tri ? `
        #ifdef USE_MAP
        {
          // triplanar: stone is textured by where it is, not by UVs it lacks
          // (in the world's frame when it carries relief, so colour and relief agree)
          ${triN ? `vec3 bw = pow(abs(normalize(vWN)), vec3(4.0)); bw /= (bw.x + bw.y + bw.z + 1e-5);
          vec3 tp = vWPos * 0.3;` : `vec3 bw = pow(abs(normalize(vObjN)), vec3(4.0)); bw /= (bw.x + bw.y + bw.z + 1e-5);
          vec3 tp = vObjP * 0.45;`}
          vec4 tx = texture2D(map, tp.yz) * bw.x + texture2D(map, tp.xz) * bw.y + texture2D(map, tp.xy) * bw.z;
          diffuseColor *= tx;
          ${mat.userData.desat ? 'diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.299, 0.587, 0.114))), ' + mat.userData.desat.toFixed(2) + ');' : ''}
        }
        #endif` : `#include <map_fragment>`) + `
        diffuseColor.rgb *= vShade;
        {
          // snow settles on whatever faces up, in a snowy world
          float sn = uSnow * smoothstep(0.38, 0.78, normalize(vWN).y + 0.08 * sin(vWPos.x * 3.1) * cos(vWPos.z * 2.7));
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.9, 0.93, 0.98), sn);
        }`);
    if (live) {
      fs = fs.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        {
          float d = distance(vBase.xz, cameraPosition.xz);
          float f = smoothstep(uNear, uNear * 0.82, d);   // 1 near, 0 past the band
          // and nothing grows in the lens: leaves and twigs within a few
          // metres of the camera dissolve, so a chase camera behind the hero
          // never films the inside of a crown
          // (stone is solid: a rock dissolving into a screen door beside you
          // reads as a fault, and a camera does not film the inside of one)
          ${tri ? '' : 'f *= smoothstep(1.6, 3.6, distance(vWPos, cameraPosition));'}
          #ifdef FS_A2C
            _fsFade = f; if (f < 0.02) discard;
          #else
            if (ign(gl_FragCoord.xy) > f) discard;
          #endif
        }`).replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
        #ifdef FS_A2C
          diffuseColor.a *= _fsFade;
        #endif`);
    }
    if (fol) {
      fs = fs
        .replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
          normal = normalize(vNormal);           // both faces of a leaf face out of the crown
          nonPerturbedNormal = normal;
          {
            // ...but the side turned away from the light is the leaf's
            // underside: seen from below a crown is darker than from above
            float facing = dot(normal, normalize(vViewPosition));
            diffuseColor.rgb *= mix(0.55, 1.0, smoothstep(-0.55, 0.15, facing));
          }`)
        .replace('#include <opaque_fragment>', `{
            // light through the leaf: the sun behind a crown lights it from within
            vec3 Vw = normalize(cameraPosition - vWPos);
            float bl = pow(max(dot(-Vw, uSunDir), 0.0), 3.0);
            outgoingLight += diffuseColor.rgb * uSunCol * bl * 0.6 * vShade;
          }
          #include <opaque_fragment>`);
    }
    if (!fol && !tri) {
      // SKY UNDER THE CROWN (2026-10-05): a trunk in its own crown's shade went
      // black at a few metres; under a real tree the open sky still reaches
      // the bark from the sides, a little and cool. A small sky term so a
      // shaded trunk keeps its bark.
      fs = fs.replace('#include <opaque_fragment>', `outgoingLight += diffuseColor.rgb * vec3(0.16, 0.18, 0.21);
          #include <opaque_fragment>`);
    }
    if (triN) {
      // the rock's relief, projected three ways in world space and bent into
      // the shading normal (view space): cracks and ledges catch the light
      fs = fs.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          vec3 bwN = pow(abs(normalize(vWN)), vec3(4.0)); bwN /= (bwN.x + bwN.y + bwN.z + 1e-5);
          vec3 tq = vWPos * 0.3;
          vec2 nx = texture2D(uTriN, tq.zy).xy * 2.0 - 1.0;
          vec2 ny = texture2D(uTriN, tq.xz).xy * 2.0 - 1.0;
          vec2 nz = texture2D(uTriN, tq.xy).xy * 2.0 - 1.0;
          vec3 off = bwN.x * vec3(0.0, nx.y, nx.x) + bwN.y * vec3(ny.x, 0.0, ny.y) + bwN.z * vec3(nz.x, nz.y, 0.0);
          normal = normalize(normal + (viewMatrix * vec4(off, 0.0)).xyz * 0.9);
        }`);
    }
    sh.fragmentShader = fs;
  };
  mat.customProgramCacheKey = () => 'flora-' + (live ? 'L' : 'B') + (fol ? 'F' : 'W') + (tri ? 'T' : '') + (triN ? 'N' : '') + (mat.userData.desat ? 'G' : '');
}

const STONE = new Set(['rock', 'boulder', 'mesa']);
function makeMaterials(kind, leafHSL, barkTex, barkN, seed, U, extra = {}) {
  if (STONE.has(kind) || kind === 'cactus' || kind === 'crystal') {
    let m;
    if (STONE.has(kind)) {
      // with a photographed rock the tint only steers its hue: at full
      // strength a canyon's red multiplied the photo into smooth red plastic
      const _tint = (extra.rockTint || new THREE.Color(0x8a8580)).clone();
      if (extra.rockTex) _tint.lerp(new THREE.Color(0xffffff), 0.42);
      m = new THREE.MeshStandardMaterial({ map: extra.rockTex || null, color: _tint, roughness: 0.92 });
      // the relief rides the same three-way projection as the colour (an
      // icosphere's own UVs would scatter it), read in patchTree
      // (2026-10-22) not enumerable: a texture in userData was JSON-serialised (its whole image) by every
      // clone(), seconds of boot in every world with stone, and the copy got a JSON imitation, not a texture
      if (extra.rockN) Object.defineProperty(m.userData, 'triN', { value: extra.rockN, enumerable: false, writable: true, configurable: true });
      if (extra.greyRock) m.userData.desat = 0.88;          // the moon's stone is grey
    } else if (kind === 'cactus') {
      // the skin: each of the twelve ribs lighter at its crest than in its
      // valley, with a row of pale areoles and their spines along the crest
      const cv = document.createElement('canvas'); cv.width = cv.height = 256;
      const g = cv.getContext('2d'), RB = 12, rw = 256 / RB;
      const cr = mulberry((seed >>> 0) + 17);
      for (let k = 0; k < RB; k++) {
        const x0 = k * rw, gr = g.createLinearGradient(x0, 0, x0 + rw, 0);
        gr.addColorStop(0, '#2c4527'); gr.addColorStop(0.5, '#6f8f5c'); gr.addColorStop(1, '#2c4527');
        g.fillStyle = gr; g.fillRect(x0, 0, rw, 256);
        for (let y = 4 + cr() * 8; y < 256; y += 14 + cr() * 6) {
          const cx = x0 + rw / 2;
          g.strokeStyle = 'rgba(230,220,190,0.55)'; g.lineWidth = 0.8;
          for (let s = 0; s < 6; s++) { const an = s / 6 * Math.PI * 2 + cr(); g.beginPath(); g.moveTo(cx, y); g.lineTo(cx + Math.cos(an) * 5, y + Math.sin(an) * 5); g.stroke(); }
          g.fillStyle = '#d9cfae'; g.beginPath(); g.arc(cx, y, 1.6, 0, Math.PI * 2); g.fill();
        }
      }
      const ct = new THREE.CanvasTexture(cv); ct.colorSpace = THREE.SRGBColorSpace;
      ct.wrapS = ct.wrapT = THREE.RepeatWrapping; ct.anisotropy = 4;
      m = new THREE.MeshStandardMaterial({ map: ct, color: 0xc2cdb2, roughness: 0.68 });
    } else {
      const c = extra.crystalTint || new THREE.Color(0x8fd8ff);
      m = new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 0.55, roughness: 0.18, metalness: 0.1 });
    }
    m.userData.noAutoTex = true;
    patchTree(m, U, { live: true, triplanar: STONE.has(kind) });
    return { bark: m, leaf: null };
  }
  const barkTint = kind === 'birch' ? new THREE.Color(0xe8e4dc) : kind === 'dead' ? new THREE.Color(0x9c8f84)
    : kind === 'redwood' ? new THREE.Color(0xa87866)
    : kind === 'bamboo' ? new THREE.Color(0x7f9a3e)
    // (2026-10-17) a rainforest trunk is wet and mossed, grey-green and dark:
    // the bark photo's own light tan in tropical sun read as a birch wood
    : (kind === 'kapok' || kind === 'canopy') ? new THREE.Color(0x8f9a7a)
    : kind === 'coral' ? (extra.coralTint || new THREE.Color(0xff7a8a)) : kind === 'coral2' ? (extra.coralTint2 || new THREE.Color(0xffa64a))
    : kind === 'kelp' ? new THREE.Color(0x5a6b2a) : new THREE.Color(0xffffff);
  const bark = new THREE.MeshStandardMaterial({ map: barkTex, normalMap: barkN, color: barkTint, roughness: 0.95 });
  if (kind === 'birch' || kind === 'coral' || kind === 'coral2' || kind === 'kelp') { bark.map = null; bark.roughness = 0.75; }
  if (kind === 'bamboo') { bark.map = null; bark.normalMap = null; bark.roughness = 0.42; }   // a glossy culm, no bark
  if (kind === 'coral' || kind === 'coral2') { bark.emissive = barkTint.clone().multiplyScalar(0.25); bark.normalMap = null; }
  // A DRAWN WORLD'S TREES ARE DRAWN (2026-10-21): a cartoon knight walked under trunks of
  // photographed bark, the one thing that read as a photo in the picture. In a drawn look a
  // trunk is painted: one warm colour of its own kind, no photo, no relief
  if (extra.drawn && bark.map) {
    bark.map = null; bark.normalMap = null; bark.roughness = 0.88;
    bark.color.set(kind === 'redwood' ? 0xa0583c : kind === 'dead' ? 0x8a7a6c : (kind === 'kapok' || kind === 'canopy') ? 0x7a7a52
      : kind === 'pine' || kind === 'spruce' ? 0x8a5a3c : 0x93623e);
  }
  bark.userData.noAutoTex = true;
  patchTree(bark, U, { live: true });
  let leaf = null;
  if (kind !== 'dead') {
    const ak = kind === 'pine' || kind === 'spruce' ? 'pine' : (kind === 'palm' || kind === 'kelp' || kind === 'fern') ? 'palm' : 'broad';
    // matte, and only half the sky's reflection: foliage is a scatterer,
    // and a glossy card under an open sky read as frosted
    // a conifer does not turn with the season: in an autumn world its needles stay green (2026-10-13)
    const lh = (ak === 'pine' && leafHSL && leafHSL.h < 0.16 && leafHSL.s > 0.5) ? { h: 0.33, s: 0.4, l: 0.17 } : leafHSL;
    leaf = new THREE.MeshStandardMaterial({
      map: foliageAtlas(ak, lh, seed), alphaTest: 0.42, side: THREE.DoubleSide,
      roughness: 1.0, metalness: 0.0, envMapIntensity: 0.45,
    });
    leaf.alphaToCoverage = true;
    leaf.userData.noAutoTex = true;
    patchTree(leaf, U, { live: true, foliage: true });
  }
  return { bark, leaf };
}

// ── impostors ──────────────────────────────────────────────────────────────
const VIEWS = 8, CELL_W = 256, CELL_H = 384;

function bakeImpostors(renderer, variants, lightRig) {
  const rows = variants.length;
  const rt = new THREE.WebGLRenderTarget(CELL_W * VIEWS, CELL_H * rows, {
    type: THREE.HalfFloatType, samples: 4,
    minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true,
  });
  const sc = new THREE.Scene();
  for (const l of lightRig.lights) sc.add(l);
  if (lightRig.environment) { sc.environment = lightRig.environment; sc.environmentIntensity = lightRig.environmentIntensity ?? 1; }
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
  const prevRT = renderer.getRenderTarget();
  const prevClear = renderer.getClearColor(new THREE.Color()), prevAlpha = renderer.getClearAlpha();
  const prevAuto = renderer.autoClear;
  const prevTM = renderer.toneMapping;
  renderer.setClearColor(0x000000, 0);
  renderer.setRenderTarget(rt);
  renderer.clear(true, true, true);
  renderer.autoClear = false;
  const frames = [];
  variants.forEach((v, row) => {
    const grp = new THREE.Group();
    const bm = new THREE.Mesh(v.bark, v.matsBake.bark); grp.add(bm);
    if (v.leaf) grp.add(new THREE.Mesh(v.leaf, v.matsBake.leaf));
    sc.add(grp);
    const box = new THREE.Box3().setFromObject(grp);
    const hw = Math.max(Math.abs(box.min.x), box.max.x, Math.abs(box.min.z), box.max.z) * 1.04;
    const hTop = box.max.y * 1.03, hBot = Math.min(box.min.y, 0);
    // the cell's aspect is fixed; the frame fits the taller of width and height
    const fh = Math.max(hTop - hBot, hw * 2 * CELL_H / CELL_W);
    const fw = fh * CELL_W / CELL_H;
    cam.left = -fw / 2; cam.right = fw / 2; cam.top = fh; cam.bottom = 0;
    cam.updateProjectionMatrix();
    for (let k = 0; k < VIEWS; k++) {
      const a = (k / VIEWS) * TAU;
      // a level gaze: the camera sits at the base and the frame rises from it
      cam.position.set(Math.sin(a) * 60, hBot, Math.cos(a) * 60);
      cam.lookAt(0, hBot, 0);
      rt.viewport.set(k * CELL_W, row * CELL_H, CELL_W, CELL_H);
      rt.scissor.set(k * CELL_W, row * CELL_H, CELL_W, CELL_H);
      rt.scissorTest = true;
      renderer.setRenderTarget(rt);
      renderer.render(sc, cam);
    }
    frames.push({ w: fw, h: fh, base: hBot });
    sc.remove(grp);
  });
  rt.scissorTest = false;
  rt.viewport.set(0, 0, CELL_W * VIEWS, CELL_H * rows);
  renderer.autoClear = prevAuto;
  renderer.setRenderTarget(prevRT);
  renderer.setClearColor(prevClear, prevAlpha);
  renderer.toneMapping = prevTM;
  for (const l of lightRig.lights) sc.remove(l);
  return { tex: rt.texture, rt, frames, rows };
}

function farMaterial(atlas, row, U) {
  const m = new THREE.MeshBasicMaterial({ map: atlas.tex, alphaTest: 0.5, side: THREE.DoubleSide, fog: true });
  m.alphaToCoverage = true;
  if (_A2C) m.defines = Object.assign({}, m.defines, { FS_A2C: '' });
  m.userData.noAutoTex = true;
  const fr = atlas.frames[row];
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWind = U.wind;
    sh.uniforms.uNear = U.near;
    sh.uniforms.uRow = { value: row };
    sh.uniforms.uRows = { value: atlas.rows };
    sh.uniforms.uFrame = { value: new THREE.Vector2(fr.w, fr.h) };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        attribute vec4 iPos;   // x y z scale
        attribute float iYaw;
        uniform float uWind, uRow, uRows;
        uniform vec2 uFrame;
        varying vec3 vBase;
        varying vec2 vCell;`)
      .replace('#include <uv_vertex>', `#include <uv_vertex>
        {
          vec3 base = iPos.xyz;
          vec3 toCam = cameraPosition - base;
          float az = atan(toCam.x, toCam.z) - iYaw;
          float fk = mod(floor(az / 6.2831853 * ${VIEWS}.0 + 0.5), ${VIEWS}.0);
          vCell = vec2(fk, uRow);
          vMapUv = vec2((fk + uv.x) / ${VIEWS}.0, (uRow + uv.y) / uRows);
        }`)
      .replace('#include <begin_vertex>', `
        vec3 base = iPos.xyz;
        vBase = base;
        vec3 toCam = normalize(vec3(cameraPosition.x - base.x, 0.0, cameraPosition.z - base.z));
        vec3 right = vec3(toCam.z, 0.0, -toCam.x);
        float ph = base.x * 0.31 + base.z * 0.23;
        vec3 transformed = base
          + right * (position.x * uFrame.x * iPos.w)
          + vec3(0.0, position.y * uFrame.y * iPos.w, 0.0);
        transformed.x += position.y * 0.025 * iPos.w * sin(uWind * 1.6 + ph);
        transformed.z += position.y * 0.015 * iPos.w * sin(uWind * 1.6 + ph);`)
      .replace('#include <project_vertex>', `
        vec4 mvPosition = viewMatrix * vec4(transformed, 1.0);
        gl_Position = projectionMatrix * mvPosition;`)
      .replace('#include <worldpos_vertex>', '');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uNear;
        varying vec3 vBase;
        float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
        float _fsFade = 1.0;`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        {
          float d = distance(vBase.xz, cameraPosition.xz);
          float f = smoothstep(uNear, uNear * 0.82, d);   // the near tree's share
          #ifdef FS_A2C
            _fsFade = 1.0 - f; if (_fsFade < 0.02) discard;
          #else
            if (ign(gl_FragCoord.xy) <= f) discard;          // its complement
          #endif
        }`)
      .replace('#include <alphatest_fragment>', `#include <alphatest_fragment>
        #ifdef FS_A2C
          diffuseColor.a *= _fsFade;
        #endif`)
      // (2026-10-20) a forest climbing the far ranges takes the ranges' own
      // aerial perspective (main.js.tpl's skyline): under the full haze each
      // tier of trees on a slope was a pale ragged band across darker rock
      .replace('#include <fog_fragment>', `
        #ifdef USE_FOG
          #ifdef FOG_EXP2
            float fogFactor = 1.0 - exp(- fogDensity * fogDensity * vFogDepth * vFogDepth);
          #else
            float fogFactor = smoothstep(fogNear, fogFar, vFogDepth);
          #endif
          ${(typeof window !== 'undefined' && window.__thickFog) ? '' : 'fogFactor *= mix(1.0, 0.62 * (1.0 - 0.4 * smoothstep(15.0, 180.0, vBase.y)), smoothstep(4.0, 24.0, vBase.y));'}
          gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, fogFactor);
        #endif`);
  };
  // (2026-11-15) thick fog swallows the far forest whole: "in the fog" stood a ring of pale cut-out
  // pines on the hills above a white bank, their tops let off the haze like a clear day's ranges
  m.customProgramCacheKey = () => 'flora-far-' + row + ((typeof window !== 'undefined' && window.__thickFog) ? '-thick' : '');
  return m;
}

function farGeometry(list) {
  // list: Float32Array [x, y, z, scale, yaw] * n
  const n = list.length / 5;
  const q = new THREE.PlaneGeometry(1, 1);
  q.translate(0, 0.5, 0);
  const g = new THREE.InstancedBufferGeometry();
  g.index = q.index;
  g.setAttribute('position', q.getAttribute('position'));
  g.setAttribute('uv', q.getAttribute('uv'));
  g.setAttribute('normal', q.getAttribute('normal'));
  const pos = new Float32Array(n * 4), yaw = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    pos[i * 4] = list[i * 5]; pos[i * 4 + 1] = list[i * 5 + 1]; pos[i * 4 + 2] = list[i * 5 + 2];
    pos[i * 4 + 3] = list[i * 5 + 3]; yaw[i] = list[i * 5 + 4];
  }
  g.setAttribute('iPos', new THREE.InstancedBufferAttribute(pos, 4));
  g.setAttribute('iYaw', new THREE.InstancedBufferAttribute(yaw, 1));
  g.instanceCount = n;
  return g;
}

// ── the forest ─────────────────────────────────────────────────────────────
// opts:
//   renderer, scene, seed, kinds: [{kind, weight}], leaf: {h,s,l},
//   barkTex, barkN, lightRig: {lights: [cloned lights], environment, environmentIntensity},
//   windU: {value}, near: metres, variants: per kind,
//   trees: Float32Array [x, y, z, scale, yaw, kindIndex] * n (kindIndex into kinds)
//   shadows: bool
// returns { update(camera), count, kindsOf, dispose }
export function plantForest(o) {
  _A2C = !!o.a2c;
  const U = { wind: o.windU || { value: 0 }, near: { value: o.near || 50 },
              sunDir: { value: (o.sunDir || new THREE.Vector3(0.4, 0.8, 0.3)).clone().normalize() },
              sunCol: { value: o.sunCol || new THREE.Color(1, 0.95, 0.85) },
              snow: { value: o.snow || 0 } };
  const rng = mulberry(o.seed >>> 0);
  const kinds = o.kinds;
  const varPer = o.variants || 3;
  // grow the variants
  const variants = [];   // {kind, ki, bark, leaf, mats, matsBake}
  kinds.forEach((K, ki) => {
    const mats = makeMaterials(K.as || K.kind, o.leaf, o.barkTex, o.barkN, (o.seed + ki * 97) >>> 0, U, o);
    const matsBake = {
      bark: mats.bark.clone(),
      leaf: mats.leaf ? new THREE.MeshStandardMaterial({ map: mats.leaf.map, alphaTest: 0.42, side: THREE.DoubleSide, roughness: 1.0, envMapIntensity: 0.45 }) : null,
    };
    if (mats.bark.userData.triN) Object.defineProperty(matsBake.bark.userData, 'triN', { value: mats.bark.userData.triN, enumerable: false, writable: true, configurable: true });
    patchTree(matsBake.bark, U, { triplanar: STONE.has(K.kind) });
    if (matsBake.leaf) patchTree(matsBake.leaf, U, { foliage: true });
    for (let v = 0; v < varPer; v++) {
      const vr = mulberry((o.seed + ki * 1013 + v * 7919) >>> 0);
      const P = KINDS[K.as || K.kind](vr);
      const geo = P.grow(vr, P);
      // A REEF IS MANY COLOURS (2026-10-16): every coral of a kind shared one
      // tint, so one seed's reef was a field of the same cyan. Each coral
      // variant takes its own hue from a reef's palette (its material cloned,
      // its program shared): pink, orange, violet, gold, red, a little teal
      let vm = mats, vb = matsBake;
      if (o.reef && (K.kind === 'coral' || K.kind === 'coral2') && mats && mats.bark) {
        const REEF = [0xff6f8a, 0xff9a3c, 0xb07cff, 0xf2c94c, 0xe2483e, 0xff8fc0, 0x5ad1c4, 0xffb070];
        const hc = new THREE.Color(REEF[(ki * 3 + v * 5 + (o.seed >>> 0)) % REEF.length]);
        const keepPatch = (src, dst) => { dst.onBeforeCompile = src.onBeforeCompile; dst.customProgramCacheKey = src.customProgramCacheKey; dst.userData = src.userData; return dst; };   // clone() drops the shader patch
        vm = Object.assign({}, mats, { bark: keepPatch(mats.bark, mats.bark.clone()) });
        vm.bark.color.copy(hc); if (vm.bark.emissive) vm.bark.emissive.copy(hc).multiplyScalar(0.25);
        if (matsBake && matsBake.bark) { vb = Object.assign({}, matsBake, { bark: keepPatch(matsBake.bark, matsBake.bark.clone()) }); if (vb.bark.color) vb.bark.color.copy(hc); }
      }
      variants.push({ kind: K.kind, ki, bark: geo.bark, leaf: geo.leaf, mats: vm, matsBake: vb, P });
    }
  });
  const atlas = bakeImpostors(o.renderer, variants, o.lightRig);
  // sort the trees into variants
  const T = o.trees, n = T.length / 6;
  const perVar = variants.map(() => []);
  const byKind = kinds.map((_, ki) => variants.map((v, vi) => v.ki === ki ? vi : -1).filter(x => x >= 0));
  for (let i = 0; i < n; i++) {
    const ki = T[i * 6 + 5] | 0;
    const opts = byKind[ki];
    const vi = opts[Math.floor(rng() * opts.length)];
    perVar[vi].push(T[i * 6], T[i * 6 + 1], T[i * 6 + 2], T[i * 6 + 3], T[i * 6 + 4]);
  }
  const group = new THREE.Group();
  group.name = 'flora';
  const far = [], near = [];
  const NEAR_CAP = o.nearCap || 900;
  variants.forEach((v, vi) => {
    const list = new Float32Array(perVar[vi]);
    if (!list.length) { far.push(null); near.push(null); return; }
    const fm = new THREE.Mesh(farGeometry(list), farMaterial(atlas, vi, U));
    fm.frustumCulled = false;
    fm.matrixAutoUpdate = false;
    group.add(fm);
    far.push(fm);
    const cap = Math.min(NEAR_CAP, list.length / 5);
    const nb = new THREE.InstancedMesh(v.bark, v.mats.bark, cap);
    nb.count = 0; nb.frustumCulled = false; nb.castShadow = !!o.shadows; nb.receiveShadow = true;
    if (list.length) nb.name = 'flora ' + v.kind;   // (2027-01-02) what grows is named, so the running game can say a reef has coral
    group.add(nb);
    let nl = null;
    if (v.leaf) {
      nl = new THREE.InstancedMesh(v.leaf, v.mats.leaf, cap);
      nl.count = 0; nl.frustumCulled = false; nl.castShadow = !!o.shadows; nl.receiveShadow = true;
      group.add(nl);
    }
    near.push({ bark: nb, leaf: nl, cap, list });
  });
  o.scene.add(group);
  // a coarse grid for the near query
  const CELL = 24;
  const grid = new Map();
  near.forEach((nr, vi) => {
    if (!nr) return;
    const L = nr.list;
    for (let i = 0; i < L.length / 5; i++) {
      const key = Math.floor(L[i * 5] / CELL) + ',' + Math.floor(L[i * 5 + 2] / CELL);
      let a = grid.get(key); if (!a) grid.set(key, a = []);
      a.push(vi, i);
    }
  });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), S = new THREE.Vector3(), V = new THREE.Vector3();
  const Yax = new THREE.Vector3(0, 1, 0);
  let lastX = 1e9, lastZ = 1e9;
  function update(camera) {
    const cx = camera.position.x, cz = camera.position.z;
    if ((cx - lastX) ** 2 + (cz - lastZ) ** 2 < 9) return;
    lastX = cx; lastZ = cz;
    const R = U.near.value + 4, R2 = R * R;
    for (const nr of near) if (nr) { nr.bark.count = 0; if (nr.leaf) nr.leaf.count = 0; }
    const gx0 = Math.floor((cx - R) / CELL), gx1 = Math.floor((cx + R) / CELL);
    const gz0 = Math.floor((cz - R) / CELL), gz1 = Math.floor((cz + R) / CELL);
    for (let gx = gx0; gx <= gx1; gx++) for (let gz = gz0; gz <= gz1; gz++) {
      const a = grid.get(gx + ',' + gz); if (!a) continue;
      for (let j = 0; j < a.length; j += 2) {
        const vi = a[j], i = a[j + 1], nr = near[vi], L = nr.list;
        const x = L[i * 5], z = L[i * 5 + 2];
        if ((x - cx) ** 2 + (z - cz) ** 2 > R2) continue;
        const c = nr.bark.count; if (c >= nr.cap) continue;
        const s = L[i * 5 + 3];
        Q.setFromAxisAngle(Yax, L[i * 5 + 4]);
        M.compose(V.set(x, L[i * 5 + 1], z), Q, S.set(s, s, s));
        nr.bark.setMatrixAt(c, M); nr.bark.count = c + 1;
        if (nr.leaf) { nr.leaf.setMatrixAt(c, M); nr.leaf.count = c + 1; }
      }
    }
    for (const nr of near) if (nr) {
      nr.bark.instanceMatrix.needsUpdate = true;
      if (nr.leaf) nr.leaf.instanceMatrix.needsUpdate = true;
    }
  }
  return {
    group, update, count: n, near: U.near,
    variants: variants.map(v => v.kind),
    tris: variants.map(v => {
      const c = g => g ? (g.index ? g.index.count : g.attributes.position.count) : 0;   // stone is not indexed
      return (c(v.bark) + c(v.leaf)) / 3;
    }),
  };
}

// the leaf colour for a world: its words first, then its ground
export function leafFor(words, groundHSL) {
  const w = (words || '').toLowerCase();
  // (2026-10-16) a harvest alone is not autumn: a lavender, honey or grape harvest is summer
  if (/autumn|fall\b|october|harvest (?:moon|festival)|maple/.test(w)) return { h: 0.07, s: 0.72, l: 0.42 };
  if (/cherry|blossom|sakura/.test(w)) return { h: 0.94, s: 0.55, l: 0.78 };
  if (/haunted|cursed|dead|graveyard|swamp|toxic/.test(w)) return { h: 0.2, s: 0.28, l: 0.24 };
  if (/jungle|rainforest|tropical/.test(w)) return { h: 0.3, s: 0.62, l: 0.3 };
  if (/snow|winter|frozen|arctic|ice/.test(w)) return { h: 0.38, s: 0.32, l: 0.17 };
  if (/pine|spruce|fir|conifer|taiga/.test(w)) return { h: 0.33, s: 0.42, l: 0.17 };
  if (groundHSL && groundHSL.h > 0.16 && groundHSL.h < 0.45 && groundHSL.s > 0.12) {
    return { h: groundHSL.h + 0.02, s: Math.min(0.62, groundHSL.s + 0.12), l: 0.22 };
  }
  return { h: 0.27, s: 0.46, l: 0.22 };
}

// which trees a world grows, weighted
export function kindsFor(arch, words) {
  const w = (words || '').toLowerCase();
  if (/palm|tropical|beach|island|oasis/.test(w)) return [{ kind: 'palm', weight: 0.8 }, { kind: 'bush', weight: 0.6 }];
  if (/birch/.test(w)) return [{ kind: 'birch', weight: 1 }, { kind: 'bush', weight: 0.5 }];
  if (/oak|orchard|meadow|farm|village/.test(w)) return [{ kind: 'oak', weight: 0.7 }, { kind: 'broadleaf', weight: 0.5 }, { kind: 'bush', weight: 0.7 }];
  if (arch === 'pine') return [{ kind: 'pine', weight: 0.7 }, { kind: 'spruce', weight: 0.5 }, { kind: 'bush', weight: 0.25 }];
  if (arch === 'dead') return [{ kind: 'dead', weight: 1 }, { kind: 'bush', weight: 0.15 }];
  // (2026-10-24) a palm among the spruces only where it is warm: the cypress draw is one in six of
  // every unnamed place, and "a wild canadian river" grew palms between its pines
  if (arch === 'cypress') return /swamp|bayou|marsh|tropic|desert|canyon|mars|volcan|mediterr|coast|beach|savann|jungle/.test(w)
    ? [{ kind: 'spruce', weight: 0.5 }, { kind: 'palm', weight: 0.3 }, { kind: 'bush', weight: 0.5 }]
    : [{ kind: 'spruce', weight: 0.5 }, { kind: 'broadleaf', weight: 0.35 }, { kind: 'bush', weight: 0.5 }];
  return [{ kind: 'broadleaf', weight: 0.7 }, { kind: 'oak', weight: 0.35 }, { kind: 'birch', weight: 0.2 }, { kind: 'bush', weight: 0.7 }];
}

// ── THE WORLD'S OWN GROWTH (2026-10-01) ────────────────────────────────────
// What stands on the land, for any sentence: the forest's detail, turned to
// whatever the place is. Words first (a desert has cacti and stone, the moon
// has rock to the horizon, a glacier is boulders under snow), the tree
// archetype the seed chose otherwise. dens scales the counts; snow settles
// on everything facing up.
export function biomeFor(words, arch, groundHSL) {
  const w = (words || '').toLowerCase();
  const has = re => re.test(w);
  const K = (...pairs) => pairs.map(([kind, weight, as]) => (as ? { kind, weight, as } : { kind, weight }));
  const T = (hex) => new THREE.Color(hex);
  const crystal = has(/crystal|gem|geode|amethyst/);
  const out = { snow: 0, rockTint: T(0x8a8580), crystalTint: T(0x8fd8ff), leaf: leafFor(w, groundHSL) };
  if (has(/underwater|undersea|ocean floor|reef|seabed|sea floor|coral|kelp|submarine|dolphin|abyss|scuba|deep blue|deep ocean|deep sea|humpback|whales? (?:song|shark)/)) {   // (scuba and whale words, 2026-10-11)
    // the sea: kelp and coral, stone on the bed; no land beyond (the water hides it)
    const hue = [0xff6f8a, 0xb07cff, 0xff9a3c, 0x5ad1c4][Math.abs(Math.round((w.length * 7919) % 4))];
    Object.assign(out, { kinds: K(['kelp', 0.6], ['coral', 0.6], ['coral2', 0.45], ['rock', 0.3]), dens: 0.55, underwater: true,
      rockTint: T(0x7a7466), coralTint: T(hue), coralTint2: T(0xffb070), leaf: { h: 0.19, s: 0.5, l: 0.24 } });
    return out;
  }
  // AN ALIEN WORLD GROWS ALIEN THINGS (2026-10-11): "an astronaut exploring an
  // alien planet with purple plants" stood on brown earth among grass and
  // gazanias. It grows branching, faintly glowing growths in violet and teal
  // (the reef's coral forms, on land), glassy crystals and dark stone.
  if (has(/\balien|xeno\w*|extraterrestrial|exoplanet|strange planet|other ?world|purple plants/)) {
    Object.assign(out, { kinds: K(['coral', 0.7], ['coral2', 0.55], ['crystal', 0.35], ['rock', 0.45], ['boulder', 0.15]), dens: 0.32,
      coralTint: T(0xa04dff), coralTint2: T(0x2fe0c8), crystalTint: T(0x7affd4), rockTint: T(0x4a3f5c), leaf: { h: 0.78, s: 0.5, l: 0.3 } });
    return out;
  }
  // A PARK IS PLANTED, NOT GROWN WILD (2026-10-22): a dog's sunny park stood in a pine forest.
  // A town park has broadleaf trees standing apart on mown lawns, a few bushes
  if (has(/\b(?:city |public |dog )?parks?\b|playgrounds?|picnic/) && !has(/\b(?:national|state|wildlife|safari|theme|amusement|skate|water) parks?\b/)) {
    Object.assign(out, { kinds: K(['oak', 0.7], ['broadleaf', 0.6], ['birch', 0.3], ['bush', 0.45]), dens: 0.2 });
    return out;
  }
  // A POLDER IS OPEN LAND (2026-10-26): "a miller ... on a sunny Dutch polder" stood ringed by a
  // pine forest. Holland is level pasture to the horizon: a few broadleaves round a farm, a hedge
  // of bushes, poplars far off; the willows along the ditches are the runtime's own (POLDER)
  if (has(/\b(polders?|dutch|holland|netherlands|frisian|friesland)\b/) && !has(/\b(city|amsterdam|rotterdam|streets?)\b/)) {
    Object.assign(out, { kinds: K(['broadleaf', 0.6], ['birch', 0.3], ['bush', 0.3]), dens: 0.008 });
    return out;
  }
  // CAPPADOCIA (2026-10-22): pale tuff valleys, scrub and a few poplars and orchards in
  // their floors; not a desert of cactus (the runtime raises the fairy chimneys)
  if (has(/cappadocia|kapadokya|g[oö]reme|fairy chimneys?/)) {
    Object.assign(out, { kinds: K(['bush', 0.7], ['broadleaf', 0.3], ['birch', 0.15], ['rock', 0.25]), dens: 0.16,
      rockTint: T(0xcbb8a0), leaf: { h: 0.2, s: 0.35, l: 0.32 } });
    return out;
  }
  // a salt marsh grows nothing taller than your knee, a bush on the higher ground far off (2026-11-04)
  if (has(/\b(salt ?marsh\w*|tidal marsh\w*|saltings|estuar\w*)\b/)) { Object.assign(out, { kinds: K(['bush', 0.5], ['rock', 0.06]), dens: 0.012, leaf: { h: 0.17, s: 0.26, l: 0.26 }, rockTint: T(0x6a665c) }); return out; }
  if (has(/\bmoon\b|lunar|asteroid|space|orbit|comet/)) Object.assign(out, { kinds: K(['rock', 1], ['boulder', 0.35], ...(crystal ? [['crystal', 0.15]] : [])), dens: 0.1, rockTint: T(0x8d8c8a),
    greyRock: has(/\bmoon\b|lunar|apollo/) && !has(/\bred\b|rust|frozen|\bice\b|icy/) });
  else if (has(/mars|red planet|martian/)) Object.assign(out, { kinds: K(['rock', 1], ['boulder', 0.4], ...(crystal ? [['crystal', 0.12]] : [])), dens: 0.1, rockTint: T(0xa0573a) });
  else if (has(/volcan|lava|magma|ash\b|obsidian/)) Object.assign(out, { kinds: K(['rock', 1], ['boulder', 0.4], ['dead', 0.2]), dens: 0.14, rockTint: T(0x3a3634), crystalTint: T(0xff7a3a) });
  // CHERRY BLOSSOM IS PINK (2026-10-16): "a samurai defends a mountain temple
  // ... as the sun sets over the cherry blossoms" fell to the mountain rule,
  // petals falling from green oaks and white birches. Where the sentence names
  // them, the trees are cherries in flower: spreading broadleaves in pink,
  // spaced like an orchard over the grass, a few dark pines among them
  else if (has(/cherry blossoms?|cherry trees?|sakura|hanami/)) Object.assign(out, { kinds: K(['broadleaf', 1], ['pine', 0.18], ['bush', 0.35], ['rock', 0.18]), dens: 0.42,
    leaf: { h: 0.94, s: 0.58, l: 0.8 } });
  // a basalt coast grows nothing tall: dark stone, moss, the odd tussock (2026-10-07)
  else if (has(/black sand|basalt|sea stacks?|reynisfjara|volcanic beach|iceland/)) Object.assign(out, { kinds: K(['rock', 1], ['boulder', 0.45], ['bush', 0.12]), dens: 0.07,
    rockTint: T(0x3c3c3e), leaf: { h: 0.24, s: 0.28, l: 0.2 }, island: has(/beach|coast|shore|sea|island|stacks?/) });
  // the high Himalaya: dark conifers thinning out over bare stone (2026-10-07)
  else if (has(/himalaya\w*|tibet\w*|nepal\w*|bhutan\w*|monaster(y|ies)|gompa/)) Object.assign(out, { kinds: K(['spruce', 0.45], ['pine', 0.3], ['rock', 0.6], ['boulder', 0.3], ['bush', 0.3]), dens: 0.28,
    rockTint: T(0x7a7670), leaf: { h: 0.33, s: 0.38, l: 0.16 } });
  // A FJORD IS SPRUCE AND BIRCH OVER GREY ROCK (2026-10-11): a viking's
  // norwegian fjord grew round oaks on its islands
  else if (has(/fjords?|norw\w*|vikings?|norse|scandinavia\w*|nordic/)) Object.assign(out, { kinds: K(['spruce', 0.8], ['pine', 0.35], ['birch', 0.3], ['rock', 0.45], ['boulder', 0.2]), dens: 0.6,
    rockTint: T(0x6f6d69), leaf: { h: 0.3, s: 0.36, l: 0.17 } });
  // THE ALPS (2026-10-11): a steam train through the swiss alps ran through
  // an oak wood on red earth; the Alps are spruce and larch, grey rock above
  else if (has(/\balps\b|alpine|swiss|switzerland|tyrol\w*|dolomit\w*|bavaria\w*/) && !has(/snow|winter|blizzard|frozen/)) Object.assign(out, { kinds: K(['spruce', 0.9], ['pine', 0.35], ['rock', 0.4], ['boulder', 0.2], ['bush', 0.2]), dens: 0.5,
    rockTint: T(0x8a8782), leaf: { h: 0.29, s: 0.42, l: 0.2 } });
  // AN AUTUMN WOOD TURNS (2026-10-13): "a fox explores an autumn forest" stood
  // in orange pines. In autumn the oaks, maples and birches colour; the few
  // pines among them keep their needles green (makeMaterials, below)
  else if (has(/autumn|\bfall\b|october|maples?|turning leaves/) && !has(/snow|winter|frozen/)) Object.assign(out, {
    kinds: K(['oak', 0.6], ['broadleaf', 0.75], ['birch', 0.35], ['pine', 0.18], ['bush', 0.7]), dens: 0.8 });
  // AN ORCHARD (2026-10-12): apple trees, and round it the oaks and hedges of farmland
  else if (has(/orchards?|apple trees?|apples?|cider/)) Object.assign(out, { kinds: K(['apple', 0.6], ['oak', 0.35], ['bush', 0.6]), dens: 0.35,
    leaf: { h: 0.27, s: 0.48, l: 0.24 } });
  // A HIGHLAND GLEN IS OPEN MOOR (2026-10-08): "a shepherd ... across a misty
  // scottish highland glen" grew a dense wood. A glen is bare hillside: heather,
  // bracken, grey stone and the odd boulder, hardly a tree
  else if (has(/highlands?|\bglens?\b|\bmoors?\b|moorland|heather|scottish/) && !has(/forest|woods?\b/)) Object.assign(out, { kinds: K(['bush', 0.7], ['rock', 0.6], ['boulder', 0.3], ['birch', 0.05]), dens: 0.06,
    rockTint: T(0x7c7a74), leaf: { h: 0.88, s: 0.22, l: 0.27 } });
  // THE NORTH WOODS (2026-10-24): a log drive on a canadian river grew palms and oaks. Canada,
  // Alaska, the taiga and the logging camps are spruce and pine with birch along the water
  else if (has(/canad\w*|quebec|ontario|yukon|alaska\w*|boreal|taiga|siberia\w*|lumberjacks?|log ?driv\w*|logging|sawmill/)) Object.assign(out, { kinds: K(['spruce', 0.85], ['pine', 0.5], ['birch', 0.3], ['bush', 0.45], ['rock', 0.15]), dens: 0.75,
    leaf: { h: 0.3, s: 0.36, l: 0.17 } });
  // THE YANGTZE DELTA (2026-10-24): an old chinese water town stood in a pine forest. Round it
  // are camphor and plane trees, clumps of bamboo and low shrubs, a soft broadleaf green
  else if (has(/jiangnan|suzhou|wuzhen|zhouzhuang|tongli|xitang|hangzhou|zhujiajiao|water ?town|chinese|china/)) Object.assign(out, { kinds: K(['broadleaf', 0.8], ['bamboo', 0.4], ['bush', 0.55], ['oak', 0.2]), dens: 0.45,
    leaf: { h: 0.27, s: 0.42, l: 0.24 } });
  else if (has(/bamboo/)) Object.assign(out, { kinds: K(['bamboo', 1], ['bush', 0.25], ['broadleaf', 0.12]), dens: 1.35, leaf: { h: 0.25, s: 0.5, l: 0.3 } });
  else if (has(/redwood|sequoia/)) Object.assign(out, { kinds: K(['redwood', 1], ['spruce', 0.18], ['bush', 0.9], ['rock', 0.06]), dens: 0.55,
    leaf: { h: 0.31, s: 0.42, l: 0.16 } });
  // THE OLD WORLD'S DESERT (2026-10-11): the pyramids of Giza stood (or would
  // have) in brown scrub under dead trees, and a Sahara grew cactus, which is
  // American. Sand and limestone, the odd boulder; date palms only by water.
  else if (has(/egypt\w*|giza|pyramids?|pharaoh\w*|sphinx|sahara|arabia\w*|bedouin|oasis/) && !has(/jungle|rainforest|maya\w*|aztec|inca|mexic\w*/)) Object.assign(out, {
    // (2026-10-29) an oasis is the one place a palm grows: the runtime's OASIS site plants them round
    // its pool, and the open dunes stay sand and stone (palms stood on every crest of the caravan's route)
    kinds: K(['rock', 1], ['boulder', 0.35], ...(has(/\bnile\b|river/) ? [['palm', 0.6]] : [])), dens: has(/\bnile\b/) ? 0.12 : has(/oasis/) ? 0.05 : 0.04,
    rockTint: T(0xb89a6e), leaf: { h: 0.2, s: 0.4, l: 0.28 } });
  else if (has(/canyon|mesa|badlands|butte/)) Object.assign(out, { kinds: K(['mesa', 0.25], ['rock', 0.8], ['boulder', 0.4], ['cactus', 0.15]), dens: 0.12, rockTint: T(0xb5643c) });
  // THE OLD WORLD'S DESERTS GROW NO CACTUS (2026-10-24): "a camel caravan crossing the Sahara" walked
  // past a saguaro. Cacti are American; the Sahara, Arabia and the Gobi are bare rock, dead scrub and sand
  else if (has(/sahara|arabia\w*|bedouin|camels?|caravans?|gobi|kalahari|namib\w*|tuareg|berber|morocc\w*/) && !has(/cactus|cacti|saguaro|arizona|mexic\w*|cowboy|western/)) Object.assign(out, { kinds: K(['rock', 0.8], ['boulder', 0.25], ['dead', 0.3], ['bush', 0.15]), dens: 0.08, rockTint: T(0xb8916a), leaf: { h: 0.14, s: 0.3, l: 0.3 } });
  else if (has(/desert|dune|sahara|wasteland|arid/)) Object.assign(out, { kinds: K(['cactus', 0.5], ['rock', 0.8], ['boulder', 0.2], ['dead', 0.25], ['bush', 0.2]), dens: 0.14, rockTint: T(0xb08a5e), leaf: { h: 0.16, s: 0.32, l: 0.3 } });
  // SEA ICE GROWS NOTHING (2026-10-11): a polar bear hunting seals on
  // drifting sea ice walked past a pine forest. The pack is ice and snow, a
  // hummock of pressure ice here and there, and not one tree.
  // (2026-10-24) Antarctica too: "a penguin sliding down an icy slope in Antarctica" stood in a pine wood
  else if (has(/sea ice|ice floes?|pack ice|polar bears?|arctic ocean|north pole|south pole|antarctic\w*|penguins?|icebergs?|ice shelf|seals? on/)) Object.assign(out, { kinds: K(['boulder', 0.5], ['rock', 0.3]), dens: 0.03, snow: 0.95,
    rockTint: T(0xcfdbe6) });
  else if (has(/glacier|tundra|ice field|polar/)) Object.assign(out, { kinds: K(['boulder', 0.6], ['rock', 1], ['spruce', 0.15]), dens: 0.16, snow: 0.85, rockTint: T(0x7d8794) });
  else if (has(/snow|arctic|frozen|winter|blizzard|frost/)) Object.assign(out, { kinds: K(['spruce', 0.6], ['pine', 0.5], ['rock', 0.35], ['boulder', 0.15]), dens: 0.75, snow: 0.75, rockTint: T(0x7d8794) });
  // THE SAVANNA (2026-10-05) fell through to the seed's archetype, which for
  // a dry ground colour was dead trees: a few flat-topped acacias standing
  // far apart over the grass, bush and red stone between them
  else if (has(/savann?ah?|serengeti|veld|safari|acacia/)) Object.assign(out, { kinds: K(['acacia', 0.7], ['bush', 0.45], ['rock', 0.25], ['boulder', 0.08], ['dead', 0.05]), dens: 0.14,
    rockTint: T(0x9a6a4a), leaf: { h: 0.2, s: 0.42, l: 0.21 } });
  // A JUNGLE IS LAYERED (2026-10-10): emergent kapoks on buttresses over a
  // canopy hung with lianas, palms in the gaps, and a floor of ferns (the
  // understory slot grows as fern), all in a deep wet green
  else if (has(/jungle|rainforest|rain forest|amazon\w*|tropical forest|maya\w*|cenotes?|yucat\w*|aztec\w*|guatemal\w*|belize/)) Object.assign(out, {   // (2026-10-25) the Maya lands too
    kinds: K(['kapok', 0.18], ['canopy', 1], ['palm', 0.5], ['broadleaf', 0.25], ['bush', 1.5, 'fern'], ['rock', 0.06]), dens: 1.35,
    leaf: { h: 0.3, s: 0.52, l: 0.25 } });
  // A NORTHERN COAST (2026-10-20): "a lighthouse keeper on a stormy island"
  // grew palms. Under a lighthouse, a storm or a north-Atlantic name the
  // island is wind-cut turf: heather and gorse, grey rock breaking through,
  // a boulder field, hardly a tree, and the sea all round
  // (2026-10-26) and a seal pup on a stormy beach: seals, puffins and gannets live on cold shores
  else if (has(/lighthouses?|storm\w*|gales?|scottish|scotland|hebrid\w*|orkney|shetland|irish|ireland|cornwall|cornish|welsh|wales|maine|newfoundland|north sea|atlantic|faroe\w*|brittany|breton|seals?|seal pups?|sea lions?|puffins?|gannets?|walrus\w*|selkies?/) && has(/island|\bisles?\b|islet|coast|shore|cliff|\bsea\b|\bbay\b|harbou?r|headland|beach\w*/)
           && !has(/tropical|palms?|lagoon|atoll|caribbean|hawai|polynesia|pirate|treasure|castaway/)) Object.assign(out, {
    kinds: K(['bush', 0.75], ['rock', 0.7], ['boulder', 0.35], ['birch', 0.03]), dens: 0.07,
    rockTint: T(0x77766f), leaf: has(/beach/) && !has(/island|cliff|headland|lighthouse|moor|heath/) ? { h: 0.2, s: 0.22, l: 0.34 } : { h: 0.86, s: 0.2, l: 0.26 },   // (2026-10-26) a beach grows dune grass, grey-green, not heather
    island: has(/island|\bisles?\b|islet|archipelago|coast|shore|cliff|headland|beach/) });
  else if (has(/beach|tropical|island|palm|lagoon|coast/)) Object.assign(out, { kinds: K(['palm', 0.8], ['bush', 0.5], ['rock', 0.3]), dens: 0.35, rockTint: T(0x9a8f80),
    // an island, a beach, a coast: the land ends at a shore and the sea runs on
    island: has(/island|\bisle\b|islet|atoll|lagoon|archipelago|castaway|shipwreck|beach|coast|shore/) });
  else if (has(/swamp|marsh|bayou|bog|toxic/)) Object.assign(out, { kinds: K(['dead', 0.6], ['broadleaf', 0.4], ['bush', 0.6], ['rock', 0.15]), dens: 0.6 });
  // OPEN GRASS IS OPEN (2026-10-07): "a bee in a sunny meadow" was a wood
  // with a path through it. A meadow, a prairie, a pasture is grass to the
  // horizon with the odd tree and hedge; a farm or a village keeps its copses.
  // FARMED COUNTRY IS OPEN (2026-10-07): a lavender field in Provence or a
  // Tuscan vineyard stood in a dense wood; the land round them is open, an
  // oak or an olive here and there, hedges and stone
  else if (has(/lavender|vineyards?|provence|tuscan|tuscany|olive groves?|tulip fields?|sunflower fields?|tea plantations?|wheat|kansas|great plains|cornfields?/) && !has(/forest|woods?\b/))
    Object.assign(out, { kinds: K(['oak', 0.5], ['bush', 0.7], ['broadleaf', 0.15], ['rock', 0.25]), dens: 0.08 });
  else if (has(/meadow|prairie|pasture|grassland|wildflower|field of/) && !has(/forest|wood|grove/)) Object.assign(out, { kinds: K(['oak', 0.55], ['bush', 0.7], ['broadleaf', 0.15], ['rock', 0.2]), dens: 0.07 });
  else if (has(/meadow|farm|village|plain|field|prairie|pasture|orchard/)) Object.assign(out, { kinds: K(['oak', 0.5], ['broadleaf', 0.3], ['bush', 0.8], ['rock', 0.25]), dens: 0.35 });
  else {
    out.kinds = kindsFor(arch, w).concat([{ kind: 'rock', weight: 0.15 }]);
    out.dens = arch === 'dead' ? 0.12 : arch === 'cypress' ? 0.45 : 1.0;
  }
  if (crystal && !out.kinds.some(k => k.kind === 'crystal')) out.kinds.push({ kind: 'crystal', weight: 0.25 });
  // (2026-12-10) AN ORCHARD ANYWHERE HAS ITS APPLE TREES: "six hives in an alpine orchard" took the Alps'
  // spruce and pine, which have no apple among them, and the orchard's rows stood empty. The apple is
  // there for the rows to plant, at a weight too small to scatter it through the forest
  if (has(/orchards?|apple trees?|cider/) && !out.kinds.some(k => k.kind === 'apple')) out.kinds.push({ kind: 'apple', weight: 0.02 });
  return out;
}

// THE SCULPTOR, LENT OUT (2026-10-02): the flagship's worldlet is plated
// metal, not land, so it takes no forest; it takes the stone. A sculpted rock
// as a plain geometry (position, normal, uv) for any runtime to merge.
// A FEW TREES, NOT A FOREST (2026-10-03): the factory's worldlet wants the
// adventure's grown trees on its faces, but a forest's far pictures face a
// world whose up is +Y and the worldlet has six ups. This hands over the
// grown variants and their (live, wind-swayed) materials; the caller places
// the instances. kinds: names from KINDS; leaf: {h, s, l}; perKind variants.
export function growVariants(o) {
  const U = { wind: o.wind || { value: 0 }, near: { value: o.near || 1e5 },
              sunDir: { value: (o.sunDir || new THREE.Vector3(0.4, 0.8, 0.3)).clone().normalize() },
              sunCol: { value: o.sunCol || new THREE.Color(1, 0.95, 0.85) }, snow: { value: 0 } };
  const out = [];
  o.kinds.forEach((kind, ki) => {
    const mats = makeMaterials(kind, o.leaf, o.barkTex || null, o.barkN || null, (o.seed + ki * 97) >>> 0, U, o);
    // without a bark sheet the trunk would take the tint alone (white): bark brown
    if (!o.barkTex && mats.bark && !mats.bark.map && !['birch', 'cactus', 'crystal', 'rock', 'boulder', 'mesa'].includes(kind))
      mats.bark.color.set(kind === 'dead' ? 0x5c514a : 0x5e4632);
    const pk = typeof o.perKind === 'object' ? (o.perKind[kind] || 1) : (o.perKind || 2);
    for (let v = 0; v < pk; v++) {
      const vr = mulberry((o.seed + ki * 1013 + v * 7919) >>> 0);
      const P = KINDS[kind](vr);
      const geo = P.grow(vr, P);
      out.push({ kind, bark: geo.bark, leaf: geo.leaf, mats, height: P.height || P.size || 1 });
    }
  });
  return { variants: out, U };
}

export function sculptStone(seed, opts = {}) {
  const r = mulberry(seed >>> 0);
  const g = growRock(r, { size: opts.size || 1, flat: opts.flat || 0.6, facets: opts.facets ?? 5,
                          detail: opts.detail ?? 3, strata: opts.strata }).bark;
  g.deleteAttribute('sway'); g.deleteAttribute('shade');
  return g;
}
