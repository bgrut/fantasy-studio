// VEHICLES BUILT IN CODE (2026-12-15). The library had no bicycle, bus, tank, helicopter, rocket, flying
// saucer or submarine, and with the image-to-3D engine away a sentence that named one got a stand-in or
// nothing. Hard-surface machines are what code builds best: each is authored here in metres, nose along
// +Z, standing on y = 0, with the parts that move (wheels, cranks, rotors, a propeller, a saucer's lamps)
// on their own pivots. Everything that does not move is merged by material, so a vehicle of two hundred
// parts draws as a dozen.
//   buildVehicle(kind, { paint, running, rider, upright, variant, seed }) -> THREE.Group
//   VEHICLE_SIZE[kind] = { h, len, w }   (metres, as built)
import * as THREE from 'three';
import { mergeGeometries } from '../vendor/jsm/utils/BufferGeometryUtils.js';

export const VEHICLE_SIZE = {
  bicycle: { h: 1.72, len: 1.78, w: 0.6 },
  bus: { h: 3.25, len: 10.6, w: 2.9 },
  tank: { h: 3.0, len: 9.4, w: 3.5 },
  helicopter: { h: 3.6, len: 11.6, w: 10.4 },
  rocket: { h: 13.2, len: 13.2, w: 4.2 },
  ufo: { h: 2.6, len: 7.2, w: 7.2 },
  submarine: { h: 3.9, len: 8.6, w: 3.6 },
  tractor: { h: 2.8, len: 4.2, w: 2.2 },
};
export const VEHICLE_KINDS = Object.keys(VEHICLE_SIZE);

// which built vehicle a name means, or null: "rescue helicopter", "flying saucers", "school bus"
export function vehicleKind(name) {
  const n = String(name || '').toLowerCase().replace(/_/g, ' ').trim();
  if (/\b(motor ?bikes?|motor ?cycles?|dirt ?bikes?|sports? ?bikes?|exercise bikes?|quad bikes?|(?:fish|water|fuel|gas|oil|propane|oxygen|air|septic|storage|think|scuba|diving|shark|turtle) tanks?|(?:bottle|toy|model|firework|pocket|water) rockets?)$/.test(n)) return null;
  if (/\b(helicopters?|gunships?|air ambulances?)$/.test(n)) return 'helicopter';
  if (/\b(bicycles?|bikes?|bmx|pushbikes?)$/.test(n)) return 'bicycle';
  if (/\b(bus|buses|minibus|minibuses|double[- ]deckers?)$/.test(n)) return 'bus';
  if (/\b(tanks?|panzers?)$/.test(n)) return 'tank';
  if (/\b(rockets?|rocket ?ships?)$/.test(n)) return 'rocket';
  if (/\b(ufos?|flying saucers?)$/.test(n)) return 'ufo';
  if (/\b(submarines?|submersibles?|u-?boats?|bathyscaphes?|mini-?subs?)$/.test(n)) return 'submarine';
  if (/\btractors?$/.test(n)) return 'tractor';
  return null;
}

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const UP = new THREE.Vector3(0, 1, 0);
const M = (o) => { const m = new THREE.MeshPhysicalMaterial(o); m.userData.noAutoTex = true; return m; };
const PAINT = (c, o) => M(Object.assign({ color: c, roughness: 0.3, metalness: 0.35, clearcoat: 0.9, clearcoatRoughness: 0.12 }, o || {}));
const GLOW = (c, k) => M({ color: c, emissive: c, emissiveIntensity: k || 2.5, roughness: 0.4 });
const GLASS = (c, op) => M({ color: c || 0x18222c, roughness: 0.06, metalness: 0.55, transparent: (op || 1) < 1, opacity: op || 1, depthWrite: (op || 1) >= 1 });

