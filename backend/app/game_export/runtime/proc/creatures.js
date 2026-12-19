// CREATURES BUILT IN CODE (2026-12-18). "A deep sea diver ... escapes a giant squid" was chased by a shark:
// the library has no squid and no octopus, and a body of eight arms that curl is not something a rigid
// stand-in can play. A cephalopod is built here in metres, arms leading along +Z, lying at y = 0 through its
// middle: a mantle with its fins, a head with the two great eyes, a siphon, eight arms and (a squid) two long
// tentacles ending in clubs. Every arm is one tube whose rings are laid along a curve again each frame, so
// the arms trail, curl and open and close with the stroke, and draw together when the animal moves fast.
//   buildCreature(kind, { size, seed, tint }) -> THREE.Group      kind: 'squid' | 'octopus'
//   size is the mantle length in metres (a giant squid: about 2)
import * as THREE from 'three';

export function creatureKind(name) {
  const n = String(name || '').toLowerCase().replace(/_/g, ' ').trim();
  if (/\b(squids?|krakens?|cuttlefish|calamari)$/.test(n)) return 'squid';
  if (/\b(octopus|octopuses|octopi|octopods?)$/.test(n)) return 'octopus';
  if (/\b(crabs?|lobsters?)$/.test(n)) return 'crab';
  if (/\b(mantas?|rays?|stingrays?)$/.test(n)) return 'ray';
  if (/\bpenguins?$/.test(n)) return 'penguin';
  return null;
}

function skinTexture(seed, base, dark, pale) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d');
  let s = (seed | 0) * 9301 + 49297; const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  x.fillStyle = base; x.fillRect(0, 0, 256, 256);
  // chromatophores: thousands of small dark and pale spots, thicker in drifts
  for (let k = 0; k < 2600; k++) { const px = rnd() * 256, py = rnd() * 256, r = 0.6 + rnd() * rnd() * 3.2;
    x.fillStyle = rnd() < 0.62 ? dark : pale; x.globalAlpha = 0.18 + rnd() * 0.4; x.beginPath(); x.arc(px, py, r, 0, 6.283); x.fill(); }
  for (let k = 0; k < 14; k++) { const px = rnd() * 256, py = rnd() * 256, r = 18 + rnd() * 30, g = x.createRadialGradient(px, py, 0, px, py, r);
    g.addColorStop(0, dark); g.addColorStop(1, 'rgba(0,0,0,0)'); x.globalAlpha = 0.22; x.fillStyle = g; x.fillRect(px - r, py - r, r * 2, r * 2); }
  x.globalAlpha = 1;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
// an arm's skin: the same hide, and down the inner side a pale band with two rows of suckers
function armTexture(seed, base, dark, pale, under) {
  const c = document.createElement('canvas'); c.width = 128; c.height = 128; const x = c.getContext('2d');
  let s = (seed | 0) * 9301 + 49297; const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  x.fillStyle = base; x.fillRect(0, 0, 128, 128);
  for (let k = 0; k < 700; k++) { x.fillStyle = rnd() < 0.62 ? dark : pale; x.globalAlpha = 0.18 + rnd() * 0.4; x.beginPath(); x.arc(rnd() * 128, rnd() * 128, 0.5 + rnd() * 1.8, 0, 6.283); x.fill(); }
  x.globalAlpha = 1;
  const g = x.createLinearGradient(40, 0, 88, 0); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.25, under); g.addColorStop(0.75, under); g.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = g; x.fillRect(40, 0, 48, 128);
  for (let r = 0; r < 4; r++) for (const u of [55, 73]) { const cy = r * 32 + (u === 55 ? 8 : 24);
    x.fillStyle = '#fff4ea'; x.beginPath(); x.arc(u, cy, 6.4, 0, 6.283); x.fill();
    x.fillStyle = 'rgba(120,40,40,0.75)'; x.beginPath(); x.arc(u, cy, 3.1, 0, 6.283); x.fill();
    x.fillStyle = 'rgba(40,8,8,0.8)'; x.beginPath(); x.arc(u, cy, 1.3, 0, 6.283); x.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}

