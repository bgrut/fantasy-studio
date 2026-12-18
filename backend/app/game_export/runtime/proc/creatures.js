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

export function buildCreature(kind, opts) {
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