function kit(root) {
  const add = (geo, mat, x, y, z, par) => { const m = new THREE.Mesh(geo, mat); m.position.set(x || 0, y || 0, z || 0); m.castShadow = true; m.receiveShadow = true; (par || root).add(m); return m; };
  const strut = (a, b, r, mat, par, seg, r2) => { const d = new THREE.Vector3().subVectors(b, a), L = d.length();
    const m = add(new THREE.CylinderGeometry(r2 === undefined ? r : r2, r, L, seg || 10), mat, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2, par);
    m.quaternion.setFromUnitVectors(UP, d.normalize()); return m; };
  const live = (x, y, z, par) => { const g = new THREE.Group(); g.position.set(x || 0, y || 0, z || 0); g.userData.live = true; (par || root).add(g); return g; };
  return { add, strut, live };
}
// a cylinder between two points that can be re-aimed every frame (a pedalling leg)
function limb(par, r, mat) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.85, r, 1, 10), mat); m.castShadow = true; par.add(m);
  const d = new THREE.Vector3();
  m.userData.aim = (a, b) => { d.subVectors(b, a); const L = d.length(); m.position.copy(a).addScaledVector(d, 0.5); m.scale.set(1, L, 1); m.quaternion.setFromUnitVectors(UP, d.normalize()); };
  return m;
}
// a body of revolution lying along +Z: pts are [radius, z]
const upward = (pts) => (pts[0][1] > pts[pts.length - 1][1] ? pts.slice().reverse() : pts);
function latheZ(pts, seg, phi0, phiLen) {
  pts = upward(pts);
  const g = new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(Math.max(p[0], 0.0001), p[1])), seg || 32, phi0 || 0, phiLen === undefined ? Math.PI * 2 : phiLen);
  g.rotateX(Math.PI / 2); return g;
}
// everything that does not move, merged by material
function bake(root) {
  root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert(), by = new Map(), gone = [];
  const liveAbove = (o) => { for (let p = o; p && p !== root; p = p.parent) if (p.userData && p.userData.live) return true; return false; };
  root.traverse(o => {
    if (!o.isMesh || o.isInstancedMesh || Array.isArray(o.material) || o.onBeforeRender !== THREE.Object3D.prototype.onBeforeRender || liveAbove(o)) return;
    let g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone();
    for (const k of Object.keys(g.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'uv') g.deleteAttribute(k);
    if (!g.attributes.uv) g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2));
    if (!g.attributes.normal) g.computeVertexNormals();
    g.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, o.matrixWorld));
    if (!by.has(o.material)) by.set(o.material, []);
    by.get(o.material).push(g); gone.push(o);
  });
  for (const o of gone) { o.parent.remove(o); o.geometry.dispose(); }
  for (const [mat, gs] of by) { const mg = mergeGeometries(gs, false); if (!mg) continue;
    const m = new THREE.Mesh(mg, mat); m.castShadow = true; m.receiveShadow = true; root.add(m); for (const g of gs) g.dispose(); }
  // a part that moves is merged within itself: a wheel of twenty spokes is one mesh per material too
  if (!root.userData.baked) { root.userData.baked = true; const lives = []; root.traverse(o => { if (o !== root && !o.isMesh && o.userData && o.userData.live) lives.push(o); });
    for (const l of lives) { const was = l.userData.live; l.userData.live = false; l.userData.baked = true; const kids = []; l.traverse(o => { if (o !== l && !o.isMesh && o.userData && o.userData.live) kids.push(o); });
      bake(l); l.userData.live = was; } }
  return root;
}
// what the machine did since the last frame: fn(metres forward, seconds, clock)
function onMove(g, probe, fn) {
  const lp = new THREE.Vector3(), np = new THREE.Vector3(), fw = new THREE.Vector3(); let has = false, lt = 0;
  probe.onBeforeRender = () => { const now = performance.now() / 1000; if (now <= lt) return;
    g.getWorldPosition(np); g.getWorldDirection(fw);
    if (has) { const dt = Math.min(0.1, now - lt); let d = (np.x - lp.x) * fw.x + (np.z - lp.z) * fw.z; if (Math.abs(d) > 3) d = 0; fn(d, dt, now); }
    lp.copy(np); lt = now; has = true; };
}
function camoTexture(seed, base, a, b) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d');
  let s = (seed | 0) * 9301 + 49297; const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  x.fillStyle = base; x.fillRect(0, 0, 256, 256);
  for (let k = 0; k < 26; k++) { x.fillStyle = k % 3 === 0 ? b : a; const cx = rnd() * 256, cy = rnd() * 256;
    for (const [ox, oy] of [[0, 0], [256, 0], [-256, 0], [0, 256], [0, -256]]) { x.beginPath();
      for (let i = 0; i <= 10; i++) { const an = i / 10 * Math.PI * 2, r = 22 + 26 * Math.abs(Math.sin(an * 2 + k) * Math.cos(an * 3 + k * 1.7)) + (k % 4) * 5;
        const px = cx + ox + Math.cos(an) * r * 1.5, py = cy + oy + Math.sin(an) * r; if (i) x.lineTo(px, py); else x.moveTo(px, py); }
      x.fill(); } }
  for (let k = 0; k < 900; k++) { x.fillStyle = 'rgba(0,0,0,' + (0.03 + rnd() * 0.06) + ')'; x.fillRect(rnd() * 256, rnd() * 256, 2, 2); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(0.3, 0.3); return t;
}
function signTexture(text, fg, bg, w, h) {
  const c = document.createElement('canvas'); c.width = w || 256; c.height = h || 64; const x = c.getContext('2d');
  x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle';
  x.font = 'bold ' + Math.floor(c.height * 0.62) + 'px Arial, Helvetica, sans-serif'; x.fillText(text, c.width / 2, c.height / 2 + 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function roundRect(w, h, r, y0) {
  const s = new THREE.Shape(), x0 = -w / 2; y0 = y0 || 0;
  s.moveTo(x0 + r, y0); s.lineTo(x0 + w - r, y0); s.quadraticCurveTo(x0 + w, y0, x0 + w, y0 + r); s.lineTo(x0 + w, y0 + h - r); s.quadraticCurveTo(x0 + w, y0 + h, x0 + w - r, y0 + h);
  s.lineTo(x0 + r, y0 + h); s.quadraticCurveTo(x0, y0 + h, x0, y0 + h - r); s.lineTo(x0, y0 + r); s.quadraticCurveTo(x0, y0, x0 + r, y0); return s;
}

// ── BICYCLE ────────────────────────────────────────────────────────────────────────────────────────────
// A diamond frame in the sentence's paint, two spoked wheels, drop of chain from ring to sprocket, cranks
// that turn with the ground covered, mudguards, a rack, a lamp and a bell; and whoever rides it, pedalling.
function bicycle(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const paint = PAINT(o.paint || 0x1f6fb5), steel = M({ color: 0xc4c8cc, roughness: 0.25, metalness: 0.6 }), dark = M({ color: 0x17181b, roughness: 0.6, metalness: 0.3 });
  const rubber = M({ color: 0x0e0e10, roughness: 0.92 }), tan = M({ color: 0x6a4428, roughness: 0.75 }), lampM = GLOW(0xfff2d0, 3), tailM = GLOW(0xff2416, 2);
  const WR = 0.34, FZ = 0.54, RZ = -0.52, BB = V(0, 0.29, -0.07), ST = V(0, 0.83, -0.2), HT = V(0, 0.9, 0.36), HB = V(0, 0.72, 0.4);
  const wheels = [];
  for (const z of [FZ, RZ]) { const W = live(0, WR, z);
    const ty = add(new THREE.TorusGeometry(WR - 0.022, 0.022, 10, 40), rubber, 0, 0, 0, W); ty.rotation.y = Math.PI / 2;
    const rim = add(new THREE.TorusGeometry(WR - 0.05, 0.011, 6, 36), steel, 0, 0, 0, W); rim.rotation.y = Math.PI / 2;
    add(new THREE.CylinderGeometry(0.026, 0.026, 0.1, 10), steel, 0, 0, 0, W).rotation.z = Math.PI / 2;
    for (let k = 0; k < 20; k++) { const a = k / 20 * Math.PI * 2, L = WR - 0.06; const sp = add(new THREE.CylinderGeometry(0.0022, 0.0022, L, 3), steel, (k % 2 ? 0.03 : -0.03) * 0.5, Math.cos(a) * L / 2, Math.sin(a) * L / 2, W); sp.rotation.x = a; sp.rotation.z = (k % 2 ? -1 : 1) * 0.06; }
    for (const a of [0.9, 2.6]) add(new THREE.BoxGeometry(0.008, 0.05, 0.018), GLOW(0xffa020, 0.8), 0, Math.cos(a) * (WR - 0.12), Math.sin(a) * (WR - 0.12), W).rotation.x = a;   // spoke reflectors
    wheels.push(W); }
  // the frame
  strut(ST, HT, 0.018, paint); strut(BB, HB, 0.021, paint); strut(BB, V(0, 0.9, -0.218), 0.019, paint); strut(HB, V(0, 0.95, 0.348), 0.021, paint);
  for (const sx of [-1, 1]) { strut(V(sx * 0.035, BB.y, BB.z), V(sx * 0.06, WR, RZ), 0.011, paint); strut(V(sx * 0.02, ST.y, ST.z), V(sx * 0.06, WR, RZ), 0.009, paint);
    strut(V(sx * 0.03, HB.y - 0.01, HB.z), V(sx * 0.055, WR, FZ), 0.012, paint, null, 8, 0.016);
    add(new THREE.BoxGeometry(0.012, 0.04, 0.05), steel, sx * 0.06, WR, RZ); }
  strut(V(0, 0.9, -0.218), V(0, 0.99, -0.24), 0.013, steel);                                            // seat post
  const sad = add(new THREE.SphereGeometry(0.1, 14, 10), tan, 0, 1.0, -0.25); sad.scale.set(0.75, 0.3, 1.35);
  add(new THREE.SphereGeometry(0.05, 10, 8), tan, 0, 1.0, -0.1).scale.set(0.7, 0.45, 1.4);
  // stem, bars, grips, brake levers, the bell and the lamp
  strut(V(0, 0.95, 0.348), V(0, 1.02, 0.42), 0.014, steel); strut(V(-0.27, 1.03, 0.42), V(0.27, 1.03, 0.42), 0.011, steel);
  for (const sx of [-1, 1]) { strut(V(sx * 0.27, 1.03, 0.42), V(sx * 0.3, 1.03, 0.33), 0.011, steel); strut(V(sx * 0.3, 1.03, 0.33), V(sx * 0.3, 1.03, 0.22), 0.016, rubber);
    strut(V(sx * 0.29, 1.02, 0.36), V(sx * 0.31, 0.99, 0.26), 0.004, steel); }
  add(new THREE.SphereGeometry(0.024, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2), steel, -0.14, 1.045, 0.42);
  const lamp = add(new THREE.CylinderGeometry(0.035, 0.026, 0.06, 14), dark, 0, 0.98, 0.47); lamp.rotation.x = Math.PI / 2; add(new THREE.CircleGeometry(0.031, 14), lampM, 0, 0.98, 0.501);
  // mudguards, the rack, a reflector, a bottle in its cage
  for (const [z, a0, len] of [[FZ, 0.95, 1.9], [RZ, 0.45, 2.6]]) { const mg = add(new THREE.CylinderGeometry(WR + 0.028, WR + 0.028, 0.05, 28, 1, true, a0, len), paint, 0, WR, z); mg.rotation.z = Math.PI / 2; mg.material = PAINT(o.paint || 0x1f6fb5, { side: THREE.DoubleSide }); }
  add(new THREE.BoxGeometry(0.13, 0.012, 0.36), dark, 0, 0.74, RZ - 0.02); for (const sx of [-1, 1]) { strut(V(sx * 0.06, 0.74, RZ - 0.18), V(sx * 0.06, WR, RZ), 0.006, dark); strut(V(sx * 0.06, 0.74, RZ + 0.14), V(sx * 0.02, 0.8, -0.2), 0.006, dark); }
  add(new THREE.BoxGeometry(0.07, 0.04, 0.012), tailM, 0, 0.7, RZ - 0.21);
  strut(V(0, 0.42, 0.06), V(0, 0.58, 0.16), 0.034, M({ color: 0xe8eef2, roughness: 0.3 })); strut(V(0, 0.58, 0.16), V(0, 0.61, 0.18), 0.016, dark);
  // the drive: chainring and cranks on one pivot, the chain, the sprocket, the derailleur
  const crank = live(BB.x, BB.y, BB.z);
  add(new THREE.CylinderGeometry(0.095, 0.095, 0.006, 28), steel, 0.05, 0, 0, crank).rotation.z = Math.PI / 2;
  add(new THREE.CylinderGeometry(0.02, 0.02, 0.14, 10), steel, 0, 0, 0, crank).rotation.z = Math.PI / 2;
  const CR = 0.17, PX = 0.115;
  for (const sx of [-1, 1]) { add(new THREE.BoxGeometry(0.014, CR, 0.026), steel, sx * 0.075, sx * CR / 2, 0, crank);
    const pd = new THREE.Group(); pd.userData.live = true; pd.position.set(sx * PX, sx * CR, 0); crank.add(pd); add(new THREE.BoxGeometry(0.09, 0.018, 0.07), dark, 0, 0, 0, pd); crank.userData['p' + sx] = pd; }
  add(new THREE.CylinderGeometry(0.04, 0.04, 0.02, 16), steel, 0.05, WR, RZ).rotation.z = Math.PI / 2;
  strut(V(0.05, BB.y + 0.094, BB.z), V(0.05, WR + 0.04, RZ), 0.004, dark, null, 4); strut(V(0.05, BB.y - 0.094, BB.z), V(0.05, WR - 0.05, RZ + 0.02), 0.004, dark, null, 4);
  add(new THREE.BoxGeometry(0.012, 0.09, 0.03), dark, 0.055, WR - 0.07, RZ + 0.02);
  // THE RIDER: hips on the saddle, back leaned to the bars, a helmet, legs that follow the pedals
  let legs = null;
  if (o.rider !== false) {
    const shirt = M({ color: o.shirt || 0xd8482e, roughness: 0.8 }), shorts = M({ color: 0x20242c, roughness: 0.85 }), skin = M({ color: 0xc99a7a, roughness: 0.75 }), helm = PAINT(0xf0f0ec), shoe = M({ color: 0x1a1a1c, roughness: 0.7 });
    const R = new THREE.Group(); g.add(R);
    const hip = V(0, 1.06, -0.22), sh = V(0, 1.5, 0.12);
    const torso = strut(hip, sh, 0.15, shirt, R, 14, 0.17); torso.scale.x = 1.15; torso.scale.z = 0.8;
    add(new THREE.SphereGeometry(0.16, 14, 10), shorts, 0, 1.07, -0.22, R).scale.set(1.15, 0.8, 0.9);
    add(new THREE.SphereGeometry(0.17, 14, 10), shirt, 0, 1.5, 0.12, R).scale.set(1.2, 0.7, 0.75);
    strut(V(0, 1.55, 0.15), V(0, 1.63, 0.2), 0.05, skin, R);
    const hd = add(new THREE.SphereGeometry(0.105, 18, 14), skin, 0, 1.7, 0.24, R); hd.scale.set(0.92, 1.08, 1);
    const hl = add(new THREE.SphereGeometry(0.125, 18, 10, 0, Math.PI * 2, 0, Math.PI * 0.52), helm, 0, 1.715, 0.23, R); hl.scale.set(0.95, 0.95, 1.25);
    for (const k of [-1, 0, 1]) add(new THREE.BoxGeometry(0.018, 0.012, 0.16), dark, k * 0.05, 1.83 - Math.abs(k) * 0.012, 0.23, R);          // helmet vents
    add(new THREE.BoxGeometry(0.16, 0.035, 0.03), GLASS(0x1a2028), 0, 1.71, 0.335, R);                                                       // glasses
    for (const sx of [-1, 1]) { strut(V(sx * 0.2, 1.47, 0.12), V(sx * 0.27, 1.25, 0.2), 0.045, shirt, R); strut(V(sx * 0.27, 1.25, 0.2), V(sx * 0.3, 1.07, 0.28), 0.036, skin, R);
      add(new THREE.SphereGeometry(0.04, 8, 6), dark, sx * 0.3, 1.05, 0.28, R); }
    legs = [-1, 1].map(sx => ({ sx, hip: V(sx * 0.1, 1.04, -0.2), th: limb(R, 0.075, shorts), sn: limb(R, 0.05, skin), ft: add(new THREE.BoxGeometry(0.085, 0.06, 0.24), shoe, 0, 0, 0, R), kn: add(new THREE.SphereGeometry(0.055, 8, 6), skin, 0, 0, 0, R) }));
    for (const l of legs) for (const k of ['th', 'sn', 'ft', 'kn']) l[k].userData.live = true;
  }
  const foot = new THREE.Vector3(), knee = new THREE.Vector3(), TH = 0.45, SN = 0.46;
  const pose = () => { const a = crank.rotation.x;
    for (const sx of [-1, 1]) crank.userData['p' + sx].rotation.x = -a;
    if (legs) for (const l of legs) { foot.set(l.sx * PX, BB.y + l.sx * CR * Math.cos(a) + 0.03, BB.z + l.sx * CR * Math.sin(a));
      const dy = foot.y - l.hip.y, dz = foot.z - l.hip.z, D = Math.min(TH + SN - 0.005, Math.hypot(dy, dz)), base = Math.atan2(dz, dy);
      const k = Math.acos(Math.max(-1, Math.min(1, (TH * TH + D * D - SN * SN) / (2 * TH * D))));
      knee.set((l.hip.x + foot.x) / 2, l.hip.y + Math.cos(base - k) * TH, l.hip.z + Math.sin(base - k) * TH);
      // the knee bends forward: take whichever solution is ahead of the hip-to-foot line
      if (knee.z < l.hip.z + (foot.z - l.hip.z) * 0.5) knee.set(knee.x, l.hip.y + Math.cos(base + k) * TH, l.hip.z + Math.sin(base + k) * TH);
      l.th.userData.aim(l.hip, knee); l.sn.userData.aim(knee, foot); l.kn.position.copy(knee); l.ft.position.set(foot.x, foot.y, foot.z + 0.04); } };
  crank.rotation.x = 0.6; pose();
  bake(g);
  let lean = 0, ly = null; const fw = new THREE.Vector3();
  onMove(g, wheels[0].children[0], (d, dt) => { for (const W of wheels) W.rotation.x += d / WR; crank.rotation.x += d / WR / 2.4; pose();
    g.getWorldDirection(fw); const yaw = Math.atan2(fw.x, fw.z); if (ly !== null) { let dy = yaw - ly; if (dy > Math.PI) dy -= Math.PI * 2; if (dy < -Math.PI) dy += Math.PI * 2;
      const want = Math.max(-0.45, Math.min(0.45, -(dy / dt) * (Math.abs(d) / dt) * 0.07)); lean += (want - lean) * Math.min(1, dt * 6); inner.rotation.z = lean; } ly = yaw; });
  const inner = g, wrap = new THREE.Group(); wrap.add(inner); wrap.userData.wheels = wheels; return wrap;
}

// ── BUS ────────────────────────────────────────────────────────────────────────────────────────────────
// A city bus: one rounded shell in the sentence's paint, a band of tinted glass between pillars, two sets
// of doors on the kerb side, a lit destination board, six wheels in their arches, mirrors on stalks, the
// cooling unit on the roof. "school bus" is yellow with its stop sign; "double-decker" has an upper deck.
function bus(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const school = o.variant === 'school', dd = o.variant === 'double';
  const paint = PAINT(o.paint || (school ? 0xf2b40a : dd ? 0xc4161c : 0x1f5fa8)), white = PAINT(0xf2f0ea), dark = M({ color: 0x15171a, roughness: 0.6, metalness: 0.3 });
  const glass = GLASS(0x16202a), steel = M({ color: 0xb4b8bc, roughness: 0.3, metalness: 0.6 }), rubber = M({ color: 0x0d0d0f, roughness: 0.92 });
  const lampM = GLOW(0xfff4d8, 3), tailM = GLOW(0xff2216, 2.2), amber = GLOW(0xffa018, 2);
  const L = 10.2, W = 2.5, Y0 = 0.38, H = dd ? 3.9 : 2.75, WR = 0.5;
  const shell = add(new THREE.ExtrudeGeometry(roundRect(W - 0.24, H - 0.24, 0.16, Y0 + 0.12), { depth: L - 0.5, bevelEnabled: true, bevelThickness: 0.25, bevelSize: 0.12, bevelSegments: 5, curveSegments: 8 }), paint, 0, 0, -(L - 0.5) / 2);
  add(new THREE.BoxGeometry(W + 0.02, 0.1, L - 0.6), school ? dark : white, 0, Y0 + 0.82, 0);                       // the waist stripe
  add(new THREE.BoxGeometry(W - 0.5, 0.05, L - 1.2), white, 0, Y0 + H + 0.005, 0);                                    // a pale roof
  add(new THREE.BoxGeometry(W + 0.04, 0.3, L - 0.3), dark, 0, Y0 + 0.1, 0);                                          // the skirt
  // glass: each deck a band broken by pillars; the windscreen and the back light
  const decks = dd ? [Y0 + 1.0, Y0 + 2.55] : [Y0 + 1.0];
  for (const wy of decks) { const wh = dd ? 0.95 : 1.15;
    for (const sx of [-1, 1]) for (let k = 0; k < 7; k++) { const z = -L / 2 + 1.05 + k * 1.3; if (sx > 0 && wy === decks[0] && (k === 1 || k === 5)) continue;
      add(new THREE.BoxGeometry(0.03, wh, 1.16), glass, sx * (W / 2 + 0.002), wy + wh / 2, z + 0.2); add(new THREE.BoxGeometry(0.035, 0.03, 1.16), dark, sx * (W / 2 + 0.003), wy + wh * 0.72, z + 0.2); }
    add(new THREE.BoxGeometry(W - 0.34, wh + (wy === decks[0] ? 0.35 : 0.0), 0.04), glass, 0, wy + wh / 2 - (wy === decks[0] ? 0.17 : 0), L / 2 + 0.105);
    add(new THREE.BoxGeometry(W - 0.7, wh * 0.7, 0.04), glass, 0, wy + wh / 2 + 0.1, -L / 2 - 0.105); }
  add(new THREE.BoxGeometry(0.05, 1.5, 0.03), dark, 0, Y0 + 1.4, L / 2 + 0.13);
  for (const sx of [-1, 1]) { const wp = strut(V(sx * 0.35, Y0 + 0.86, L / 2 + 0.14), V(sx * 0.9, Y0 + 1.5, L / 2 + 0.14), 0.012, dark); wp.userData.k = 1; }   // wipers
  // the doors on the kerb side: two leaves of glass in dark frames, a step under each
  for (const k of [1, 5]) { const z = -L / 2 + 1.05 + k * 1.3 + 0.2; add(new THREE.BoxGeometry(0.03, 2.05, 1.2), dark, W / 2 + 0.004, Y0 + 1.12, z);
    for (const dz of [-0.29, 0.29]) add(new THREE.BoxGeometry(0.035, 1.75, 0.5), glass, W / 2 + 0.008, Y0 + 1.2, z + dz); add(new THREE.BoxGeometry(0.12, 0.04, 1.1), steel, W / 2 + 0.03, Y0 + 0.08, z); }
  // the destination board, the number at the back
  const board = M({ map: signTexture(school ? 'SCHOOL BUS' : (o.sign || '42  CITY CENTRE'), school ? '#111111' : '#ffb020', school ? '#f2b40a' : '#0c0c0e', 512, 64), emissive: school ? 0x000000 : 0xffffff, emissiveIntensity: school ? 0 : 0.9, roughness: 0.5 });
  if (!school) board.emissiveMap = board.map;
  add(new THREE.BoxGeometry(W - 0.6, 0.3, 0.04), board, 0, Y0 + H - 0.22, L / 2 + 0.2);
  add(new THREE.BoxGeometry(0.7, 0.26, 0.04), board, 0, Y0 + H - 0.3, -L / 2 - 0.2).rotation.y = Math.PI;
  // lamps, bumpers, the grille, plates
  for (const sx of [-1, 1]) { add(new THREE.CylinderGeometry(0.13, 0.13, 0.05, 18), lampM, sx * 0.9, Y0 + 0.5, L / 2 + 0.2).rotation.x = Math.PI / 2; add(new THREE.CylinderGeometry(0.07, 0.07, 0.05, 12), amber, sx * 1.12, Y0 + 0.5, L / 2 + 0.17).rotation.x = Math.PI / 2;
    add(new THREE.BoxGeometry(0.16, 0.36, 0.04), tailM, sx * 1.0, Y0 + 0.75, -L / 2 - 0.2); add(new THREE.BoxGeometry(0.16, 0.12, 0.04), amber, sx * 1.0, Y0 + 1.02, -L / 2 - 0.2);
    for (const z of [-3.2, 0, 3.2]) add(new THREE.BoxGeometry(0.02, 0.06, 0.14), amber, sx * (W / 2 + 0.01), Y0 + 0.55, z); }
  add(new THREE.BoxGeometry(W + 0.06, 0.24, 0.16), dark, 0, Y0 + 0.08, L / 2 + 0.2); add(new THREE.BoxGeometry(W + 0.06, 0.24, 0.16), dark, 0, Y0 + 0.08, -L / 2 - 0.2);
  for (let k = 0; k < 5; k++) add(new THREE.BoxGeometry(1.2, 0.025, 0.02), dark, 0, Y0 + 0.36 + k * 0.06, L / 2 + 0.235);
  add(new THREE.BoxGeometry(0.5, 0.12, 0.02), white, 0, Y0 + 0.2, L / 2 + 0.285); add(new THREE.BoxGeometry(1.5, 0.9, 0.04), dark, 0, Y0 + 0.8, -L / 2 - 0.19);
  for (let k = 0; k < 6; k++) add(new THREE.BoxGeometry(1.4, 0.03, 0.02), steel, 0, Y0 + 0.45 + k * 0.13, -L / 2 - 0.215);                                             // the engine grille
  // mirrors, the roof unit and hatches
  for (const sx of [-1, 1]) { strut(V(sx * (W / 2 - 0.05), Y0 + 2.2, L / 2 + 0.05), V(sx * (W / 2 + 0.3), Y0 + 2.05, L / 2 + 0.25), 0.018, dark); add(new THREE.BoxGeometry(0.06, 0.42, 0.22), dark, sx * (W / 2 + 0.32), Y0 + 1.8, L / 2 + 0.25); add(new THREE.BoxGeometry(0.01, 0.36, 0.18), steel, sx * (W / 2 + 0.32), Y0 + 1.8, L / 2 + 0.22 - 0.09); }
  add(new THREE.BoxGeometry(1.7, 0.24, 2.4), white, 0, Y0 + H + 0.12, -1.6); for (let k = 0; k < 6; k++) add(new THREE.BoxGeometry(1.5, 0.02, 0.05), dark, 0, Y0 + H + 0.245, -2.5 + k * 0.36);
  for (const z of [1.2, 3.4]) add(new THREE.BoxGeometry(0.8, 0.06, 0.8), white, 0, Y0 + H + 0.03, z);
  if (school) { const sg = add(new THREE.CylinderGeometry(0.28, 0.28, 0.03, 8), M({ map: signTexture('STOP', '#ffffff', '#c81e1e', 128, 128), roughness: 0.5 }), -(W / 2 + 0.05), Y0 + 1.5, 2.6); sg.rotation.z = Math.PI / 2; sg.rotation.x = Math.PI / 8;
    for (const z of [-4.2, -1.4, 1.4, 4.2]) add(new THREE.BoxGeometry(W + 0.03, 0.05, 0.02), dark, 0, Y0 + 0.5, z); }
  // six wheels: singles at the front, twins at the back, in dark arches
  const wheels = [];
  for (const [z, twin] of [[3.1, false], [-2.9, true]]) for (const sx of [-1, 1]) {
    const arch = add(new THREE.CylinderGeometry(WR + 0.1, WR + 0.1, 0.08, 24, 1, false, 0, Math.PI), dark, sx * (W / 2 - 0.02), WR, z); arch.rotation.z = Math.PI / 2;
    const Wg = live(sx * (W / 2 - 0.17), WR, z);
    for (const dx of twin ? [0, -sx * 0.3] : [0]) { const ty = add(new THREE.CylinderGeometry(WR, WR, 0.27, 28), rubber, dx, 0, 0, Wg); ty.rotation.z = Math.PI / 2; }
    const hub = add(new THREE.CylinderGeometry(WR * 0.58, WR * 0.58, 0.29, 20), steel, 0, 0, 0, Wg); hub.rotation.z = Math.PI / 2;
    for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2; add(new THREE.CylinderGeometry(0.022, 0.022, 0.03, 6), dark, sx * 0.15, Math.cos(a) * 0.2, Math.sin(a) * 0.2, Wg).rotation.z = Math.PI / 2; }
    wheels.push(Wg); }
  bake(g);
  onMove(g, wheels[0].children[0], (d) => { for (const Wg of wheels) Wg.rotation.x += d / WR; });
  g.userData.wheels = wheels; return g;
}

// ── TANK ───────────────────────────────────────────────────────────────────────────────────────────────
// A main battle tank: a welded hull with a sloped glacis, two tracks of linked shoes over six road wheels,
// a sprocket and an idler, skirts, a wedge turret with its long gun, bore evacuator and muzzle brake, the
// commander's cupola with its hatch open and a machine gun, smoke dischargers, aerials, stowage, fuel drums.
function tank(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const desert = o.variant === 'desert';
  const camo = camoTexture(o.seed || 7, desert ? '#b89a66' : '#4f5a38', desert ? '#8a6e44' : '#33402a', desert ? '#d4bc8a' : '#6a5a3a');
  const paint = M({ map: camo, color: o.paint ? new THREE.Color(o.paint).lerp(new THREE.Color(0xffffff), 0.5) : 0xffffff, roughness: 0.82, metalness: 0.15 });
  const steel = M({ color: 0x53565a, roughness: 0.5, metalness: 0.6 }), dark = M({ color: 0x1a1b1c, roughness: 0.75, metalness: 0.3 }), rubber = M({ color: 0x111112, roughness: 0.95 });
  const glass = GLASS(0x1c2a30), lampM = GLOW(0xfff0c8, 2.4), tailM = GLOW(0xd81a10, 1.6), canvas = M({ color: 0x6a6244, roughness: 0.95 });
  // the hull: a side profile pushed across the width, the nose a glacis
  const hs = new THREE.Shape(); for (const [i, p] of [[-3.3, 0.6], [-3.42, 1.3], [-3.3, 1.5], [1.9, 1.5], [3.35, 1.02], [3.05, 0.5], [2.4, 0.42], [-2.9, 0.42]].entries()) { if (i) hs.lineTo(p[0], p[1]); else hs.moveTo(p[0], p[1]); } hs.closePath();
  const hull = add(new THREE.ExtrudeGeometry(hs, { depth: 2.1, bevelEnabled: true, bevelThickness: 0.03, bevelSize: 0.03, bevelSegments: 1 }), paint, -1.05, 0, 0); hull.rotation.y = -Math.PI / 2; hull.position.set(1.05, 0, 0);
  // running gear on each side
  const WR = 0.37, wheels = [], TX = 1.42, TW = 0.6;
  const loop = []; { const zs = 3.05, zi = -3.0, rs = 0.34, ri = 0.36, ys = 0.86, yi = 0.8;
    for (let k = 0; k <= 10; k++) { const a = -Math.PI / 2 + k / 10 * Math.PI * 0.92; loop.push([zs + Math.cos(a) * rs * 1.05, ys + Math.sin(a) * rs * 1.05]); }      // round the idler at the front
    for (let k = 1; k < 9; k++) loop.push([zs - 0.2 - k * 0.66, 1.2 - Math.sin(k / 9 * Math.PI) * 0.06]);                                                             // the top run sags
    for (let k = 0; k <= 10; k++) { const a = Math.PI * 0.46 + k / 10 * Math.PI * 0.95; loop.push([zi + Math.cos(a) * ri * 1.05, yi + Math.sin(a) * ri * 1.05]); }   // round the sprocket
    loop.push([-2.5, 0.0]); loop.push([2.5, 0.0]); }
  const lp = loop.map(p => new THREE.Vector3(0, p[1], p[0])); const curve = new THREE.CatmullRomCurve3(lp, true, 'catmullrom', 0.12);
  const NS = 78, shoeG = new THREE.BoxGeometry(TW, 0.07, 0.19), padG = new THREE.BoxGeometry(TW * 0.34, 0.035, 0.12), hornG = new THREE.BoxGeometry(0.05, 0.09, 0.08);
  for (const sx of [-1, 1]) {
    const shoes = new THREE.InstancedMesh(shoeG, steel, NS), pads = new THREE.InstancedMesh(padG, rubber, NS * 2), horns = new THREE.InstancedMesh(hornG, steel, NS);
    const T = live(sx * TX, 0.035, 0); T.add(shoes, pads, horns); for (const im of [shoes, pads, horns]) { im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false; }
    const mtx = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), tg = new THREE.Vector3(), nx = new THREE.Vector3(1, 0, 0), ny = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), bm = new THREE.Matrix4(), off = new THREE.Vector3();
    T.userData.lay = (ph) => { for (let i = 0; i < NS; i++) { const u = ((i + ph) / NS) % 1; curve.getPointAt(u, p); curve.getTangentAt(u, tg); ny.crossVectors(tg, nx).normalize();
      bm.makeBasis(nx, ny, tg); q.setFromRotationMatrix(bm); mtx.compose(p, q, one); shoes.setMatrixAt(i, mtx);
      for (const k of [0, 1]) { off.set((k ? 0.17 : -0.17), -0.045, 0).applyQuaternion(q).add(p); mtx.compose(off, q, one); pads.setMatrixAt(i * 2 + k, mtx); }
      off.set(0, 0.07, 0).applyQuaternion(q).add(p); mtx.compose(off, q, one); horns.setMatrixAt(i, mtx); }
      shoes.instanceMatrix.needsUpdate = true; pads.instanceMatrix.needsUpdate = true; horns.instanceMatrix.needsUpdate = true; };
    T.userData.lay(0); T.userData.ph = 0; wheels.push(T);
    for (let k = 0; k < 6; k++) { const Wg = live(sx * TX, WR + 0.07, -2.3 + k * 0.92);
      for (const dx of [-0.14, 0.14]) { add(new THREE.CylinderGeometry(WR, WR, 0.17, 24), rubber, dx, 0, 0, Wg).rotation.z = Math.PI / 2; add(new THREE.CylinderGeometry(WR - 0.05, WR - 0.05, 0.18, 24), paint, dx, 0, 0, Wg).rotation.z = Math.PI / 2; }
      add(new THREE.CylinderGeometry(0.1, 0.1, 0.52, 12), steel, 0, 0, 0, Wg).rotation.z = Math.PI / 2;
      for (let b = 0; b < 8; b++) { const a = b / 8 * Math.PI * 2; add(new THREE.CylinderGeometry(0.018, 0.018, 0.03, 6), steel, sx * 0.235, Math.cos(a) * 0.17, Math.sin(a) * 0.17, Wg).rotation.z = Math.PI / 2; }
      Wg.userData.r = WR; wheels.push(Wg);
      strut(V(sx * 1.05, 0.62, -2.3 + k * 0.92 - 0.3), V(sx * 1.2, WR + 0.07, -2.3 + k * 0.92), 0.05, steel); }                                                       // the suspension arms
    for (const [z, y, r, teeth] of [[3.05, 0.86, 0.3, 0], [-3.0, 0.8, 0.32, 13]]) { const Wg = live(sx * TX, y + 0.035, z);
      add(new THREE.CylinderGeometry(r, r, 0.4, 22), paint, 0, 0, 0, Wg).rotation.z = Math.PI / 2; add(new THREE.CylinderGeometry(0.12, 0.12, 0.5, 12), steel, 0, 0, 0, Wg).rotation.z = Math.PI / 2;
      for (let b = 0; b < teeth; b++) { const a = b / teeth * Math.PI * 2; for (const dx of [-0.21, 0.21]) add(new THREE.BoxGeometry(0.03, 0.07, 0.07), steel, dx, Math.cos(a) * (r + 0.02), Math.sin(a) * (r + 0.02), Wg).rotation.x = a; }
      Wg.userData.r = r; wheels.push(Wg); }
    for (let k = 0; k < 3; k++) { const Wg = live(sx * TX, 1.07, -1.7 + k * 1.7); add(new THREE.CylinderGeometry(0.11, 0.11, 0.46, 12), steel, 0, 0, 0, Wg).rotation.z = Math.PI / 2; Wg.userData.r = 0.11; wheels.push(Wg); }
    // the fender, its stays, the skirt plates, mud flaps
    add(new THREE.BoxGeometry(0.72, 0.04, 6.7), paint, sx * 1.42, 1.44, 0);
    const fn = add(new THREE.BoxGeometry(0.72, 0.04, 0.6), paint, sx * 1.42, 1.3, 3.5); fn.rotation.x = 0.55; const rr = add(new THREE.BoxGeometry(0.72, 0.04, 0.4), paint, sx * 1.42, 1.34, -3.5); rr.rotation.x = -0.5;
    for (let k = 0; k < 5; k++) { add(new THREE.BoxGeometry(0.03, 0.56, 1.22), paint, sx * 1.775, 1.14, -2.55 + k * 1.27); for (const dz of [-0.5, 0.5]) add(new THREE.CylinderGeometry(0.02, 0.02, 0.035, 6), steel, sx * 1.79, 1.33, -2.55 + k * 1.27 + dz).rotation.z = Math.PI / 2; }
    add(new THREE.BoxGeometry(0.66, 0.4, 0.02), rubber, sx * 1.42, 1.1, -3.62);
    // on the fenders: a stowage box, tools, a tow cable
    add(new THREE.BoxGeometry(0.5, 0.26, 1.1), paint, sx * 1.42, 1.59, sx > 0 ? -1.9 : 0.6); add(new THREE.BoxGeometry(0.52, 0.02, 1.12), steel, sx * 1.42, 1.725, sx > 0 ? -1.9 : 0.6);
    if (sx > 0) { strut(V(1.3, 1.49, 0.3), V(1.3, 1.49, 1.7), 0.02, M({ color: 0x6e4e30, roughness: 0.9 })); add(new THREE.BoxGeometry(0.2, 0.02, 0.26), steel, 1.3, 1.49, 1.8); }                 // a shovel
    else { const cab = new THREE.CatmullRomCurve3([V(-1.3, 1.5, -2.6), V(-1.5, 1.5, -1.6), V(-1.25, 1.5, -0.9), V(-1.5, 1.5, -0.2)]); add(new THREE.TubeGeometry(cab, 20, 0.022, 6), steel, 0, 0, 0); }
    // lamps in their guards, tail lamps
    add(new THREE.CylinderGeometry(0.1, 0.1, 0.1, 14), dark, sx * 1.1, 1.36, 3.02).rotation.x = Math.PI / 2 - 0.3; add(new THREE.CircleGeometry(0.085, 14), lampM, sx * 1.1, 1.345, 3.075).rotation.x = -0.3;
    const gd = add(new THREE.TorusGeometry(0.15, 0.012, 6, 14, Math.PI), steel, sx * 1.1, 1.3, 3.06); gd.rotation.y = Math.PI / 2;
    add(new THREE.BoxGeometry(0.14, 0.08, 0.03), tailM, sx * 0.85, 1.25, -3.44);
  }
  // hull fittings: the driver's hatch and periscopes, spare links on the glacis, tow hooks, the engine deck, drums
  add(new THREE.CylinderGeometry(0.32, 0.32, 0.05, 18), paint, 0.45, 1.53, 2.15); for (const k of [-1, 0, 1]) { const pr = add(new THREE.BoxGeometry(0.16, 0.08, 0.07), dark, 0.45 + k * 0.2, 1.57, 2.45 - Math.abs(k) * 0.05); pr.rotation.y = -k * 0.35; }
  for (let k = 0; k < 5; k++) { const ln = add(new THREE.BoxGeometry(0.3, 0.05, 0.16), steel, -0.75 + k * 0.33, 1.3, 2.62); ln.rotation.x = 0.32; }
  for (const sx of [-1, 1]) { add(new THREE.TorusGeometry(0.07, 0.022, 6, 12), steel, sx * 0.7, 0.72, 3.22).rotation.y = Math.PI / 2; add(new THREE.TorusGeometry(0.07, 0.022, 6, 12), steel, sx * 0.7, 0.9, -3.4).rotation.y = Math.PI / 2; }
  for (let k = 0; k < 9; k++) add(new THREE.BoxGeometry(1.7, 0.03, 0.05), dark, 0, 1.52, -3.1 + k * 0.12); add(new THREE.BoxGeometry(1.8, 0.02, 1.2), steel, 0, 1.505, -2.6);
  for (const sx of [-1, 1]) add(new THREE.BoxGeometry(0.5, 0.03, 0.6), dark, sx * 0.55, 1.52, -1.55);
  for (const sx of [-1, 1]) { const dr = add(new THREE.CylinderGeometry(0.3, 0.3, 0.9, 18), paint, sx * 0.5, 1.42, -3.72); dr.rotation.z = Math.PI / 2; for (const dx of [-0.3, 0.3]) add(new THREE.TorusGeometry(0.3, 0.018, 6, 18), steel, sx * 0.5 + dx, 1.42, -3.72).rotation.y = Math.PI / 2;
    strut(V(sx * 0.5, 1.5, -3.4), V(sx * 0.5, 1.72, -3.72), 0.012, steel); }
  for (const sx of [-1, 1]) { const ex = add(new THREE.CylinderGeometry(0.07, 0.08, 0.5, 10), dark, sx * 0.98, 1.3, -3.5); ex.rotation.x = -1.1; }
  // THE TURRET
  const T = new THREE.Group(); T.position.set(0, 1.5, 0.25); g.add(T); const ta = (geo, mat, x, y, z) => add(geo, mat, x, y, z, T);
  ta(new THREE.CylinderGeometry(1.12, 1.16, 0.12, 36), steel, 0, 0.06, 0);
  const ts = new THREE.Shape(); for (const [i, p] of [[-1.15, -1.7], [1.15, -1.7], [1.42, -0.2], [0.72, 1.62], [-0.72, 1.62], [-1.42, -0.2]].entries()) { if (i) ts.lineTo(p[0], p[1]); else ts.moveTo(p[0], p[1]); } ts.closePath();
  const tb = ta(new THREE.ExtrudeGeometry(ts, { depth: 0.56, bevelEnabled: true, bevelThickness: 0.12, bevelSize: 0.14, bevelSegments: 2 }), paint, 0, 0.24, 0); tb.rotation.x = -Math.PI / 2; tb.scale.y = -1;
  tb.material = M({ map: camo, color: paint.color, roughness: 0.82, metalness: 0.15, side: THREE.DoubleSide });
  ta(new THREE.BoxGeometry(0.9, 0.56, 0.5), paint, 0, 0.5, 1.72); ta(new THREE.BoxGeometry(0.5, 0.4, 0.3), canvas, 0, 0.5, 2.05);                                     // the mantlet and its dust cover
  const gun = new THREE.Group(); gun.position.set(0, 0.5, 2.1); gun.rotation.x = -0.035; T.add(gun); const ga = (geo, mat, z) => { const m = add(geo, mat, 0, 0, z, gun); m.rotation.x = Math.PI / 2; return m; };
  ga(new THREE.CylinderGeometry(0.085, 0.1, 4.9, 20), steel, 2.45); ga(new THREE.CylinderGeometry(0.135, 0.135, 0.9, 20), paint, 2.9); for (const z of [2.42, 3.38]) ga(new THREE.CylinderGeometry(0.15, 0.15, 0.05, 20), steel, z);
  ga(new THREE.CylinderGeometry(0.12, 0.12, 1.3, 20), canvas, 0.8); ga(new THREE.CylinderGeometry(0.13, 0.13, 0.42, 16), steel, 4.95); for (const z of [4.84, 5.06]) add(new THREE.BoxGeometry(0.3, 0.07, 0.1), dark, 0, 0, z, gun);
  ga(new THREE.CircleGeometry(0.06, 14), dark, 5.165).rotation.x = 0;
  ta(new THREE.CylinderGeometry(0.03, 0.03, 0.5, 8), dark, 0.32, 0.52, 2.0).rotation.x = Math.PI / 2;                                                                   // the coaxial gun
  // the commander's cupola, hatch open; the loader's hatch; a machine gun on its pintle
  ta(new THREE.CylinderGeometry(0.38, 0.42, 0.22, 20), paint, -0.5, 1.02, -0.3); for (let k = 0; k < 6; k++) { const a = -1.2 + k * 0.48; const pr = ta(new THREE.BoxGeometry(0.16, 0.07, 0.05), glass, -0.5 + Math.sin(a) * 0.4, 1.05, -0.3 + Math.cos(a) * 0.4); pr.rotation.y = a; }
  const ht = ta(new THREE.CylinderGeometry(0.33, 0.33, 0.04, 20), paint, -0.5, 1.4, -0.62); ht.rotation.x = -1.25; ta(new THREE.CylinderGeometry(0.3, 0.3, 0.03, 20), dark, -0.5, 1.12, -0.3);
  ta(new THREE.CylinderGeometry(0.3, 0.3, 0.04, 20), paint, 0.52, 0.94, -0.3); ta(new THREE.TorusGeometry(0.08, 0.012, 6, 12), steel, 0.52, 0.98, -0.3).rotation.x = Math.PI / 2;
  strut(V(-0.5, 1.13, 0.1), V(-0.5, 1.42, 0.14), 0.025, steel, T); const mg = new THREE.Group(); mg.position.set(-0.5, 1.45, 0.14); mg.rotation.x = -0.12; T.add(mg);
  add(new THREE.BoxGeometry(0.09, 0.11, 0.5), dark, 0, 0, 0, mg); add(new THREE.CylinderGeometry(0.018, 0.018, 0.75, 8), dark, 0, 0.01, 0.6, mg).rotation.x = Math.PI / 2; add(new THREE.BoxGeometry(0.16, 0.14, 0.2), paint, 0.13, -0.02, 0.05, mg); add(new THREE.BoxGeometry(0.03, 0.1, 0.03), dark, 0, -0.08, -0.3, mg);
  // smoke dischargers, the gunner's sight, aerials, the basket of kit at the back, a wind sensor
  for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const sd = ta(new THREE.CylinderGeometry(0.055, 0.055, 0.26, 10), dark, sx * (1.2 + (k % 2) * 0.13), 0.62 + (k > 1 ? 0.14 : 0), 0.95 - (k % 2) * 0.1); sd.rotation.x = Math.PI / 2 - 0.5; sd.rotation.z = -sx * 0.5; }
  ta(new THREE.BoxGeometry(0.34, 0.3, 0.4), paint, 0.55, 1.05, 0.75); ta(new THREE.BoxGeometry(0.26, 0.2, 0.02), glass, 0.55, 1.07, 0.955);
  for (const [x, hgt] of [[-0.95, 2.3], [0.95, 1.7]]) { ta(new THREE.CylinderGeometry(0.035, 0.045, 0.14, 8), steel, x, 0.99, -1.4); strut(V(x, 1.05, -1.4), V(x + 0.05, 1.05 + hgt, -1.55), 0.008, dark, T, 5, 0.003); }
  ta(new THREE.CylinderGeometry(0.02, 0.02, 0.5, 6), steel, 0, 1.17, -1.45); ta(new THREE.CylinderGeometry(0.05, 0.05, 0.1, 8), dark, 0, 1.45, -1.45);
  for (const y of [0.3, 0.58, 0.86]) for (const [a, b] of [[V(-1.1, y, -1.85), V(-1.1, y, -2.4)], [V(-1.1, y, -2.4), V(1.1, y, -2.4)], [V(1.1, y, -2.4), V(1.1, y, -1.85)]]) strut(a, b, 0.014, steel, T, 5);
  for (const x of [-1.1, -0.37, 0.37, 1.1]) strut(V(x, 0.3, -2.4), V(x, 0.86, -2.4), 0.014, steel, T, 5);
  ta(new THREE.BoxGeometry(2.1, 0.03, 0.56), steel, 0, 0.3, -2.12);
  const roll = ta(new THREE.CylinderGeometry(0.16, 0.16, 1.5, 12), canvas, 0, 0.48, -2.14); roll.rotation.z = Math.PI / 2; for (const x of [-0.45, 0.45]) ta(new THREE.TorusGeometry(0.165, 0.012, 5, 12), dark, x, 0.48, -2.14).rotation.y = Math.PI / 2;
  ta(new THREE.BoxGeometry(0.5, 0.3, 0.36), M({ color: 0x4a5236, roughness: 0.9 }), 0.72, 0.72, -2.14); ta(new THREE.BoxGeometry(0.34, 0.34, 0.2), M({ color: 0x3a4030, roughness: 0.8 }), -0.72, 0.75, -2.16);    // a crate and a jerrycan
  for (const x of [-0.72, 0, 0.72]) for (const z of [-1.0, 0.8]) ta(new THREE.TorusGeometry(0.05, 0.012, 5, 10), steel, x * 1.4, 0.82, z);                                                            // lifting eyes
  bake(g);
  // the wheels turn and the tracks run with the ground covered; a tank that is someone's enemy keeps its gun on them
  const probe = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.01, 0.01), dark); probe.position.set(0, 1, 0); probe.frustumCulled = false; g.add(probe);
  const run = 2 * 5.0 + 2 * Math.PI * 0.36;   // one lap of track, near enough
  onMove(g, probe, (d) => { for (const W of wheels) { if (W.userData.lay) { W.userData.ph = (W.userData.ph - d / run * NS + NS * 1000) % NS; W.userData.lay(W.userData.ph); } else W.rotation.x += d / W.userData.r; } });
  g.userData.turret = T; g.userData.gun = gun; g.userData.muzzleZ = 5.2; g.userData.wheels = wheels; return g;
}