const RAD = 10;      // sides of an arm's tube
function armMesh(rings, mat) {
  const n = (rings + 1) * (RAD + 1), pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uv = new Float32Array(n * 2), idx = [];
  for (let i = 0; i <= rings; i++) for (let j = 0; j <= RAD; j++) { const k = i * (RAD + 1) + j; uv[k * 2] = j / RAD; uv[k * 2 + 1] = i / rings; }
  for (let i = 0; i < rings; i++) for (let j = 0; j < RAD; j++) { const a = i * (RAD + 1) + j, b = a + RAD + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('normal', new THREE.BufferAttribute(nor, 3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
  const m = new THREE.Mesh(g, mat); m.castShadow = true; m.frustumCulled = false; return m;
}

// A CRAB AND A RAY (2026-12-19). "a diver photographs a jellyfish, a crab and a manta ray" had no crab (the
// library has none, so it was skipped) and a plain fish for the ray. Both are built here.
//   crab: size is the shell's width. It stands on y = 0 and travels along +Z, which for a crab is sideways:
//         eight legs in two fans that step in turn, two claws carried in front, eyes on stalks.
//   ray:  size is the wingspan. One skin over a diamond plan, re-laid each frame so the wings beat from the
//         shoulder to the tip; dark above with pale shoulder marks, white below; horns, eyes, a whip of a tail.
function speedOf(g) { const lp = new THREE.Vector3(), np = new THREE.Vector3(); let lt = 0, has = false, sp = 0;
  return () => { const now = performance.now() / 1000; if (now <= lt) return [now, sp, false]; g.getWorldPosition(np);
    if (has) { const dt = Math.min(0.1, now - lt), v = np.distanceTo(lp) / Math.max(dt, 1e-3); sp += ((v > 40 ? 0 : v) - sp) * Math.min(1, dt * 4); }
    lp.copy(np); lt = now; has = true; return [now, sp, true]; }; }

function buildCrab(o) {
  const W = Math.max(0.08, o.size || 0.22), seed = (o.seed | 0) || 7, g = new THREE.Group(); g.userData.procCreature = 'crab';
  const c = new THREE.Group(); c.rotation.y = -Math.PI / 2; g.add(c);            // the crab faces its own +Z; the group travels sideways to that
  const pals = [['#c2401f', '#7a1c0c', '#f0a070', '#f2dcc8'], ['#a8562a', '#5a2a10', '#e0b080', '#efe0c8'], ['#b83a3a', '#6a1416', '#f0a0a0', '#f4dcd4']], pal = pals[seed % 3];
  const skin = skinTexture(seed, pal[0], pal[1], pal[2]);
  const M = (extra) => { const m = new THREE.MeshPhysicalMaterial(Object.assign({ map: skin, roughness: 0.38, clearcoat: 0.8, clearcoatRoughness: 0.25 }, extra || {})); m.userData.noAutoTex = true; return m; };
  const shell = M(), pale = M({ map: null, color: new THREE.Color(pal[3]), roughness: 0.5 }), tipM = M({ map: null, color: 0x2a1410, roughness: 0.3 });
  const add = (geo, mat, par) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.frustumCulled = false; (par || c).add(m); return m; };
  const H = 0.22 * W;                                                              // the height the shell rides at
  const body = new THREE.Group(); body.position.y = H; c.add(body);
  // the carapace: wide, low, widest ahead of the middle, with a toothed front edge; the pale apron under it
  const cg = new THREE.SphereGeometry(0.5 * W, 32, 18), cp = cg.attributes.position;
  for (let i = 0; i < cp.count; i++) { const x = cp.getX(i), y = cp.getY(i), z = cp.getZ(i), f = z / (0.5 * W);
    const wide = 1 + 0.12 * f - 0.18 * f * f, teeth = z > 0 ? 1 + 0.03 * Math.cos(x / W * 34) * Math.max(0, 1 - Math.abs(y) / (0.12 * W)) : 1;
    cp.setXYZ(i, x * wide * teeth, y * (y > 0 ? 0.42 : 0.26), z * 0.7 * teeth); }
  cg.computeVertexNormals(); add(cg, shell, body);
  const ap = add(new THREE.SphereGeometry(0.44 * W, 24, 12), pale, body); ap.scale.set(1, 0.16, 0.62); ap.position.y = -0.07 * W;
  // eyes on stalks, close together at the front
  const eyes = [];
  for (const sx of [-1, 1]) { const st = new THREE.Group(); st.position.set(sx * 0.1 * W, 0.1 * W, 0.3 * W); body.add(st);
    add(new THREE.CylinderGeometry(0.012 * W, 0.016 * W, 0.12 * W, 8), shell, st).position.y = 0.06 * W;
    add(new THREE.SphereGeometry(0.03 * W, 12, 10), tipM, st).position.y = 0.13 * W; st.rotation.z = -sx * 0.2; st.rotation.x = 0.25; eyes.push(st); }
  // the mouth parts, a pale plate
  add(new THREE.BoxGeometry(0.16 * W, 0.06 * W, 0.03 * W), pale, body).position.set(0, -0.02 * W, 0.33 * W);
  // eight legs: hip (fan angle), thigh out and up, shin down to the ground with a dark point
  const legs = [], seg = (r0, r1, len, mat) => { const q = new THREE.CylinderGeometry(r1, r0, len, 8); q.translate(0, len / 2, 0); return new THREE.Mesh(q, mat); };
  for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) {
    const fan = (k - 1.5) * 0.46, hip = new THREE.Group(); hip.position.set(sx * (0.43 - Math.abs(k - 1.5) * 0.05) * W, -0.02 * W, (0.17 - k * 0.13) * W); hip.rotation.y = sx * fan; body.add(hip);
    const sw = new THREE.Group(); hip.add(sw);                                    // swings fore and aft and lifts
    const tl = (0.36 - Math.abs(k - 1.5) * 0.03) * W, th = seg(0.035 * W, 0.026 * W, tl, shell); th.castShadow = true; th.rotation.z = -sx * 1.2; sw.add(th);
    const knee = new THREE.Group(); knee.position.set(sx * Math.sin(1.2) * tl, Math.cos(1.2) * tl, 0); sw.add(knee);
    const sl = H + Math.cos(1.2) * tl - 0.02 * W, shLen = sl / Math.cos(0.42), sh = seg(0.026 * W, 0.008 * W, shLen, shell); sh.castShadow = true; sh.rotation.z = -sx * (Math.PI - 0.42); knee.add(sh);
    const tp = seg(0.012 * W, 0.002 * W, shLen * 0.3, tipM); tp.position.y = shLen * 0.72; sh.add(tp);
    legs.push({ sw, knee, sx, k, ph: (k % 2 ? Math.PI : 0) + (sx > 0 ? 0 : Math.PI) }); }
  // the claws: an arm in two parts, the hand, a fixed finger and one that opens
  const claws = [];
  for (const sx of [-1, 1]) { const big = sx > 0 ? 1.2 : 0.95, sh0 = new THREE.Group(); sh0.position.set(sx * 0.3 * W, -0.01 * W, 0.26 * W); body.add(sh0);
    const up = seg(0.04 * W, 0.045 * W, 0.2 * W, shell); up.rotation.set(Math.PI / 2 - 0.5, 0, -sx * 0.9); up.castShadow = true; sh0.add(up);
    const el = new THREE.Group(); el.position.y = 0.2 * W; up.add(el); el.rotation.z = sx * 1.5;
    const hand = add(new THREE.SphereGeometry(0.075 * W * big, 16, 12), shell, el); hand.scale.set(0.8, 1.5, 0.62); hand.position.y = 0.1 * W * big;
    const f1 = seg(0.035 * W * big, 0.006 * W, 0.15 * W * big, tipM); f1.position.set(-sx * 0.02 * W, 0.17 * W * big, 0); f1.rotation.z = -sx * 0.12; f1.castShadow = true; el.add(f1);
    const fp = new THREE.Group(); fp.position.set(sx * 0.03 * W, 0.16 * W * big, 0); el.add(fp);
    const f2 = seg(0.03 * W * big, 0.005 * W, 0.14 * W * big, tipM); f2.castShadow = true; fp.add(f2);
    claws.push({ sh0, fp, sx }); }
  const spd = speedOf(g), ph0 = (seed % 13) * 0.5; let gait = 0;
  cg.boundingSphere = new THREE.Sphere(new THREE.Vector3(), W * 1.2);
  body.children[0].onBeforeRender = () => { const [now, sp, fresh] = spd(); if (!fresh) return;
    const t = now + ph0, mv = Math.min(1, sp / (2.2 * W + 0.15)); gait += (0.016) * (2 + sp / Math.max(0.05, W) * 2.2) * (mv > 0.03 ? 1 : 0.12);
    for (const L of legs) { const s = Math.sin(gait + L.ph), cz = Math.cos(gait + L.ph), a = 0.06 + 0.3 * mv;
      L.sw.rotation.z = L.sx * a * s * 0.6;                                        // reach out and draw in: the sideways stride
      L.sw.rotation.x = a * 0.25 * s; L.knee.rotation.z = -L.sx * Math.max(0, cz) * a * 0.9; }
    body.position.y = H * (1 + 0.04 * Math.sin(gait * 2) * mv + 0.015 * Math.sin(t * 1.3));
    body.rotation.z = 0.03 * Math.sin(gait) * mv;
    for (const C of claws) { C.sh0.rotation.x = -0.12 - 0.1 * Math.sin(t * 0.9 + C.sx) - 0.25 * (1 - mv) * Math.max(0, Math.sin(t * 0.37 + C.sx * 2));
      C.fp.rotation.z = C.sx * (0.18 + 0.3 * Math.max(0, Math.sin(t * 1.7 + C.sx * 1.3))); }
    for (const e of eyes) e.rotation.x = 0.25 + 0.12 * Math.sin(t * 0.8 + e.position.x * 40); };
  g.userData.size = { h: 0.62 * W, len: 1.5 * W, w: 0.9 * W };
  return g;
}

function buildRay(o) {
  const S = Math.max(0.3, o.size || 1.6), seed = (o.seed | 0) || 7, g = new THREE.Group(); g.userData.procCreature = 'ray';
  const hs = S / 2, Lb = 0.5 * S, NU = 40, NV = 14;
  const tex = (top) => { const cv = document.createElement('canvas'); cv.width = 512; cv.height = 256; const x = cv.getContext('2d');
    let s = seed * 9301 + (top ? 49297 : 1234); const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
    if (top) { x.fillStyle = '#15191f'; x.fillRect(0, 0, 512, 256);
      for (let k = 0; k < 900; k++) { x.fillStyle = rnd() < 0.5 ? 'rgba(60,70,84,0.35)' : 'rgba(0,0,0,0.3)'; x.beginPath(); x.arc(rnd() * 512, rnd() * 256, 0.6 + rnd() * 2.4, 0, 6.3); x.fill(); }
      for (const sx of [-1, 1]) { const gx = 256 + sx * 86, gr = x.createRadialGradient(gx, 70, 4, gx, 86, 74); gr.addColorStop(0, 'rgba(228,232,236,0.95)'); gr.addColorStop(0.55, 'rgba(190,198,206,0.55)'); gr.addColorStop(1, 'rgba(190,198,206,0)');
        x.fillStyle = gr; x.beginPath(); x.ellipse(gx, 78, 62, 30, sx * 0.5, 0, 6.3); x.fill(); }                    // the pale shoulder marks
      const tg = x.createLinearGradient(0, 0, 512, 0); tg.addColorStop(0, 'rgba(120,130,140,0.5)'); tg.addColorStop(0.08, 'rgba(0,0,0,0)'); tg.addColorStop(0.92, 'rgba(0,0,0,0)'); tg.addColorStop(1, 'rgba(120,130,140,0.5)'); x.fillStyle = tg; x.fillRect(0, 0, 512, 256); }
    else { x.fillStyle = '#eef0ee'; x.fillRect(0, 0, 512, 256);
      for (let k = 0; k < 26; k++) { x.fillStyle = 'rgba(40,46,54,' + (0.35 + rnd() * 0.4) + ')'; x.beginPath(); x.ellipse(256 + (rnd() - 0.5) * 150, 120 + rnd() * 110, 3 + rnd() * 9, 2 + rnd() * 6, rnd() * 3, 0, 6.3); x.fill(); }
      x.strokeStyle = 'rgba(40,46,54,0.75)'; x.lineWidth = 2.2;
      for (const sx of [-1, 1]) for (let k = 0; k < 5; k++) { x.beginPath(); x.moveTo(256 + sx * (22 + k * 3), 62 + k * 15); x.quadraticCurveTo(256 + sx * (40 + k * 3), 66 + k * 15, 256 + sx * (56 + k * 2), 58 + k * 15); x.stroke(); }   // the gill slits
      const tg = x.createLinearGradient(0, 0, 512, 0); tg.addColorStop(0, 'rgba(50,56,64,0.7)'); tg.addColorStop(0.12, 'rgba(0,0,0,0)'); tg.addColorStop(0.88, 'rgba(0,0,0,0)'); tg.addColorStop(1, 'rgba(50,56,64,0.7)'); x.fillStyle = tg; x.fillRect(0, 0, 512, 256); }
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
  const MP = (extra) => { const m = new THREE.MeshPhysicalMaterial(Object.assign({ roughness: 0.4, clearcoat: 0.6, clearcoatRoughness: 0.35, side: THREE.DoubleSide }, extra)); m.userData.noAutoTex = true; return m; };
  const topM = MP({ map: tex(true) }), botM = MP({ map: tex(false) }), darkM = MP({ color: 0x15191f });
  const sheet = (mat) => { const n = (NU + 1) * (NV + 1), geo = new THREE.BufferGeometry(), uv = new Float32Array(n * 2), idx = [];
    for (let i = 0; i <= NU; i++) for (let j = 0; j <= NV; j++) { const k = i * (NV + 1) + j; uv[k * 2] = i / NU; uv[k * 2 + 1] = 1 - j / NV; }
    for (let i = 0; i < NU; i++) for (let j = 0; j < NV; j++) { const a = i * (NV + 1) + j, b2 = a + NV + 1; idx.push(a, a + 1, b2, b2, a + 1, b2 + 1); }
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(idx);
    const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.frustumCulled = false; g.add(m); return m; };
  const top = sheet(topM), bot = sheet(botM);
  const lay = (t, amp, rate) => { const P1 = top.geometry.attributes.position.array, P2 = bot.geometry.attributes.position.array;
    for (let i = 0; i <= NU; i++) { const u = i / NU * 2 - 1, a = Math.abs(u);
      const le = Lb * (0.5 - 0.62 * Math.pow(a, 1.35) + (a < 0.16 ? 0.05 * (1 - a / 0.16) : 0)), te = Lb * (-0.5 + 0.38 * a + 0.1 * a * (1 - a));
      const fl = hs * amp * Math.pow(a, 1.5) * Math.sin(t * rate - a * 1.9), lag = hs * amp * 0.35 * Math.pow(a, 1.5) * Math.cos(t * rate - a * 1.9);
      const x = u * hs * Math.cos(amp * 0.5 * a * Math.sin(t * rate - a * 1.9));                                  // the span draws in a little as the wing lifts
      for (let j = 0; j <= NV; j++) { const v = j / NV, z = le + (te - le) * v, th = 0.085 * S * Math.pow(1 - a, 1.25) * Math.pow(Math.sin(Math.PI * Math.pow(v, 0.8)), 0.75) + 0.0015 * S;
        const y = fl + lag * (v - 0.4), k = (i * (NV + 1) + j) * 3;
        P1[k] = x; P1[k + 1] = y + th; P1[k + 2] = z; P2[k] = x; P2[k + 1] = y - th * 0.55; P2[k + 2] = z; } }
    for (const m of [top, bot]) { m.geometry.attributes.position.needsUpdate = true; m.geometry.computeVertexNormals(); } };
  lay(0, 0.3, 2); top.geometry.boundingSphere = bot.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), S);
  { const na = bot.geometry.index.array; for (let i = 0; i < na.length; i += 3) { const q = na[i + 1]; na[i + 1] = na[i + 2]; na[i + 2] = q; } }   // the belly faces down
  // the horns that funnel water to the mouth, the eyes at their roots, and the tail
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = true; m.frustumCulled = false; g.add(m); return m; };
  const horns = [];
  for (const sx of [-1, 1]) { const hg = new THREE.CylinderGeometry(0.004 * S, 0.028 * S, 0.13 * S, 10, 6); hg.translate(0, 0.065 * S, 0);
    const hp = hg.attributes.position; for (let i = 0; i < hp.count; i++) { const y = hp.getY(i) / (0.13 * S); hp.setX(i, hp.getX(i) * (1 - 0.45 * y) - sx * 0.03 * S * y * y); hp.setZ(i, hp.getZ(i) * 0.45); } hg.computeVertexNormals();
    const h = add(hg, darkM, sx * 0.075 * S, 0.005 * S, Lb * 0.5); h.rotation.x = Math.PI / 2 - 0.1; horns.push(h);
    const e = add(new THREE.SphereGeometry(0.014 * S, 12, 10), MP({ color: 0x050506, roughness: 0.08, clearcoat: 1 }), sx * 0.115 * S, 0.022 * S, Lb * 0.43); e.castShadow = false; }
  const tg2 = new THREE.CylinderGeometry(0.008 * S, 0.001 * S, 0.44 * S, 8, 12); tg2.translate(0, 0.22 * S, 0); tg2.rotateX(-Math.PI / 2);
  const tail = add(tg2, darkM, 0, 0.01 * S, -Lb * 0.46), tp0 = tail.geometry.attributes.position.array.slice();
  const spd = speedOf(g), ph0 = (seed % 11) * 0.6;
  top.onBeforeRender = () => { const [now, sp, fresh] = spd(); if (!fresh) return; const t = now + ph0, fast = Math.min(1, sp / (1.2 + S));
    lay(t, 0.26 + 0.2 * fast, 1.5 + 1.6 * fast);
    const tp = tail.geometry.attributes.position; for (let i = 0; i < tp.count; i++) { const z = tp0[i * 3 + 2], s = -z / (0.44 * S); tp.setX(i, tp0[i * 3] + 0.05 * S * s * s * Math.sin(t * 1.8 - s * 3)); tp.setY(i, tp0[i * 3 + 1] + 0.03 * S * s * s * Math.sin(t * 1.5 - s * 2.2)); }
    tp.needsUpdate = true;
    for (const h of horns) h.rotation.z = 0.12 * Math.sin(t * 0.9 + h.position.x * 20); };
  g.userData.size = { h: 0.3 * S, len: 1.1 * S, w: S };
  return g;
}