// ── HELICOPTER ─────────────────────────────────────────────────────────────────────────────────────────
// A light utility helicopter: a teardrop cabin with a wrap of glass, a pilot at the stick, sliding doors,
// the engine in its cowling with intakes and exhausts, four blades on a hub with their pitch links, a tail
// boom with a swept fin, a stabiliser and a tail rotor, skids on bowed cross tubes, a winch, a searchlight,
// navigation lamps and a beacon that flashes. With the engine running the blades are a turning disc.
function helicopter(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const mil = o.variant === 'military', police = o.variant === 'police';
  const paint = PAINT(o.paint || (mil ? 0x4a5638 : police ? 0x16233c : 0xd22a1e), mil ? { roughness: 0.75, clearcoat: 0 } : null), trim = PAINT(mil ? 0x39432c : 0xf4f2ec, mil ? { roughness: 0.75, clearcoat: 0 } : null);
  const dark = M({ color: 0x1b1d20, roughness: 0.6, metalness: 0.4 }), steel = M({ color: 0xb6babf, roughness: 0.28, metalness: 0.6 }), glass = GLASS(0x16242e, 0.5), blade = M({ color: 0x202226, roughness: 0.55, metalness: 0.2 });
  const Y = 1.72;
  const prof = [[0.02, 2.55], [0.34, 2.46], [0.68, 2.2], [0.94, 1.7], [1.08, 1.0], [1.12, 0.2], [1.1, -0.7], [0.95, -1.5], [0.62, -2.2], [0.36, -2.7]];
  // behind the cockpit the cabin is a whole shell; ahead of it only the floor and chin are metal, the rest glass
  const body = add(latheZ(prof.slice(4), 36), paint, 0, Y, 0); body.scale.set(0.92, 1.0, 1);
  const chin = add(latheZ(prof.slice(0, 5), 36, -Math.PI * 0.4, Math.PI * 0.8), PAINT(paint.color.getHex(), { side: THREE.DoubleSide, roughness: paint.roughness, clearcoat: paint.clearcoat }), 0, Y, 0); chin.scale.set(0.92, 1.0, 1);
  add(new THREE.CircleGeometry(1.07, 30), dark, 0, Y, 0.98).scale.set(0.92, 1, 1);                                                             // the bulkhead behind the seats
  add(new THREE.BoxGeometry(1.5, 0.04, 1.5), dark, 0, Y - 0.62, 1.6);                                                                         // the cockpit floor
  // the glass: the nose and the upper wrap; a chin window either side
  const nose = prof.slice(0, 5).map(p => [p[0] * 1.012, p[1]]);
  const gl = add(latheZ(nose, 36, Math.PI * 0.4, Math.PI * 1.2), glass, 0, Y, 0); gl.scale.set(0.92, 1.0, 1); gl.castShadow = false; gl.renderOrder = 3;   // (phi 0 is straight down)
  add(latheZ(nose, 2, Math.PI - 0.035, 0.07), dark, 0, Y, 0).scale.set(0.925, 1.004, 1.001);                                                  // the centre post
  for (const a of [0.4, 1.6]) add(latheZ(nose, 2, Math.PI * a - 0.03, 0.06), dark, 0, Y, 0).scale.set(0.925, 1.004, 1.001);                      // the sills
  add(latheZ([[1.09, 0.93], [1.095, 1.06]], 36), dark, 0, Y, 0).scale.set(0.925, 1.004, 1);                                                    // the frame the glass meets
  // a pilot inside the glass
  { const suit = M({ color: mil ? 0x4a5238 : 0x2a3550, roughness: 0.85 }), helm = PAINT(0xeeeeea);
    for (const sx of [-1, 1]) { add(new THREE.BoxGeometry(0.46, 0.8, 0.12), dark, sx * 0.36, Y - 0.05, 1.08); add(new THREE.BoxGeometry(0.46, 0.1, 0.45), dark, sx * 0.36, Y - 0.42, 1.3); }
    add(new THREE.CapsuleGeometry(0.17, 0.3, 4, 10), suit, -0.36, Y - 0.02, 1.25); for (const sx of [-1, 1]) { strut(V(-0.36 + sx * 0.1, Y - 0.34, 1.3), V(-0.36 + sx * 0.12, Y - 0.36, 1.7), 0.07, suit); strut(V(-0.36 + sx * 0.2, Y + 0.12, 1.27), V(-0.36 + sx * 0.14, Y - 0.12, 1.6), 0.045, suit); }
    add(new THREE.SphereGeometry(0.14, 14, 10), helm, -0.36, Y + 0.42, 1.28); add(new THREE.BoxGeometry(0.2, 0.07, 0.06), GLASS(0x0a0c10), -0.36, Y + 0.42, 1.4);
    add(new THREE.BoxGeometry(1.1, 0.3, 0.25), dark, 0, Y - 0.18, 1.95); for (let k = 0; k < 5; k++) add(new THREE.CircleGeometry(0.04, 10), GLOW([0x40e0a0, 0xffb030, 0x60b0ff][k % 3], 1.5), -0.4 + k * 0.2, Y - 0.12, 1.82).rotation.y = Math.PI;
    strut(V(-0.36, Y - 0.6, 1.55), V(-0.36, Y - 0.2, 1.6), 0.012, dark); }
  // doors, side windows, the stripe, a marking
  for (const sx of [-1, 1]) { const dx = sx * 1.02;
    add(new THREE.BoxGeometry(0.03, 0.62, 0.95), glass, dx * 0.995, Y + 0.32, 0.25).rotation.y = 0; add(new THREE.BoxGeometry(0.03, 0.5, 0.72), glass, dx * 0.985, Y + 0.34, -0.72);
    for (const z of [0.78, -0.27, -1.12]) add(new THREE.BoxGeometry(0.02, 1.25, 0.015), dark, dx * 1.0, Y + 0.02, z); add(new THREE.BoxGeometry(0.02, 0.015, 1.9), dark, dx * 1.0, Y - 0.6, -0.17); add(new THREE.BoxGeometry(0.035, 0.025, 2.0), steel, dx * 1.0, Y + 0.7, -0.4);
    add(new THREE.BoxGeometry(0.02, 0.05, 0.14), steel, dx * 1.02, Y - 0.05, 0.6);
    add(new THREE.BoxGeometry(0.02, 0.2, 2.9), trim, dx * 1.008, Y - 0.28, -0.3);
    if (!mil) { const mk = add(new THREE.PlaneGeometry(0.5, 0.5), M({ map: signTexture(police ? 'P' : '+', police ? '#ffffff' : '#d22a1e', police ? '#16233c' : '#f4f2ec', 128, 128), roughness: 0.5 }), dx * 1.03, Y - 0.05, -0.72); mk.rotation.y = sx * Math.PI / 2; } }
  // the engine and gearbox cowling on the roof, intakes, exhausts
  const cowl = add(new THREE.CapsuleGeometry(0.46, 1.9, 6, 16), paint, 0, Y + 1.0, -0.75); cowl.rotation.x = Math.PI / 2; cowl.scale.set(1.25, 1, 0.85);
  for (const sx of [-1, 1]) { add(new THREE.CylinderGeometry(0.17, 0.17, 0.06, 16), dark, sx * 0.5, Y + 1.03, 0.1).rotation.z = Math.PI / 2; const ex = strut(V(sx * 0.3, Y + 1.1, -1.5), V(sx * 0.62, Y + 1.22, -2.05), 0.11, steel, null, 12, 0.12); add(new THREE.CircleGeometry(0.1, 12), dark, sx * 0.625, Y + 1.222, -2.056).lookAt(sx * 1.6, Y + 1.6, -3.9); }
  for (let k = 0; k < 5; k++) add(new THREE.BoxGeometry(0.5, 0.02, 0.05), dark, 0, Y + 1.4, -1.2 + k * 0.1);
  // the tail: boom, fin, stabiliser with end plates, the tail rotor in its guard, a skid
  strut(V(0, Y + 0.25, -2.5), V(0, Y + 0.62, -7.4), 0.36, paint, null, 18, 0.13); strut(V(0, Y + 0.25, -2.5), V(0, Y + 0.44, -5.0), 0.365, trim, null, 18, 0.25).scale.set(1.002, 0.2, 1.002);
  strut(V(0.0, Y + 0.6, -2.4), V(0.0, Y + 0.78, -7.3), 0.03, steel, null, 6);                                                                    // the drive shaft cover
  const fs = new THREE.Shape(); fs.moveTo(0, 0); fs.lineTo(0.9, 0); fs.lineTo(0.2, 1.75); fs.lineTo(-0.35, 1.75); fs.lineTo(-0.7, 0.2); fs.closePath();
  const fin = add(new THREE.ExtrudeGeometry(fs, { depth: 0.07, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 1 }), paint, 0.035, Y + 0.5, -7.2); fin.rotation.y = Math.PI / 2;
  const fs2 = new THREE.Shape(); fs2.moveTo(0.1, 0); fs2.lineTo(0.8, 0); fs2.lineTo(0.5, -0.62); fs2.lineTo(0.2, -0.62); fs2.closePath(); const fin2 = add(new THREE.ExtrudeGeometry(fs2, { depth: 0.06, bevelEnabled: false }), paint, 0.03, Y + 0.5, -7.2); fin2.rotation.y = Math.PI / 2;
  strut(V(0, Y - 0.12, -7.75), V(0, Y - 0.3, -7.2), 0.02, steel);
  add(new THREE.BoxGeometry(2.3, 0.05, 0.5), paint, 0, Y + 0.5, -6.1); for (const sx of [-1, 1]) add(new THREE.BoxGeometry(0.04, 0.5, 0.56), trim, sx * 1.15, Y + 0.52, -6.12);
  const tr = live(0.19, Y + 1.55, -7.55); add(new THREE.CylinderGeometry(0.07, 0.07, 0.12, 10), steel, 0, 0, 0, tr).rotation.z = Math.PI / 2; for (const a of [0, Math.PI / 2]) add(new THREE.BoxGeometry(0.035, 1.5, 0.13), blade, 0.03, 0, 0, tr).rotation.x = a;
  strut(V(0.04, Y + 1.55, -7.55), V(0.14, Y + 1.55, -7.55), 0.05, steel);
  // the rotor head: mast, swashplate, hub, four blades drooping at rest, pitch links
  strut(V(0, Y + 1.3, -0.35), V(0, Y + 1.78, -0.35), 0.075, steel); add(new THREE.CylinderGeometry(0.2, 0.2, 0.04, 18), dark, 0, Y + 1.5, -0.35);
  const rotor = live(0, Y + 1.82, -0.35); add(new THREE.CylinderGeometry(0.17, 0.2, 0.16, 16), steel, 0, 0, 0, rotor); add(new THREE.SphereGeometry(0.13, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), dark, 0, 0.08, 0, rotor);
  const RB = 5.1;
  for (let k = 0; k < 4; k++) { const arm = new THREE.Group(); arm.userData.live = true; arm.rotation.y = k * Math.PI / 2; rotor.add(arm);
    add(new THREE.BoxGeometry(0.16, 0.06, 0.55), steel, 0, 0, 0.42, arm); const bl = add(new THREE.BoxGeometry(0.3, 0.028, RB - 0.7), blade, 0.03, 0, 0.7 + (RB - 0.7) / 2, arm); bl.rotation.z = 0.09;
    add(new THREE.BoxGeometry(0.3, 0.03, 0.2), GLOW(0xf2c230, 0.3), 0.03, 0, RB - 0.1, arm);                                                  // the tip stripe
    strut(V(0.14, -0.3, 0.16), V(0.14, 0, 0.5), 0.012, steel, arm, 5); arm.rotation.z = 0; bl.position.y = 0; arm.userData.droop = bl; }
  const disc = add(new THREE.CircleGeometry(RB, 40), M({ color: 0x1a1c20, transparent: true, opacity: 0.09, depthWrite: false, side: THREE.DoubleSide, roughness: 1 }), 0, Y + 1.83, -0.35); disc.rotation.x = -Math.PI / 2; disc.castShadow = false; disc.userData.live = true;
  const tdisc = add(new THREE.CircleGeometry(0.76, 20), disc.material, 0.22, Y + 1.55, -7.55); tdisc.rotation.y = Math.PI / 2; tdisc.castShadow = false; tdisc.userData.live = true;
  // the skids on their bowed cross tubes, steps
  for (const sx of [-1, 1]) { strut(V(sx * 1.2, 0.06, -1.5), V(sx * 1.2, 0.06, 1.7), 0.055, dark, null, 10); strut(V(sx * 1.2, 0.06, 1.7), V(sx * 1.2, 0.34, 2.15), 0.055, dark, null, 10, 0.04);
    for (const z of [-0.9, 1.0]) { strut(V(sx * 0.55, Y - 0.98, z), V(sx * 1.0, 0.5, z), 0.045, dark); strut(V(sx * 1.0, 0.5, z), V(sx * 1.2, 0.07, z), 0.045, dark); }
    add(new THREE.BoxGeometry(0.22, 0.03, 0.9), steel, sx * 1.12, 0.45, 0.05); }
  // a winch over the right door, a searchlight under the nose, aerials, lamps
  strut(V(0.85, Y + 0.95, 0.3), V(1.3, Y + 1.0, 0.3), 0.04, steel); add(new THREE.CylinderGeometry(0.1, 0.1, 0.22, 12), dark, 1.3, Y + 0.95, 0.3).rotation.x = Math.PI / 2; strut(V(1.3, Y + 0.85, 0.3), V(1.3, Y + 0.55, 0.3), 0.006, steel, null, 4); add(new THREE.TorusGeometry(0.04, 0.01, 5, 10, Math.PI * 1.5), steel, 1.3, Y + 0.5, 0.3);
  const armed = o.armed !== undefined ? !!o.armed : mil;
  if (!armed) { add(new THREE.SphereGeometry(0.16, 14, 10), dark, 0, Y - 0.95, 1.5); add(new THREE.CircleGeometry(0.12, 14), GLOW(0xfff6e0, 4), 0, Y - 1.0, 1.64).rotation.x = 0.4; }
  else {
    // stub wings with a seven-tube rocket pod under each, and a three-barrel gun in a turret under the chin
    const gm = M({ color: 0x24272b, roughness: 0.45, metalness: 0.7 }), podM = PAINT(mil ? 0x3c4630 : 0x8a8f94, { roughness: 0.6, clearcoat: 0 });
    for (const sx of [-1, 1]) { const wg = add(new THREE.BoxGeometry(1.25, 0.09, 0.8), paint, sx * 1.5, Y - 0.3, -0.25); wg.rotation.z = -sx * 0.1; wg.rotation.y = -sx * 0.1;
      add(new THREE.BoxGeometry(0.1, 0.26, 0.5), dark, sx * 1.82, Y - 0.5, -0.2);
      const pod = add(new THREE.CylinderGeometry(0.25, 0.25, 1.35, 20), podM, sx * 1.82, Y - 0.86, -0.1); pod.rotation.x = Math.PI / 2;
      const tail = add(new THREE.ConeGeometry(0.25, 0.4, 20), podM, sx * 1.82, Y - 0.86, -0.975); tail.rotation.x = -Math.PI / 2;
      add(new THREE.TorusGeometry(0.25, 0.018, 6, 24), steel, sx * 1.82, Y - 0.86, 0.575); add(new THREE.TorusGeometry(0.252, 0.012, 5, 24), dark, sx * 1.82, Y - 0.86, -0.3);
      add(new THREE.CircleGeometry(0.235, 20), gm, sx * 1.82, Y - 0.86, 0.578);
      for (let k = 0; k < 7; k++) { const a = k / 6 * Math.PI * 2, r = k === 6 ? 0 : 0.15; add(new THREE.CircleGeometry(0.052, 10), M({ color: 0x08090a, roughness: 1 }), sx * 1.82 + Math.cos(a) * r, Y - 0.86 + Math.sin(a) * r, 0.582); } }
    add(new THREE.CylinderGeometry(0.2, 0.15, 0.2, 16), gm, 0, Y - 1.04, 1.45); add(new THREE.SphereGeometry(0.17, 14, 10), gm, 0, Y - 1.16, 1.45);
    for (let k = 0; k < 3; k++) { const a = k / 3 * Math.PI * 2; strut(V(Math.cos(a) * 0.035, Y - 1.18 + Math.sin(a) * 0.035, 1.5), V(Math.cos(a) * 0.035, Y - 1.2 + Math.sin(a) * 0.035, 2.5), 0.02, gm, null, 6); }
    add(new THREE.CylinderGeometry(0.06, 0.06, 0.05, 10), steel, 0, Y - 1.196, 2.3).rotation.x = Math.PI / 2; add(new THREE.CylinderGeometry(0.065, 0.065, 0.1, 10), dark, 0, Y - 1.2, 2.5).rotation.x = Math.PI / 2;
    g.userData.pods = [V(-1.82, Y - 0.86, 0.75), V(1.82, Y - 0.86, 0.75)]; g.userData.gunTip = V(0, Y - 1.2, 2.6); }
  for (const [x, y, z, h] of [[0, Y - 0.98, -0.5, -0.4], [0.3, Y + 1.38, -1.6, 0.5]]) strut(V(x, y, z), V(x, y + h, z - 0.1), 0.01, dark, null, 4);
  add(new THREE.SphereGeometry(0.045, 8, 6), GLOW(0xff2010, 3), -1.17, Y + 0.52, -5.85); add(new THREE.SphereGeometry(0.045, 8, 6), GLOW(0x20ff50, 3), 1.17, Y + 0.52, -5.85); add(new THREE.SphereGeometry(0.04, 8, 6), GLOW(0xffffff, 3), 0, Y + 2.28, -7.4);
  const beacon = add(new THREE.SphereGeometry(0.07, 10, 8), GLOW(0xff2010, 5), 0, Y - 1.02, -1.4); beacon.userData.live = true;
  bake(g);
  const running = o.running !== false; disc.visible = tdisc.visible = running;
  let sp = running ? 1 : 0;
  onMove(g, beacon, (d, dt, now) => { if (g.userData.running === false) sp = Math.max(0, sp - dt * 0.2); else if (running || g.userData.running) sp = Math.min(1, sp + dt * 0.4);
    rotor.rotation.y += dt * 26 * sp; tr.rotation.x += dt * 70 * sp; disc.visible = tdisc.visible = sp > 0.5; beacon.scale.setScalar((now * 1.4) % 1 < 0.12 ? 1.6 : 0.5);
    for (const a of rotor.children) if (a.userData.droop) a.rotation.x = 0.045 * (1 - sp) - 0.02 * sp; });
  g.userData.rotor = rotor; return g;
}

// ── ROCKET ─────────────────────────────────────────────────────────────────────────────────────────────
// A rocket ship standing on its four fins: a white hull with roll-pattern checks and bands in the
// sentence's paint, a nose cone with its spike, three portholes in riveted steel rims, a crew hatch with a
// ladder down a fin, an umbilical panel, a main engine bell with four verniers. In flight it flies nose
// first and burns: a white-hot core in an orange plume that flickers.
function rocket(o) {
  const g = new THREE.Group(), R = new THREE.Group(); g.add(R); const { add, strut, live } = kit(R);
  const white = PAINT(0xf2f1ec), paint = PAINT(o.paint || 0xcf2a1c), dark = M({ color: 0x18191c, roughness: 0.55, metalness: 0.4 }), steel = M({ color: 0xb9bdc2, roughness: 0.26, metalness: 0.6 });
  const glass = GLOW(0x8fd8ff, 0.9), bell = M({ color: 0x4a4038, roughness: 0.35, metalness: 0.6, side: THREE.DoubleSide });
  const lat = (pts, mat, seg) => add(new THREE.LatheGeometry(upward(pts).map(p => new THREE.Vector2(Math.max(p[0], 0.0001), p[1])), seg || 40), mat, 0, 0, 0);
  const B0 = 1.7;                                   // the hull starts above the engine
  lat([[0.95, B0], [1.12, B0 + 0.5], [1.2, B0 + 1.6], [1.2, B0 + 5.6], [1.12, B0 + 7.0], [0.92, B0 + 8.3]], white);
  lat([[0.92, B0 + 8.3], [0.68, B0 + 9.4], [0.4, B0 + 10.3], [0.16, B0 + 10.95], [0.03, B0 + 11.2]], paint);
  strut(V(0, B0 + 11.15, 0), V(0, B0 + 11.9, 0), 0.02, steel, null, 6, 0.004); add(new THREE.SphereGeometry(0.045, 8, 6), steel, 0, B0 + 11.3, 0);
  // bands, a ring of checks, rivet lines at the joints
  for (const [y, h, m] of [[B0 + 1.7, 0.35, paint], [B0 + 5.5, 0.22, paint], [B0 + 8.22, 0.12, dark], [B0 + 0.1, 0.25, dark]]) { const rr = y > B0 + 7 ? 0.935 : y < B0 + 0.5 ? 0.99 : 1.205; add(new THREE.CylinderGeometry(rr, rr * (y < B0 + 0.5 ? 0.97 : 1), h, 40, 1, true), m, 0, y, 0).material = Object.assign(m.clone(), { side: THREE.DoubleSide }); }
  for (let k = 0; k < 12; k++) if (k % 2 === 0) for (const row of [0, 1]) { const a = (k + row) / 12 * Math.PI * 2; const ck = add(new THREE.CylinderGeometry(1.207, 1.207, 0.45, 5, 1, true, a, Math.PI / 6), dark, 0, B0 + 4.55 + row * 0.45, 0); ck.material = Object.assign(dark.clone(), { side: THREE.DoubleSide }); }
  for (const y of [B0 + 1.45, B0 + 3.3, B0 + 5.75, B0 + 7.0]) { const rr = y > B0 + 6.5 ? 1.125 : 1.205; add(new THREE.TorusGeometry(rr, 0.014, 5, 48), steel, 0, y, 0).rotation.x = Math.PI / 2; }
  // portholes up the front, the hatch, the ladder
  for (const [y, r] of [[B0 + 6.3, 0.26], [B0 + 3.9, 0.22], [B0 + 2.6, 0.22]]) { const rr = y > B0 + 6 ? 1.17 : 1.2; add(new THREE.TorusGeometry(r, 0.045, 8, 22), steel, 0, y, rr); add(new THREE.CircleGeometry(r, 22), glass, 0, y, rr + 0.012);
    for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2; add(new THREE.SphereGeometry(0.014, 5, 4), dark, Math.cos(a) * r, y + Math.sin(a) * r, rr + 0.05); } }
  { const hz = 1.2; const hd = add(new THREE.CylinderGeometry(hz + 0.012, hz + 0.012, 1.25, 10, 1, true, Math.PI / 2 - 0.3, 0.6), white, 0, B0 + 2.9, 0); hd.material = PAINT(0xe4e2da, { side: THREE.DoubleSide });
    add(new THREE.TorusGeometry(0.09, 0.016, 5, 12), steel, hz + 0.03, B0 + 2.9, 0).rotation.y = Math.PI / 2; add(new THREE.BoxGeometry(0.02, 1.3, 0.03), dark, hz * Math.cos(0.3) + 0.01, B0 + 2.9, hz * Math.sin(0.3)); add(new THREE.BoxGeometry(0.02, 1.3, 0.03), dark, hz * Math.cos(0.3) + 0.01, B0 + 2.9, -hz * Math.sin(0.3)); }
  add(new THREE.BoxGeometry(0.4, 0.6, 0.05), dark, -1.19, B0 + 1.2, 0).rotation.y = Math.PI / 2; for (let k = 0; k < 3; k++) add(new THREE.CylinderGeometry(0.04, 0.04, 0.06, 8), steel, -1.22, B0 + 1.02 + k * 0.18, 0).rotation.z = Math.PI / 2;
  // four swept fins, tipped with landing pads; the ladder runs up the +X one
  const fsh = new THREE.Shape(); fsh.moveTo(1.0, 5.0); fsh.lineTo(1.5, 3.0); fsh.lineTo(2.5, 1.1); fsh.lineTo(2.5, 0.0); fsh.lineTo(2.05, 0.0); fsh.lineTo(1.0, 1.75); fsh.closePath();
  for (let k = 0; k < 4; k++) { const F = new THREE.Group(); F.rotation.y = k * Math.PI / 2 + Math.PI / 4; R.add(F);
    add(new THREE.ExtrudeGeometry(fsh, { depth: 0.1, bevelEnabled: true, bevelThickness: 0.035, bevelSize: 0.035, bevelSegments: 2 }), paint, 0, 0, -0.05, F);
    add(new THREE.CylinderGeometry(0.2, 0.24, 0.08, 14), steel, 2.28, 0.04, 0, F); strut(V(2.28, 0.08, 0), V(2.28, 0.5, 0), 0.05, steel, F); }
  { const F = new THREE.Group(); F.rotation.y = Math.PI / 2; R.add(F); for (const dz of [-0.16, 0.16]) strut(V(1.26, 0.5, dz), V(1.26, B0 + 2.3, dz), 0.016, steel, F, 5); for (let k = 0; k < 11; k++) strut(V(1.26, 0.7 + k * 0.32, -0.16), V(1.26, 0.7 + k * 0.32, 0.16), 0.012, steel, F, 5); }
  // the engine: thrust structure, one big bell, four verniers, pipes
  lat([[0.95, B0], [0.7, B0 - 0.25], [0.5, B0 - 0.3]], dark, 28);
  lat([[0.22, B0 - 0.25], [0.3, B0 - 0.55], [0.52, B0 - 1.0], [0.7, B0 - 1.4], [0.76, B0 - 1.62]], bell, 30);
  for (let k = 0; k < 5; k++) add(new THREE.TorusGeometry(0.3 + k * 0.105, 0.012, 5, 30), steel, 0, B0 - 0.55 - k * 0.24, 0).rotation.x = Math.PI / 2;
  for (let k = 0; k < 4; k++) { const a = k * Math.PI / 2; const vb = add(new THREE.CylinderGeometry(0.07, 0.16, 0.42, 14, 1, true), bell, Math.cos(a) * 0.72, B0 - 0.42, Math.sin(a) * 0.72); strut(V(Math.cos(a) * 0.3, B0 - 0.3, Math.sin(a) * 0.3), V(Math.cos(a) * 0.72, B0 - 0.22, Math.sin(a) * 0.72), 0.025, steel); }
  // the burn
  const flame = live(0, B0 - 1.5, 0); const fm = (c, op) => new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: op, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const f1 = new THREE.Mesh(new THREE.ConeGeometry(0.62, 4.6, 18, 1, true), fm(0xff7a1a, 0.55)); f1.rotation.x = Math.PI; f1.position.y = -2.3; flame.add(f1);
  const f2 = new THREE.Mesh(new THREE.ConeGeometry(0.34, 2.8, 14, 1, true), fm(0xfff2c0, 0.9)); f2.rotation.x = Math.PI; f2.position.y = -1.4; flame.add(f2);
  const f3 = new THREE.Mesh(new THREE.SphereGeometry(0.5, 12, 8), fm(0xffd060, 0.5)); flame.add(f3);
  for (const f of [f1, f2, f3]) { f.material.userData.noAutoTex = true; f.castShadow = false; }
  bake(R);
  const burning = !!(o.running || o.flying); flame.visible = burning;
  const probe = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.01, 0.01), dark); probe.position.set(0, B0 + 5, 0); probe.frustumCulled = false; R.add(probe);
  onMove(g, probe, (d, dt, now) => { if (!flame.visible) return; const k = 0.85 + 0.2 * Math.sin(now * 37) + 0.1 * Math.sin(now * 91); flame.scale.set(1 + 0.08 * Math.sin(now * 53), k, 1 + 0.08 * Math.cos(now * 47)); });
  if (o.flying && !o.upright) { R.rotation.x = Math.PI / 2; R.position.set(0, 2.1, -(B0 + 5)); }     // nose along +Z, the hull's middle over the origin
  g.userData.flame = flame; g.userData.fx = [flame]; return g;
}