// A PENGUIN (2026-12-19). The library's penguin stood on two long thin legs, a wading bird in a dinner jacket.
//   size is its height. It stands on y = 0 facing +Z: one plump body from tail to crown, black over the back
//   and head, white down the front, a gold patch at the throat; a beak, two eyes, two flippers that hang and
//   swing, two webbed feet that step, a stub of a tail. It rocks from foot to foot as it goes: a waddle.
function buildPenguin(o) {
  const H = Math.max(0.2, o.size || 0.8), seed = (o.seed | 0) || 7, g = new THREE.Group(); g.userData.procCreature = 'penguin';
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 512; { const x = cv.getContext('2d');
    x.fillStyle = '#15181d'; x.fillRect(0, 0, 512, 512);
    let s = seed * 9301 + 49297; const rnd = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
    for (let i = 0; i < 5000; i++) { const l = 20 + rnd() * 34; x.fillStyle = `rgba(${l | 0},${l + 4 | 0},${l + 12 | 0},0.35)`; x.fillRect(rnd() * 512, rnd() * 512, 1, 2 + rnd() * 4); }   // the lie of the feathers
    // the white front: u = 0 and u = 1 are the front of the body; v runs from the tail (canvas bottom) to the crown
    for (const cx of [0, 512]) { const gr = x.createRadialGradient(cx, 300, 10, cx, 300, 150); gr.addColorStop(0, '#fbfaf5'); gr.addColorStop(0.8, '#f3f1ea'); gr.addColorStop(1, 'rgba(243,241,234,0)');
      x.fillStyle = gr; x.save(); x.translate(cx, 300); x.scale(0.78, 1.5); x.translate(-cx, -300); x.beginPath(); x.arc(cx, 300, 150, 0, 6.283); x.fill(); x.restore();
      const gd = x.createRadialGradient(cx, 118, 4, cx, 118, 78); gd.addColorStop(0, 'rgba(250,196,60,0.95)'); gd.addColorStop(0.6, 'rgba(250,214,120,0.6)'); gd.addColorStop(1, 'rgba(250,230,170,0)');
      x.fillStyle = gd; x.save(); x.translate(cx, 118); x.scale(1.5, 0.7); x.translate(-cx, -118); x.beginPath(); x.arc(cx, 118, 78, 0, 6.283); x.fill(); x.restore(); }
    for (let i = 0; i < 1200; i++) { x.fillStyle = 'rgba(200,200,205,0.10)'; const u = (rnd() < 0.5 ? rnd() * 100 : 512 - rnd() * 100); x.fillRect(u, 110 + rnd() * 380, 1, 3 + rnd() * 5); } }
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.wrapS = THREE.RepeatWrapping; tex.anisotropy = 4;
  const M = (p) => { const m = new THREE.MeshPhysicalMaterial(Object.assign({ roughness: 0.55, metalness: 0, sheen: 0.7, sheenColor: new THREE.Color(0x8fa0c0), sheenRoughness: 0.45 }, p)); m.userData.noAutoTex = true; return m; };
  const featherM = M({ map: tex }), darkM = M({ color: 0x15181d }), beakM = M({ color: 0x2a2420, roughness: 0.4 }), goldM = M({ color: 0xe8922a, roughness: 0.5 }), footM = M({ color: 0x3a3632, roughness: 0.7 });
  const add = (geo, mat, par) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; (par || g).add(m); return m; };
  const rock = new THREE.Group(); g.add(rock);                    // everything above the feet rocks about the ground
  const prof = [[0.001, 0.035], [0.1, 0.04], [0.19, 0.085], [0.255, 0.17], [0.288, 0.3], [0.283, 0.44], [0.25, 0.57], [0.2, 0.68], [0.158, 0.755], [0.146, 0.8], [0.158, 0.85], [0.165, 0.9], [0.148, 0.95], [0.1, 0.985], [0.001, 1.0]];
  const bg = new THREE.LatheGeometry(new THREE.SplineCurve(prof.map(p => new THREE.Vector2(p[0] * H, p[1] * H))).getPoints(44).map(v => (v.x = Math.max(0.0005 * H, v.x), v)), 48);   // a smooth round body, not a stack of rings
  { const pa = bg.attributes.position; for (let i = 0; i < pa.count; i++) { const y = pa.getY(i) / H, z = pa.getZ(i);
      pa.setZ(i, z * (z < 0 ? 0.86 : 1.0) + (y > 0.78 ? 0.035 * H * Math.min(1, (y - 0.78) / 0.1) : 0) + (y < 0.5 ? 0.02 * H : 0)); } bg.computeVertexNormals(); }   // a flatter back, the head carried a little forward, the belly out in front
  const body = add(bg, featherM, rock);
  // the beak: long and a little down-turned, a stripe of gold along the lower half
  const bk = new THREE.Group(); bk.position.set(0, 0.905 * H, 0.17 * H); bk.rotation.x = 0.12; rock.add(bk);
  add(new THREE.ConeGeometry(0.036 * H, 0.17 * H, 12).rotateX(Math.PI / 2).translate(0, 0, 0.08 * H), beakM, bk);
  add(new THREE.ConeGeometry(0.02 * H, 0.13 * H, 8).rotateX(Math.PI / 2).translate(0, -0.016 * H, 0.065 * H), goldM, bk);
  for (const sx of [-1, 1]) { const e = add(new THREE.SphereGeometry(0.019 * H, 12, 10), M({ color: 0x050505, roughness: 0.1, clearcoat: 1 }), rock); e.position.set(sx * 0.108 * H, 0.925 * H, 0.14 * H);
    const r = add(new THREE.TorusGeometry(0.021 * H, 0.004 * H, 6, 16), M({ color: 0xd8d4c8 }), rock); r.position.copy(e.position); r.rotation.y = sx * 0.9; }
  // flippers: flat blades from the shoulders, dark outside, pale within
  const flips = [];
  for (const sx of [-1, 1]) { const pv = new THREE.Group(); pv.position.set(sx * 0.245 * H, 0.63 * H, 0.01 * H); rock.add(pv);
    const fg = new THREE.SphereGeometry(1, 16, 12); fg.scale(0.028 * H, 0.2 * H, 0.085 * H); fg.translate(0, -0.185 * H, 0);
    { const pa = fg.attributes.position; for (let i = 0; i < pa.count; i++) { const y = pa.getY(i) / H; pa.setZ(i, pa.getZ(i) * (1 + y * 1.4) - 0.05 * H * y * y * 8); } fg.computeVertexNormals(); }   // tapering to the tip, swept back
    add(fg, darkM, pv); pv.rotation.z = sx * 0.2; flips.push([pv, sx]); }
  // the tail: a short stiff wedge it props itself on
  { const t = add(new THREE.ConeGeometry(0.07 * H, 0.16 * H, 8), darkM, rock); t.scale.z = 0.4; t.position.set(0, 0.06 * H, -0.24 * H); t.rotation.x = -1.9; }
  // the feet: webbed, three toes each, under the belly, stepping
  const feet = [];
  for (const sx of [-1, 1]) { const f = new THREE.Group(); f.position.set(sx * 0.105 * H, 0, 0.06 * H); g.add(f);
    const sh = new THREE.Shape(); sh.moveTo(-0.035 * H, -0.06 * H); sh.lineTo(-0.085 * H, 0.1 * H); sh.lineTo(-0.035 * H, 0.085 * H); sh.lineTo(0, 0.13 * H); sh.lineTo(0.035 * H, 0.085 * H); sh.lineTo(0.085 * H, 0.1 * H); sh.lineTo(0.035 * H, -0.06 * H); sh.closePath();
    const wg = new THREE.ExtrudeGeometry(sh, { depth: 0.018 * H, bevelEnabled: true, bevelSize: 0.006 * H, bevelThickness: 0.006 * H, bevelSegments: 2 }); wg.rotateX(-Math.PI / 2); wg.translate(0, 0.006 * H, 0);
    add(wg, footM, f); f.rotation.y = -sx * 0.22; feet.push([f, sx]); }
  const spd = speedOf(g), ph0 = (seed % 11) * 0.6; let gait = 0;
  bg.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, H * 0.5, 0), H * 0.9);
  body.onBeforeRender = () => { const [now, sp, fresh] = spd(); if (!fresh) return;
    const t = now + ph0, mv = Math.min(1, sp / (1.2 * H + 0.2)); gait += 0.016 * (3.5 + sp / Math.max(0.2, H) * 3.2) * (mv > 0.04 ? 1 : 0);
    const s = Math.sin(gait), a = 0.16 * mv;
    rock.rotation.z = a * s; rock.rotation.y = -a * 0.5 * s; rock.position.x = -a * s * 0.12 * H;       // weight over the standing foot
    rock.position.y = 0.012 * H * Math.abs(Math.cos(gait)) * mv + 0.004 * H * Math.sin(t * 1.6);
    rock.rotation.x = 0.06 * mv + 0.015 * Math.sin(t * 0.9);
    for (const [f, sx] of feet) { const k = Math.max(0, sx * s) * mv; f.position.y = 0.035 * H * k; f.position.z = 0.06 * H + sx * Math.cos(gait) * 0.06 * H * mv; f.rotation.x = -0.35 * k; }
    for (const [pv, sx] of flips) pv.rotation.z = sx * (0.2 + 0.3 * mv + 0.18 * mv * Math.sin(gait * 2 + sx) + 0.05 * Math.sin(t * 1.1 + sx)); };
  g.userData.size = { h: H, len: 0.6 * H, w: 0.62 * H };
  return g;
}