// ── FLYING SAUCER ──────────────────────────────────────────────────────────────────────────────────────
// A saucer of brushed metal: a wide disc with a raised deck, a glass dome over its pilot and their console,
// sixteen lamps round the rim that chase, three spheres and a glowing ring underneath, panel seams. In the
// air it tilts and wobbles and its beam is on; on the ground it stands on three legs with a ramp down.
function ufo(o) {
  const g = new THREE.Group(), S = new THREE.Group(); g.add(S); const { add, strut, live } = kit(S);
  const hull = M({ color: o.paint ? new THREE.Color(o.paint).lerp(new THREE.Color(0xc0c6cc), 0.55) : 0xb4bbc3, roughness: 0.22, metalness: 0.6, clearcoat: 0.6, clearcoatRoughness: 0.2, side: THREE.DoubleSide });
  const dark = M({ color: 0x2a2e34, roughness: 0.4, metalness: 0.6 }), steel = M({ color: 0x8a9098, roughness: 0.3, metalness: 0.6 }), dome = GLASS(0x9fe8f4, 0.3), skin = M({ color: 0x8fae8a, roughness: 0.55 });
  const lat = (pts, mat, seg) => add(new THREE.LatheGeometry(upward(pts).map(p => new THREE.Vector2(Math.max(p[0], 0.0001), p[1])), seg || 56), mat, 0, 0, 0);
  const Y = 1.05;
  lat([[0.02, Y - 0.62], [1.1, Y - 0.58], [2.3, Y - 0.32], [3.3, Y - 0.06], [3.52, Y + 0.04], [3.5, Y + 0.12], [3.2, Y + 0.24], [2.2, Y + 0.5], [1.42, Y + 0.7], [1.36, Y + 0.8], [0.02, Y + 0.8]], hull);
  for (const [r, y] of [[2.75, Y + 0.365], [1.85, Y + 0.6], [2.8, Y - 0.2], [1.7, Y - 0.46]]) add(new THREE.TorusGeometry(r, 0.012, 5, 64), dark, 0, y, 0).rotation.x = Math.PI / 2;
  for (let k = 0; k < 12; k++) { const a = k / 12 * Math.PI * 2; strut(V(Math.cos(a) * 1.9, Y + 0.595, Math.sin(a) * 1.9), V(Math.cos(a) * 2.72, Y + 0.38, Math.sin(a) * 2.72), 0.01, dark, null, 4); }
  add(new THREE.TorusGeometry(3.52, 0.05, 8, 64), steel, 0, Y + 0.06, 0).rotation.x = Math.PI / 2;
  // the dome, its collar, and who is under it
  add(new THREE.TorusGeometry(1.3, 0.06, 8, 40), steel, 0, Y + 0.82, 0).rotation.x = Math.PI / 2;
  const dm = add(new THREE.SphereGeometry(1.28, 36, 18, 0, Math.PI * 2, 0, Math.PI / 2), dome, 0, Y + 0.82, 0); dm.scale.y = 0.85; dm.castShadow = false; dm.renderOrder = 3;
  add(new THREE.CylinderGeometry(1.22, 1.22, 0.04, 30), dark, 0, Y + 0.82, 0);
  { const P = new THREE.Group(); P.position.set(0, Y + 0.84, -0.15); S.add(P);
    add(new THREE.CapsuleGeometry(0.15, 0.2, 4, 10), M({ color: 0x3a4a5a, roughness: 0.6, metalness: 0.3 }), 0, 0.3, 0, P); add(new THREE.CylinderGeometry(0.035, 0.045, 0.14, 8), skin, 0, 0.56, 0, P);
    const hd = add(new THREE.SphereGeometry(0.19, 18, 14), skin, 0, 0.78, 0.02, P); hd.scale.set(0.95, 1.15, 1.0); add(new THREE.SphereGeometry(0.12, 12, 10), skin, 0, 0.68, 0.06, P).scale.set(0.7, 0.9, 0.8);
    for (const sx of [-1, 1]) { const e = add(new THREE.SphereGeometry(0.062, 12, 10), M({ color: 0x050608, roughness: 0.05, metalness: 0.6 }), sx * 0.078, 0.78, 0.16, P); e.scale.set(0.85, 1.25, 0.45); e.rotation.z = sx * 0.5;
      strut(V(sx * 0.17, 0.42, 0), V(sx * 0.26, 0.26, 0.3), 0.03, skin, P, 6); }
    add(new THREE.CylinderGeometry(0.5, 0.6, 0.22, 20, 1, false, -0.9, 1.8), dark, 0, 0.12, 0.25, P); for (let k = 0; k < 7; k++) add(new THREE.SphereGeometry(0.026, 6, 5), GLOW([0x40ffb0, 0xff4080, 0x60b0ff, 0xffd040][k % 4], 2.5), -0.3 + k * 0.1, 0.245, 0.62 - Math.abs(k - 3) * 0.04, P);
    add(new THREE.SphereGeometry(0.3, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2), dark, 0, 0.0, -0.35, P).scale.set(1, 0.8, 0.5); }
  // the rim lamps on a ring that turns, lit in a chase
  const ring = live(0, Y + 0.17, 0), lamps = [];
  for (let k = 0; k < 16; k++) { const a = k / 16 * Math.PI * 2; const l = add(new THREE.SphereGeometry(0.1, 10, 8), GLOW([0x40e8ff, 0xffe060, 0xff50a0, 0x70ff70][k % 4], 2.5), Math.cos(a) * 3.3, 0, Math.sin(a) * 3.3, ring); l.scale.y = 0.6; l.castShadow = false; lamps.push(l); }
  // underneath: three spheres, a glowing ring, the emitter
  for (let k = 0; k < 3; k++) { const a = k / 3 * Math.PI * 2 + 0.5; add(new THREE.SphereGeometry(0.42, 18, 12, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2), steel, Math.cos(a) * 1.75, Y - 0.44, Math.sin(a) * 1.75); }
  const under = add(new THREE.TorusGeometry(1.0, 0.07, 8, 40), GLOW(0x50f0ff, 3.5), 0, Y - 0.6, 0); under.rotation.x = Math.PI / 2; under.userData.live = true;
  add(new THREE.CylinderGeometry(0.55, 0.4, 0.14, 24), dark, 0, Y - 0.66, 0); const em = add(new THREE.CircleGeometry(0.4, 24), GLOW(0xc8fbff, 4), 0, Y - 0.735, 0); em.rotation.x = Math.PI / 2;
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 2.4, 9, 24, 1, true), new THREE.MeshBasicMaterial({ color: 0x8ff4ff, transparent: true, opacity: 0.1, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide }));
  beam.material.userData.noAutoTex = true; beam.position.set(0, Y - 0.74 - 4.5, 0); beam.userData.live = true; beam.castShadow = false; S.add(beam); g.userData.fx = [beam];
  // landed: three legs with pads, a ramp
  const legs = live(0, 0, 0);
  for (let k = 0; k < 3; k++) { const a = k / 3 * Math.PI * 2 - 0.55; const top = V(Math.cos(a) * 2.0, Y - 0.38, Math.sin(a) * 2.0), ft = V(Math.cos(a) * 2.7, 0.05, Math.sin(a) * 2.7);
    strut(top, ft, 0.05, steel, legs, 8, 0.035); strut(V(Math.cos(a) * 1.3, Y - 0.56, Math.sin(a) * 1.3), V().copy(top).lerp(ft, 0.6), 0.025, steel, legs, 6); add(new THREE.CylinderGeometry(0.22, 0.26, 0.06, 14), dark, ft.x, 0.03, ft.z, legs); }
  { const rp = add(new THREE.BoxGeometry(0.9, 0.04, 1.5), hull, 0, (Y - 0.5) / 2, 2.0, legs); rp.rotation.x = Math.atan2(Y - 0.5, 1.4); for (let k = 0; k < 5; k++) add(new THREE.BoxGeometry(0.8, 0.02, 0.04), GLOW(0x50f0ff, 1.2), 0, 0.08 + k * 0.1, 2.6 - k * 0.28, legs); }
  bake(S);
  const flying = o.running !== false && !o.upright && (o.flying || o.running);
  legs.visible = !flying; beam.visible = flying;
  if (flying) S.position.y = -(Y - 0.1);     // nothing under it but air: the disc itself is the body
  onMove(g, under, (d, dt, now) => { ring.rotation.y += dt * 0.9; const hot = Math.floor(now * 12) % 16;
    for (let k = 0; k < 16; k++) { const dd = (k - hot + 16) % 16; lamps[k].scale.setScalar(dd < 4 ? 1.5 - dd * 0.2 : 0.7); lamps[k].scale.y *= 0.6; }
    under.scale.setScalar(1 + 0.06 * Math.sin(now * 5));
    if (flying) { S.rotation.x = Math.sin(now * 1.3) * 0.045 + Math.min(0.2, Math.max(-0.2, d / dt * 0.012)); S.rotation.z = Math.cos(now * 1.1) * 0.045; beam.material.opacity = 0.08 + 0.04 * Math.sin(now * 3); } });
  return g;
}

// ── SUBMARINE ──────────────────────────────────────────────────────────────────────────────────────────
// A research submersible: a pressure hull in the sentence's paint with a glass bow you can see the pilot
// through, a sail with its hatch, masts and bow planes, ballast tanks slung low on brackets, a propeller in
// its shroud and two side thrusters that turn, a cruciform tail, a bar of floodlights, two arms and a
// sample basket, portholes in bolted rims, skids to settle on.
function submarine(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const navy = o.variant === 'navy';
  const paint = PAINT(o.paint || (navy ? 0x3a4046 : 0xf2b90c), navy ? { roughness: 0.6, clearcoat: 0.2 } : null), white = PAINT(0xf0efe9), dark = M({ color: 0x17191c, roughness: 0.6, metalness: 0.4 });
  const steel = M({ color: 0xaeb3b8, roughness: 0.3, metalness: 0.6 }), glassM = GLASS(0xa8e4f0, 0.28), lampM = GLOW(0xf4fbff, 5), port = GLOW(0x9fe0ff, 0.8), orange = PAINT(0xe8641a);
  const Y = 1.75;
  add(latheZ([[0.02, -4.1], [0.3, -3.95], [0.82, -3.1], [1.2, -1.8], [1.32, -0.2], [1.3, 1.2], [1.18, 2.1], [1.0, 2.6]], 40), paint, 0, Y, 0);
  for (const z of [-1.8, -0.2, 1.4]) add(new THREE.TorusGeometry(z < -1 ? 1.2 : 1.32, 0.02, 5, 48), steel, 0, Y, z);                               // hull frames
  add(latheZ([[1.26, 0.35], [1.325, 0.45], [1.325, 0.85], [1.3, 0.95]], 40), white, 0, Y, 0);                                                        // a white band
  // the bow: a flange of bolts and a glass dome; the pilot and their panel inside
  add(new THREE.TorusGeometry(1.0, 0.09, 10, 40), steel, 0, Y, 2.6); for (let k = 0; k < 20; k++) { const a = k / 20 * Math.PI * 2; add(new THREE.CylinderGeometry(0.025, 0.025, 0.05, 6), dark, Math.cos(a) * 1.0, Y + Math.sin(a) * 1.0, 2.69).rotation.x = Math.PI / 2; }
  const dm = add(new THREE.SphereGeometry(0.96, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), glassM, 0, Y, 2.6); dm.rotation.x = Math.PI / 2; dm.castShadow = false; dm.renderOrder = 3;
  add(new THREE.CircleGeometry(0.98, 28), dark, 0, Y, 2.05);
  { const suit = M({ color: 0x2c5a8a, roughness: 0.8 }), skin = M({ color: 0xc99a7a, roughness: 0.75 });
    add(new THREE.BoxGeometry(0.5, 0.8, 0.12), dark, 0, Y - 0.1, 2.2); add(new THREE.CapsuleGeometry(0.17, 0.3, 4, 10), suit, 0, Y - 0.1, 2.38); add(new THREE.SphereGeometry(0.125, 14, 10), skin, 0, Y + 0.36, 2.42);
    add(new THREE.SphereGeometry(0.135, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.5), M({ color: 0x3a2a1e, roughness: 0.9 }), 0, Y + 0.38, 2.4); add(new THREE.TorusGeometry(0.13, 0.02, 5, 14, Math.PI), dark, 0, Y + 0.38, 2.42);
    for (const sx of [-1, 1]) { strut(V(sx * 0.2, Y + 0.1, 2.4), V(sx * 0.3, Y - 0.15, 2.75), 0.04, suit); add(new THREE.SphereGeometry(0.035, 8, 6), dark, sx * 0.3, Y - 0.2, 2.8); strut(V(sx * 0.3, Y - 0.5, 2.8), V(sx * 0.3, Y - 0.2, 2.8), 0.012, steel); }
    add(new THREE.BoxGeometry(1.0, 0.3, 0.3), dark, 0, Y - 0.55, 2.85).rotation.x = -0.5; for (let k = 0; k < 6; k++) add(new THREE.SphereGeometry(0.022, 6, 5), GLOW([0x40ffb0, 0xffb030, 0xff5050][k % 3], 2.5), -0.3 + k * 0.12, Y - 0.42, 2.95);
    add(new THREE.BoxGeometry(0.34, 0.2, 0.02), GLOW(0x2ad0a0, 1.2), 0, Y - 0.62, 3.0).rotation.x = -0.5; }
  // the sail: hatch and wheel, periscope, snorkel, aerial, a lamp, bow planes
  const ss = new THREE.Shape(); ss.absellipse(0, 0, 0.42, 1.15, 0, Math.PI * 2);
  const sail = add(new THREE.ExtrudeGeometry(ss, { depth: 1.0, bevelEnabled: true, bevelThickness: 0.08, bevelSize: 0.06, bevelSegments: 3, curveSegments: 24 }), paint, 0, Y + 1.1, 0.25); sail.rotation.x = -Math.PI / 2;
  add(new THREE.CylinderGeometry(0.34, 0.34, 0.08, 20), steel, 0, Y + 2.22, 0.5); add(new THREE.TorusGeometry(0.16, 0.02, 6, 16), dark, 0, Y + 2.3, 0.5).rotation.x = Math.PI / 2; for (const a of [0, Math.PI / 2]) add(new THREE.BoxGeometry(0.32, 0.02, 0.025), dark, 0, Y + 2.3, 0.5).rotation.y = a;
  strut(V(0, Y + 2.15, -0.1), V(0, Y + 3.0, -0.1), 0.035, steel); add(new THREE.BoxGeometry(0.1, 0.1, 0.16), dark, 0, Y + 3.02, -0.06); add(new THREE.CircleGeometry(0.035, 10), port, 0, Y + 3.02, 0.022);
  strut(V(0.15, Y + 2.15, -0.5), V(0.15, Y + 2.7, -0.5), 0.045, dark); strut(V(-0.15, Y + 2.15, -0.55), V(-0.2, Y + 3.3, -0.65), 0.008, dark, null, 4);
  add(new THREE.SphereGeometry(0.05, 8, 6), GLOW(0xff3020, 3), 0, Y + 2.24, -0.8);
  for (const sx of [-1, 1]) { const pl = add(new THREE.BoxGeometry(0.9, 0.05, 0.45), paint, sx * 0.8, Y + 1.6, 0.4); pl.rotation.z = sx * 0.04; }
  add(new THREE.PlaneGeometry(0.7, 0.34), M({ map: signTexture(o.sign || 'DSV-7', navy ? '#e8e8e8' : '#17191c', navy ? '#3a4046' : '#f2b90c', 256, 128), roughness: 0.5 }), 0.485, Y + 1.6, 0.15).rotation.y = Math.PI / 2;
  // ballast tanks on brackets, skids under them
  for (const sx of [-1, 1]) { const bt = add(new THREE.CapsuleGeometry(0.34, 3.6, 6, 16), white, sx * 1.42, Y - 0.75, -0.3); bt.rotation.x = Math.PI / 2;
    for (const z of [-1.6, -0.3, 1.0]) { add(new THREE.TorusGeometry(0.35, 0.025, 5, 18), dark, sx * 1.42, Y - 0.75, z); strut(V(sx * 1.0, Y - 0.6, z), V(sx * 1.25, Y - 0.7, z), 0.04, steel); }
    strut(V(sx * 1.1, 0.07, -2.0), V(sx * 1.1, 0.07, 1.9), 0.06, dark); strut(V(sx * 1.1, 0.07, 1.9), V(sx * 1.1, 0.35, 2.3), 0.06, dark, null, 8, 0.04); for (const z of [-1.4, 1.2]) strut(V(sx * 0.8, Y - 1.1, z), V(sx * 1.1, 0.08, z), 0.04, steel);
    // portholes
    for (const z of [-1.0, 0.0, 1.65]) { const a = 0.42, px = Math.cos(a) * 1.31, py = Math.sin(a) * 1.31; const rm = add(new THREE.TorusGeometry(0.2, 0.04, 8, 20), steel, sx * px, Y + py, z); rm.rotation.y = sx * Math.PI / 2; rm.rotation.x = -sx * 0; rm.rotateX(-a * 0); const gl = add(new THREE.CircleGeometry(0.2, 20), port, sx * (px + 0.012), Y + py, z); gl.rotation.y = sx * Math.PI / 2; }
    // a side thruster in its duct
    const th = new THREE.Group(); th.position.set(sx * 1.5, Y + 0.25, -2.0); g.add(th); add(new THREE.CylinderGeometry(0.3, 0.3, 0.36, 20, 1, true), M({ color: 0xe8641a, roughness: 0.4, metalness: 0.3, side: THREE.DoubleSide }), 0, 0, 0, th).rotation.x = Math.PI / 2; strut(V(-sx * 0.32, 0, 0), V(-sx * 0.1, 0, 0), 0.05, steel, th);
    add(new THREE.SphereGeometry(0.09, 10, 8), dark, 0, 0, 0, th).scale.z = 1.6; const pr = live(0, 0, 0, th); for (let k = 0; k < 4; k++) { const b = add(new THREE.BoxGeometry(0.05, 0.26, 0.1), steel, 0, 0, 0, pr); b.geometry.translate(0, 0.14, 0); b.rotation.z = k * Math.PI / 2; b.rotateY(0.5); } pr.userData.spin = 1; (g.userData.props = g.userData.props || []).push(pr); }
  // the tail: rudders and planes, the shroud, the propeller
  for (const a of [0, Math.PI / 2, Math.PI, Math.PI * 1.5]) { const fn = new THREE.Group(); fn.position.set(0, Y, -3.2); fn.rotation.z = a; g.add(fn); const fsh = new THREE.Shape(); fsh.moveTo(0.3, 0.55); fsh.lineTo(1.25, 0.15); fsh.lineTo(1.25, -0.4); fsh.lineTo(0.5, -0.55); fsh.closePath();
    const f = add(new THREE.ExtrudeGeometry(fsh, { depth: 0.07, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 1 }), a % Math.PI === 0 ? orange : paint, 0, 0, 0, fn); f.rotation.x = Math.PI / 2; f.position.y = 0.035; }
  const shroud = add(new THREE.CylinderGeometry(0.86, 0.78, 0.5, 32, 1, true), M({ color: 0x17191c, roughness: 0.5, metalness: 0.4, side: THREE.DoubleSide }), 0, Y, -4.05); shroud.rotation.x = Math.PI / 2; for (const z of [-3.8, -4.3]) add(new THREE.TorusGeometry(z < -4 ? 0.78 : 0.86, 0.03, 6, 32), steel, 0, Y, z);
  const prop = live(0, Y, -4.12); add(new THREE.SphereGeometry(0.16, 12, 8), steel, 0, 0, -0.05, prop).scale.z = 1.8; for (let k = 0; k < 5; k++) { const b = add(new THREE.BoxGeometry(0.2, 0.62, 0.04), steel, 0, 0, 0, prop); b.geometry.translate(0, 0.4, 0); b.rotation.z = k / 5 * Math.PI * 2; b.rotateY(0.55); }
  (g.userData.props = g.userData.props || []).push(prop);
  // lights on a bar over the bow, the arms, the sample basket, a sonar head, lifting eyes
  strut(V(-1.0, Y + 1.12, 2.3), V(1.0, Y + 1.12, 2.3), 0.035, dark); for (const sx of [-1, 1]) strut(V(sx * 0.7, Y + 0.95, 1.9), V(sx * 0.7, Y + 1.12, 2.3), 0.03, dark);
  for (const x of [-0.9, -0.3, 0.3, 0.9]) { const lh = add(new THREE.CylinderGeometry(0.13, 0.1, 0.2, 14), dark, x, Y + 1.12, 2.42); lh.rotation.x = Math.PI / 2 + 0.25; add(new THREE.CircleGeometry(0.115, 14), lampM, x, Y + 1.093, 2.522).rotation.x = 0.25; }
  const armed = o.armed !== undefined ? !!o.armed : navy;
  if (!armed) {
  for (const sx of [-1, 1]) { const A = [V(sx * 0.75, Y - 0.85, 2.3), V(sx * 0.85, Y - 0.7, 3.1), V(sx * 0.6, Y - 1.05, 3.75)]; strut(A[0], A[1], 0.05, orange); strut(A[1], A[2], 0.04, steel); for (const p of A) add(new THREE.SphereGeometry(0.07, 10, 8), dark, p.x, p.y, p.z);
    for (const k of [-1, 1]) strut(A[2], V(A[2].x + k * 0.09, A[2].y - 0.1, A[2].z + 0.25), 0.015, steel, null, 5); }
  { const by = Y - 1.35, bz = 2.9; for (const [a, b] of [[V(-0.45, by, bz - 0.3), V(0.45, by, bz - 0.3)], [V(0.45, by, bz - 0.3), V(0.45, by, bz + 0.3)], [V(0.45, by, bz + 0.3), V(-0.45, by, bz + 0.3)], [V(-0.45, by, bz + 0.3), V(-0.45, by, bz - 0.3)]]) { strut(a, b, 0.014, steel, null, 5); strut(V(a.x, by - 0.22, a.z), V(b.x, by - 0.22, b.z), 0.014, steel, null, 5); strut(a, V(a.x, by - 0.22, a.z), 0.014, steel, null, 5); }
    for (let k = 0; k < 4; k++) add(new THREE.DodecahedronGeometry(0.08, 0), M({ color: [0x6a5a4a, 0x8a4a3a, 0x4a5a5a][k % 3], roughness: 0.9 }), -0.25 + k * 0.17, by - 0.14, bz - 0.05 + (k % 2) * 0.12); strut(V(0, Y - 1.1, 2.3), V(0, by, bz - 0.3), 0.025, steel); }
  } else {
    // two torpedo tubes slung under the bow on straps, their outer doors open; a fish shows in each mouth
    const gm = M({ color: 0x22262a, roughness: 0.5, metalness: 0.6 }), fishM = PAINT(0xd8d8d0);
    for (const sx of [-1, 1]) { const tx = sx * 0.62, ty = Y - 1.3;
      const tb = add(new THREE.CylinderGeometry(0.23, 0.23, 2.9, 22, 1, true), PAINT(paint.color.getHex(), { side: THREE.DoubleSide, roughness: 0.6, clearcoat: 0.1 }), tx, ty, 1.05); tb.rotation.x = Math.PI / 2;
      add(new THREE.TorusGeometry(0.23, 0.035, 8, 24), steel, tx, ty, 2.5); for (const z of [0.0, 1.0, 2.0]) add(new THREE.TorusGeometry(0.245, 0.02, 5, 22), gm, tx, ty, z);
      add(new THREE.SphereGeometry(0.23, 18, 10, 0, Math.PI * 2, 0, Math.PI / 2), paint, tx, ty, -0.4).rotation.x = -Math.PI / 2;
      add(new THREE.CircleGeometry(0.225, 20), M({ color: 0x050607, roughness: 1 }), tx, ty, 2.2);
      const fz = add(new THREE.SphereGeometry(0.17, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), fishM, tx, ty, 2.24); fz.rotation.x = Math.PI / 2; fz.scale.y = 1.3;
      for (const z of [0.3, 1.7]) strut(V(sx * 0.5, Y - 0.98, z), V(tx, ty + 0.2, z), 0.05, steel);
      const door = add(new THREE.CylinderGeometry(0.235, 0.235, 0.04, 20), gm, tx + sx * 0.3, ty - 0.02, 2.52); door.rotation.z = Math.PI / 2; door.rotation.y = 0.2 * sx; }
    g.userData.tubes = [V(-0.62, Y - 1.3, 2.7), V(0.62, Y - 1.3, 2.7)];
  }
  add(new THREE.SphereGeometry(0.16, 14, 10), dark, 0, Y - 1.3, 1.2);
  for (const z of [-1.2, 1.5]) add(new THREE.TorusGeometry(0.09, 0.022, 6, 12), steel, 0, Y + 1.36, z < 0 ? z : z + 0.4);
  bake(g);
  const probe = new THREE.Mesh(new THREE.BoxGeometry(0.01, 0.01, 0.01), dark); probe.position.set(0, Y, 0); probe.frustumCulled = false; g.add(probe);
  const run = o.running !== false;
  onMove(g, probe, (d, dt) => { const v = Math.abs(d) / dt; const w = (run ? 3 : 0) + Math.min(30, v * 6); for (const p of g.userData.props) p.rotation.z += dt * w * (p.userData.spin ? 1.6 : 1); });
  return g;
}