export function buildCreature(kind, opts) {
  if (kind === 'penguin') return buildPenguin(opts || {});
  if (kind === 'crab') return buildCrab(opts || {});
  if (kind === 'ray') return buildRay(opts || {});
  const o = opts || {}, squid = kind !== 'octopus', L = Math.max(0.15, o.size || (squid ? 0.5 : 0.4)), seed = (o.seed | 0) || 7;
  const g = new THREE.Group(); g.userData.procCreature = kind;
  const pal = squid ? ['#8e2418', '#4a0d0a', '#e08a6a', '#f2c6b4'] : ['#a4502a', '#56200f', '#e2a36c', '#f0d2bc'];
  const skin = skinTexture(seed, pal[0], pal[1], pal[2]); skin.repeat.set(2, 2);
  const M = (extra) => { const m = new THREE.MeshPhysicalMaterial(Object.assign({ map: skin, roughness: 0.42, metalness: 0, clearcoat: 0.7, clearcoatRoughness: 0.3,
    sheen: 0.6, sheenColor: new THREE.Color(0xff9a80), sheenRoughness: 0.5, emissive: new THREE.Color(pal[0]), emissiveIntensity: 0.1 }, extra || {})); m.userData.noAutoTex = true; return m; };
  const hide = M();
  const armTex = armTexture(seed + 3, pal[0], pal[1], pal[2], pal[3]);
  const add = (geo, mat, par) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; m.frustumCulled = false; (par || g).add(m); return m; };

  // the mantle: a long cone for a squid, a soft bag for an octopus, breathing
  const body = new THREE.Group(); g.add(body);
  const prof = squid
    ? [[0.001, -1.0], [0.045, -0.97], [0.11, -0.86], [0.165, -0.68], [0.2, -0.45], [0.215, -0.24], [0.21, -0.08], [0.19, 0.0], [0.165, 0.03]]
    : [[0.001, -0.95], [0.16, -0.9], [0.3, -0.76], [0.38, -0.55], [0.4, -0.36], [0.34, -0.17], [0.24, -0.04], [0.17, 0.03]];
  const mg = new THREE.LatheGeometry(prof.map(p => new THREE.Vector2(p[0] * L, p[1] * L)), 28); mg.rotateX(Math.PI / 2);
  const mantle = add(mg, hide, body); mantle.scale.y = squid ? 0.92 : 0.86;
  if (!squid) { mantle.rotation.x = -0.5; mantle.position.y = 0.06 * L; }      // an octopus carries its mantle up and back
  // the collar where the mantle opens round the head
  if (squid) { const collar = add(new THREE.TorusGeometry(0.172 * L, 0.022 * L, 8, 28), hide, body); collar.position.z = 0.02 * L; collar.scale.y = 0.92; }
  // fins: a squid's two, at the tip of the mantle, beating
  const fins = [];
  if (squid) for (const sx of [-1, 1]) {
    const sh = new THREE.Shape(); sh.moveTo(0, 0); sh.bezierCurveTo(sx * 0.2 * L, 0.02 * L, sx * 0.27 * L, 0.2 * L, sx * 0.2 * L, 0.34 * L); sh.bezierCurveTo(sx * 0.12 * L, 0.42 * L, sx * 0.03 * L, 0.42 * L, 0, 0.4 * L); sh.lineTo(0, 0);
    const fg = new THREE.ExtrudeGeometry(sh, { depth: 0.012 * L, bevelEnabled: true, bevelSize: 0.008 * L, bevelThickness: 0.008 * L, bevelSegments: 2, curveSegments: 10 });
    fg.rotateX(-Math.PI / 2); fg.computeVertexNormals();          // lying flat, root along the mantle
    const piv = new THREE.Group(); piv.position.set(sx * 0.07 * L, 0.01 * L, -0.56 * L); body.add(piv);
    add(fg, M({ side: THREE.DoubleSide }), piv); fins.push(piv); piv.userData.sx = sx; }
  // the head, the siphon under it, and the eyes: the largest in the sea
  const hz = 0.13 * L, hr = (squid ? 0.15 : 0.17) * L;
  const head = add(new THREE.SphereGeometry(hr, 24, 16), hide); head.position.z = hz; head.scale.set(1.08, 0.9, 1.25);
  const siphon = add(new THREE.CylinderGeometry(0.03 * L, 0.05 * L, 0.2 * L, 12, 1, true), M({ side: THREE.DoubleSide })); siphon.rotation.x = Math.PI / 2 - 0.25; siphon.position.set(0, -hr * 0.82, hz * 0.6);
  const eyeR = (squid ? 0.07 : 0.05) * L, eyes = [];
  for (const sx of [-1, 1]) {
    const eg = new THREE.Group(); eg.position.set(sx * hr * 0.96, hr * (squid ? 0.12 : 0.42), hz + hr * 0.1); eg.rotation.y = sx * (Math.PI / 2 - 0.28); g.add(eg);
    const em = new THREE.MeshPhysicalMaterial({ color: 0xe8dcae, roughness: 0.12, clearcoat: 1, clearcoatRoughness: 0.04, emissive: 0xd8c070, emissiveIntensity: 0.55 }); em.userData.noAutoTex = true;
    add(new THREE.SphereGeometry(eyeR, 20, 14), em, eg).scale.z = 0.62;
    const pm = new THREE.MeshPhysicalMaterial({ color: 0x050506, roughness: 0.05, clearcoat: 1 }); pm.userData.noAutoTex = true;
    const pu = add(new THREE.SphereGeometry(eyeR * (squid ? 0.62 : 0.5), 16, 10), pm, eg); pu.position.z = eyeR * 0.44; pu.scale.set(squid ? 1 : 1.5, squid ? 1 : 0.5, 0.45);   // a squid's pupil is round, an octopus's a bar
    const lid = add(new THREE.TorusGeometry(eyeR * 1.02, eyeR * 0.2, 8, 22), hide, eg); lid.position.z = eyeR * 0.1;
    eyes.push(eg); }

  // the arms. Each: a root on a ring round the mouth, a length, a thickness, and its own time
  const arms = [], rootR = (squid ? 0.085 : 0.11) * L, rootZ = hz + hr * (squid ? 1.02 : 0.7);
  const armMat = (rep) => { const t = armTex.clone(); t.needsUpdate = true; t.repeat.set(1, rep); return M({ map: t }); };
  let s0 = seed * 7919 + 13; const rnd = () => { s0 = (s0 * 9301 + 49297) % 233280; return s0 / 233280; };
  for (let k = 0; k < 8; k++) {
    const ph = (k + 0.5) / 8 * Math.PI * 2;
    arms.push({ ph, len: (squid ? 0.95 + rnd() * 0.2 : 1.55 + rnd() * 0.3) * L, r0: (squid ? 0.05 : 0.068) * L, r1: 0.006 * L, rings: 22, splay: squid ? 0.3 : 0.95, wave: squid ? 0.5 : 0.75,
      rate: 1.1 + rnd() * 0.5, off: rnd() * 6.28, club: 0, mesh: null, mat: armMat(squid ? 9 : 13) }); }
  if (squid) for (const sx of [-1, 1])
    arms.push({ ph: sx > 0 ? -0.18 : Math.PI + 0.18, len: 2.3 * L, r0: 0.024 * L, r1: 0.012 * L, rings: 34, splay: 0.12, wave: 0.42, rate: 0.8 + rnd() * 0.3, off: rnd() * 6.28, club: 1, mesh: null, mat: armMat(22) });
  for (const A of arms) { A.mesh = armMesh(A.rings, A.mat); g.add(A.mesh); }

  // lay every arm along its curve. open: 0 drawn together .. 1 spread; t: seconds
  const T = new THREE.Vector3(), N = new THREE.Vector3(), B = new THREE.Vector3(), P = new THREE.Vector3(), R0 = new THREE.Vector3(), Q = new THREE.Quaternion(), AX = new THREE.Vector3();
  function pose(t, open, reach) {
    for (const A of arms) {
      const pa = A.mesh.geometry.attributes.position, na = A.mesh.geometry.attributes.normal, P_ = pa.array, N_ = na.array;
      R0.set(Math.cos(A.ph), Math.sin(A.ph), 0);                       // outward from the mouth
      P.set(R0.x * rootR, R0.y * rootR * 0.9, rootZ); T.set(0, 0, 1); N.copy(R0);
      const seg = A.len / A.rings;
      let bend0 = A.splay * (0.35 + 0.65 * open);
      for (let i = 0; i <= A.rings; i++) {
        const s = i / A.rings;
        // how far this ring's direction leans out from the last: spread at the root, then curling back in,
        // and a wave that runs down the arm to its tip
        const lean = (i === 0 ? bend0 : (-A.splay * 0.9 * (0.3 + 0.7 * open) / A.rings * (squid ? 1.5 : 2.4) * (1 - reach)))
          + A.wave * Math.sin(s * (A.club ? 9 : 6.5) - t * A.rate * 2.2 + A.off) * (0.25 + s + 1.6 * s * s) / A.rings * 2.6;
        const side = A.wave * 0.6 * Math.cos(s * 5.2 - t * A.rate * 1.7 + A.off * 1.7) * (0.2 + s + s * s) / A.rings * 2.4;
        B.crossVectors(T, N).normalize();
        Q.setFromAxisAngle(B, -lean); T.applyQuaternion(Q); N.applyQuaternion(Q);
        Q.setFromAxisAngle(N, side); T.applyQuaternion(Q);
        T.normalize(); N.crossVectors(B, T).normalize(); B.crossVectors(T, N).normalize();
        // thickness: a taper, and a tentacle swells into its club
        let r = A.r0 + (A.r1 - A.r0) * Math.pow(s, 0.8);
        if (A.club) { const c = Math.max(0, 1 - Math.abs(s - 0.9) / 0.1); r = A.r0 * (0.62 + 0.38 * (1 - s)) + A.r0 * 1.5 * c * c * (3 - 2 * c) * (s < 0.995 ? 1 : 0.3); }
        if (i === A.rings) r *= 0.35;
        for (let j = 0; j <= RAD; j++) {
          // the sucker band (u = 0.5) faces the mouth: the side opposite to outward
          const a = (j / RAD) * Math.PI * 2 + Math.PI, ca = Math.cos(a), sa = Math.sin(a), k = (i * (RAD + 1) + j) * 3;
          const nx = N.x * ca + B.x * sa, ny = N.y * ca + B.y * sa, nz = N.z * ca + B.z * sa;
          P_[k] = P.x + nx * r; P_[k + 1] = P.y + ny * r * (A.club && s > 0.8 ? 0.6 : 1); P_[k + 2] = P.z + nz * r;
          N_[k] = nx; N_[k + 1] = ny; N_[k + 2] = nz;
        }
        P.addScaledVector(T, seg);
      }
      pa.needsUpdate = true; na.needsUpdate = true;
    }
  }
  pose(0, 0.6, 0);
  for (const A of arms) A.mesh.geometry.computeBoundingSphere();

  // alive: the stroke of the mantle, the fins, the arms; and how fast it is going
  const lp = new THREE.Vector3(), np = new THREE.Vector3(); let lt = 0, has = false, sp = 0;
  const ph0 = (seed % 17) * 0.37;
  mantle.onBeforeRender = () => {
    const now = performance.now() / 1000; if (now <= lt) return;
    g.getWorldPosition(np);
    if (has) { const dt = Math.min(0.1, now - lt), v = np.distanceTo(lp) / Math.max(dt, 1e-3); sp += ((v > 40 ? 0 : v) - sp) * Math.min(1, dt * 3); }
    lp.copy(np); lt = now; has = true;
    const t = now + ph0, fast = Math.min(1, sp / (4.5 + 2 * L));
    const stroke = 0.5 + 0.5 * Math.sin(t * (squid ? 1.5 : 1.1));
    const br = 1 + 0.045 * Math.sin(t * (squid ? 1.5 : 1.1) + 0.6);
    body.scale.set(br, br, 1 + (1 - br) * 0.6);
    for (const f of fins) f.rotation.z = f.userData.sx * (0.12 + 0.32 * Math.sin(t * 3.1 + f.position.z));
    pose(t, (0.25 + 0.75 * stroke) * (1 - fast * 0.75), fast * 0.7);
  };
  g.userData.pose = pose;
  g.userData.size = { h: (squid ? 0.42 : 0.8) * L, len: (squid ? 3.3 : 2.4) * L, w: (squid ? 0.9 : 2.2) * L };
  return g;
}