// ── TRACTOR ────────────────────────────────────────────────────────────────────────────────────────────
// A farm tractor: a long bonnet in the sentence's paint over a cast engine, a slatted grille between two
// lamps, an exhaust stack with its rain flap, small ribbed front wheels on a pivoting axle and tall rear
// wheels with chevron lugs under round mudguards, a sprung seat with the farmer on it in a straw hat,
// a steering wheel on its column, a roll bar with a beacon, front weights, a drawbar and lift arms behind.
function tractor(o) {
  const g = new THREE.Group(), { add, strut, live } = kit(g);
  const paint = PAINT(o.paint || 0xc22a1e, { clearcoat: 0.6 }), rim = PAINT(0xe8c020, { clearcoat: 0.4 }), dark = M({ color: 0x1c1d1f, roughness: 0.7, metalness: 0.3 });
  const iron = M({ color: 0x3a3c40, roughness: 0.55, metalness: 0.6 }), steel = M({ color: 0xb0b4b8, roughness: 0.3, metalness: 0.6 }), rubber = M({ color: 0x121213, roughness: 0.95 });
  const RR = 0.82, FR = 0.44, RZ = -0.85, FZ = 1.55, RX = 0.86, FX = 0.66;
  // the engine and gearbox: one cast spine from the front axle to the rear, sump, block, bell housing
  add(new THREE.BoxGeometry(0.46, 0.5, 2.3), iron, 0, 0.95, 0.5); add(new THREE.BoxGeometry(0.56, 0.3, 0.9), iron, 0, 0.72, 0.9); add(new THREE.BoxGeometry(0.62, 0.62, 0.95), iron, 0, 0.92, -0.75);
  for (const sx of [-1, 1]) { add(new THREE.CylinderGeometry(0.08, 0.08, 0.5, 10), steel, sx * 0.3, 1.0, 0.95).rotation.x = Math.PI / 2; add(new THREE.BoxGeometry(0.06, 0.24, 0.3), dark, sx * 0.27, 0.95, 0.35); for (let k = 0; k < 4; k++) add(new THREE.CylinderGeometry(0.018, 0.018, 0.05, 6), steel, sx * 0.24, 1.14, 0.55 + k * 0.2).rotation.z = Math.PI / 2; }
  // the bonnet: a rounded shell over it, louvres down each side, a filler cap, the badge
  const hood = add(new THREE.ExtrudeGeometry(roundRect(0.78, 0.6, 0.16), { depth: 1.75, bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03, bevelSegments: 2, curveSegments: 10 }), paint, 0, 1.2, 0.2);
  for (const sx of [-1, 1]) { for (let k = 0; k < 7; k++) add(new THREE.BoxGeometry(0.012, 0.2, 0.035), dark, sx * 0.425, 1.48, 0.55 + k * 0.14).rotation.z = sx * 0.0; add(new THREE.BoxGeometry(0.012, 0.05, 1.5), rim, sx * 0.425, 1.3, 1.05); }
  add(new THREE.CylinderGeometry(0.05, 0.05, 0.05, 12), steel, 0, 1.845, 1.6);
  // the nose: a grille of slats in a frame, a lamp either side on a stalk
  add(new THREE.BoxGeometry(0.7, 0.56, 0.05), dark, 0, 1.5, 2.0); for (let k = 0; k < 8; k++) add(new THREE.BoxGeometry(0.62, 0.022, 0.03), steel, 0, 1.28 + k * 0.064, 2.03);
  add(new THREE.BoxGeometry(0.035, 0.56, 0.04), paint, 0, 1.5, 2.035);
  for (const sx of [-1, 1]) { strut(V(sx * 0.4, 1.55, 1.85), V(sx * 0.58, 1.6, 1.85), 0.02, dark); const lh = add(new THREE.CylinderGeometry(0.1, 0.07, 0.14, 16), paint, sx * 0.6, 1.6, 1.9); lh.rotation.x = Math.PI / 2; add(new THREE.CircleGeometry(0.088, 16), GLOW(0xfff2cc, 3.5), sx * 0.6, 1.6, 1.972); }
  // the exhaust stack with a muffler and a rain flap, the air cleaner beside it
  strut(V(0.22, 1.8, 1.05), V(0.22, 2.05, 1.05), 0.035, steel); strut(V(0.22, 2.05, 1.05), V(0.22, 2.45, 1.05), 0.07, dark); strut(V(0.22, 2.45, 1.05), V(0.22, 2.78, 1.05), 0.032, steel); add(new THREE.CylinderGeometry(0.045, 0.045, 0.012, 10), dark, 0.22, 2.8, 1.02).rotation.x = 0.5;
  strut(V(-0.22, 1.8, 0.75), V(-0.22, 2.1, 0.75), 0.06, dark); add(new THREE.SphereGeometry(0.075, 10, 8, 0, Math.PI * 2, 0, Math.PI / 2), steel, -0.22, 2.1, 0.75);
  // front axle on its pivot, with weights hung ahead of it
  add(new THREE.BoxGeometry(1.2, 0.1, 0.12), iron, 0, FR + 0.02, FZ); add(new THREE.BoxGeometry(0.2, 0.3, 0.2), iron, 0, FR + 0.2, FZ);
  for (let k = 0; k < 5; k++) add(new THREE.BoxGeometry(0.07, 0.34, 0.26), dark, -0.18 + k * 0.09, 0.98, 2.14); add(new THREE.BoxGeometry(0.56, 0.06, 0.2), iron, 0, 1.12, 2.08);
  const wheels = [];
  const wheel = (x, z, R, W, lugs, sx) => { const Wg = live(x, R, z); const tyre = add(new THREE.TorusGeometry(R - W * 0.28, W * 0.3, 12, 36), rubber, 0, 0, 0, Wg); tyre.rotation.y = Math.PI / 2; tyre.scale.z = W / (W * 0.6);
    add(new THREE.CylinderGeometry(R * 0.62, R * 0.62, W * 0.6, 28), rim, 0, 0, 0, Wg).rotation.z = Math.PI / 2; add(new THREE.CylinderGeometry(R * 0.5, R * 0.56, W * 0.3, 28), PAINT(0xc8a818, { clearcoat: 0.3 }), sx * W * 0.2, 0, 0, Wg).rotation.z = Math.PI / 2;
    add(new THREE.CylinderGeometry(R * 0.16, R * 0.16, W * 0.8, 14), iron, 0, 0, 0, Wg).rotation.z = Math.PI / 2; for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2; add(new THREE.CylinderGeometry(0.022, 0.022, 0.03, 6), steel, sx * W * 0.36, Math.cos(a) * R * 0.3, Math.sin(a) * R * 0.3, Wg).rotation.z = Math.PI / 2; }
    // the lugs: chevron bars on a rear tyre, ribs round a front one
    if (lugs) for (let k = 0; k < lugs; k++) { const a = k / lugs * Math.PI * 2; for (const h of [-1, 1]) { const lg = new THREE.Group(); lg.rotation.x = a + (h > 0 ? Math.PI / lugs : 0); Wg.add(lg); const b = add(new THREE.BoxGeometry(W * 0.52, 0.07, 0.075), rubber, h * W * 0.24, R - 0.03, 0, lg); b.rotation.y = h * 0.5; } }
    else for (const dx of [-0.07, 0, 0.07]) add(new THREE.TorusGeometry(R, 0.018, 5, 36), rubber, dx, 0, 0, Wg).rotation.y = Math.PI / 2;
    Wg.userData.r = R; wheels.push(Wg); return Wg; };
  for (const sx of [-1, 1]) { wheel(sx * RX, RZ, RR, 0.44, 18, sx); wheel(sx * FX, FZ, FR, 0.24, 0, sx);
    strut(V(sx * 0.3, RR, RZ), V(sx * (RX - 0.2), RR, RZ), 0.09, iron);
    // a mudguard round the top of each rear wheel, a lamp on it
    const mgG = new THREE.CylinderGeometry(RR + 0.09, RR + 0.09, 0.5, 28, 1, true, Math.PI / 2 - 0.85, 1.95); mgG.rotateZ(Math.PI / 2); add(mgG, PAINT(paint.color.getHex(), { side: THREE.DoubleSide, clearcoat: 0.6 }), sx * RX, RR, RZ);
    add(new THREE.BoxGeometry(0.05, 0.5, 1.0), paint, sx * (RX - 0.27), RR + 0.62, RZ - 0.05);
    add(new THREE.BoxGeometry(0.1, 0.07, 0.04), GLOW(0xff2a18, 2.5), sx * RX, RR + 0.55, RZ - 0.92); }
  // the platform, the seat on its spring, the wheel on its column, levers, pedals
  add(new THREE.BoxGeometry(1.1, 0.05, 0.9), dark, 0, 1.05, -0.15); add(new THREE.BoxGeometry(0.5, 0.5, 0.06), paint, 0, 1.5, 0.2);
  strut(V(0, 1.2, -0.8), V(0, 1.42, -0.72), 0.03, steel); const seat = add(new THREE.BoxGeometry(0.5, 0.08, 0.46), dark, 0, 1.46, -0.7); const sb = add(new THREE.BoxGeometry(0.5, 0.34, 0.07), dark, 0, 1.66, -0.93); sb.rotation.x = -0.15;
  strut(V(0, 1.45, 0.2), V(0, 1.95, -0.12), 0.025, dark); const sw = add(new THREE.TorusGeometry(0.19, 0.02, 8, 24), dark, 0, 1.96, -0.13); sw.rotation.x = -Math.PI / 2 + 0.55; for (const a of [0, 2.1, 4.2]) { const sp = add(new THREE.BoxGeometry(0.36, 0.012, 0.022), steel, 0, 1.96, -0.13); sp.rotation.x = 0.55; sp.rotateY(a); }
  for (const [x, c] of [[0.38, 0xd22a1e], [0.46, 0x1c1d1f]]) { strut(V(x, 1.08, -0.3), V(x + 0.03, 1.55, -0.25), 0.014, steel, null, 6); add(new THREE.SphereGeometry(0.035, 8, 6), M({ color: c, roughness: 0.5 }), x + 0.03, 1.57, -0.25); }
  for (const sx of [-1, 1]) add(new THREE.BoxGeometry(0.12, 0.02, 0.16), steel, sx * 0.35, 1.14, 0.12).rotation.x = -0.5;
  // the farmer: check shirt, dungarees, boots on the pedals, hands on the wheel, a straw hat
  if (o.rider !== false) { const shirt = M({ color: o.shirt || 0xb8402e, roughness: 0.9 }), denim = M({ color: 0x35517a, roughness: 0.9 }), skin = M({ color: 0xc99a7a, roughness: 0.75 }), straw = M({ color: 0xd9bd6a, roughness: 0.9 }), boot = M({ color: 0x3a2a1c, roughness: 0.85 });
    const body = add(new THREE.CapsuleGeometry(0.19, 0.34, 4, 12), shirt, 0, 1.87, -0.72); body.rotation.x = 0.08; add(new THREE.BoxGeometry(0.3, 0.3, 0.2), denim, 0, 1.78, -0.68); add(new THREE.CapsuleGeometry(0.2, 0.08, 4, 10), denim, 0, 1.58, -0.7);
    for (const sx of [-1, 1]) { strut(V(sx * 0.11, 1.56, -0.65), V(sx * 0.17, 1.52, -0.22), 0.085, denim); strut(V(sx * 0.17, 1.52, -0.22), V(sx * 0.3, 1.2, 0.08), 0.07, denim); add(new THREE.BoxGeometry(0.11, 0.09, 0.26), boot, sx * 0.31, 1.17, 0.13);
      strut(V(sx * 0.22, 2.05, -0.7), V(sx * 0.27, 1.86, -0.42), 0.055, shirt); strut(V(sx * 0.27, 1.86, -0.42), V(sx * 0.17, 1.97, -0.17), 0.045, shirt); add(new THREE.SphereGeometry(0.05, 8, 6), skin, sx * 0.17, 1.98, -0.15);
      strut(V(sx * 0.09, 2.08, -0.62), V(sx * 0.11, 1.75, -0.6), 0.02, denim, null, 6); }
    add(new THREE.CylinderGeometry(0.06, 0.07, 0.1, 10), skin, 0, 2.17, -0.71); add(new THREE.SphereGeometry(0.135, 16, 12), skin, 0, 2.31, -0.7); add(new THREE.SphereGeometry(0.02, 6, 5), M({ color: 0xb07a5a, roughness: 0.8 }), 0, 2.29, -0.565);
    for (const sx of [-1, 1]) add(new THREE.SphereGeometry(0.016, 6, 5), dark, sx * 0.05, 2.33, -0.578);
    add(new THREE.CylinderGeometry(0.3, 0.32, 0.02, 24), straw, 0, 2.4, -0.7); add(new THREE.CylinderGeometry(0.13, 0.15, 0.13, 18), straw, 0, 2.47, -0.7); add(new THREE.CylinderGeometry(0.152, 0.152, 0.03, 18), M({ color: 0x7a2a1e, roughness: 0.8 }), 0, 2.425, -0.7); }
  // a roll bar behind the seat with an amber beacon, the drawbar, lift arms and top link
  for (const sx of [-1, 1]) strut(V(sx * 0.5, 1.2, -1.2), V(sx * 0.5, 2.62, -1.25), 0.035, dark); strut(V(-0.5, 2.62, -1.25), V(0.5, 2.62, -1.25), 0.035, dark);
  add(new THREE.CylinderGeometry(0.05, 0.06, 0.04, 10), dark, 0.3, 2.67, -1.25); const beacon = add(new THREE.CylinderGeometry(0.045, 0.045, 0.09, 10), GLOW(0xffa010, 3), 0.3, 2.73, -1.25); beacon.userData.live = true;
  add(new THREE.BoxGeometry(0.14, 0.05, 0.75), iron, 0, 0.5, -1.5); add(new THREE.CylinderGeometry(0.03, 0.03, 0.12, 8), steel, 0, 0.56, -1.8);
  for (const sx of [-1, 1]) { strut(V(sx * 0.28, 0.75, -1.15), V(sx * 0.42, 0.55, -1.95), 0.03, iron); strut(V(sx * 0.3, 1.25, -1.25), V(sx * 0.4, 0.62, -1.7), 0.018, steel, null, 6); add(new THREE.SphereGeometry(0.05, 8, 6), steel, sx * 0.42, 0.55, -1.95); }
  strut(V(0, 1.2, -1.22), V(0, 1.0, -1.85), 0.025, steel);
  bake(g);
  let t = 0;
  onMove(g, beacon, (d, dt) => { for (const Wg of wheels) Wg.rotation.x += d / Wg.userData.r; t += dt; beacon.scale.setScalar((t * 1.2) % 1 < 0.5 ? 1 : 0.55); });
  g.userData.wheels = wheels; return g;
}

const BUILD = { bicycle, bus, tank, helicopter, rocket, ufo, submarine, tractor };
export function buildVehicle(kind, opts) {
  const f = BUILD[kind]; if (!f) return null;
  const v = f(opts || {}); v.userData.procVehicle = kind; v.userData.size = VEHICLE_SIZE[kind]; return v;
}
