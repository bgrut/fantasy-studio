// Where the upper arm's skin sits in the BIND pose, measured against the upper-arm bone: a scratch probe
// for the ballooned sleeve.   KINDS=a,b node _sleeveprobe.mjs
import puppeteer from 'puppeteer-core';
const kinds = (process.env.KINDS || 'pirate_captain').split(',');
const SUF = process.env.SUF || '_anim';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11'] });
const p = await b.newPage();
p.on('pageerror', e => console.log('ERR', e.message));
await p.goto('http://127.0.0.1:8791/backend/tools/shotgate/fixtures/README.md');
await p.setContent(`<!doctype html><html><head>
  <script type="importmap">{"imports":{"three":"http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/three.module.js"}}</script></head>
  <body><script type="module">
  import * as THREE from 'three';
  import { GLTFLoader } from 'http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/jsm/loaders/GLTFLoader.js';
  const L = new GLTFLoader();
  window.measure = async (file) => {
    const gl = await L.loadAsync('http://127.0.0.1:8791/backend/assets/library/' + file);
    const root = gl.scene; root.updateMatrixWorld(true);
    let m = null; root.traverse(o => { if (o.isSkinnedMesh && (!m || o.geometry.attributes.position.count > m.geometry.attributes.position.count)) m = o; });
    const B = {}; m.skeleton.bones.forEach((b, i) => B[b.name.toLowerCase()] = i);
    const wp = (n) => m.skeleton.bones[B[n]].getWorldPosition(new THREE.Vector3());
    const pos = m.geometry.attributes.position, si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight;
    const box = new THREE.Box3().setFromObject(root), H = box.max.y - box.min.y, v = new THREE.Vector3();
    const out = { file, H: +H.toFixed(2), verts: pos.count };
    const r = (x) => +(x / H).toFixed(3);
    for (const s of ['l', 'r']) {
      const a = wp('uparm_' + s), c = wp('lowarm_' + s), h = wp('hand_' + s), cl = wp('clav_' + s);
      const ax = c.clone().sub(a), L2 = ax.lengthSq();
      const o = { sh: [r(a.x), r(a.y - box.min.y), r(a.z)], el: [r(c.x), r(c.y - box.min.y), r(c.z)], hand: [r(h.x), r(h.y - box.min.y), r(h.z)], droop: +THREE.MathUtils.radToDeg(Math.atan2(a.y - c.y, Math.hypot(c.x - a.x, c.z - a.z))).toFixed(0) };
      // the arm's own slab: every vertex between shoulder and elbow along the bone, whoever owns it
      const bins = [0, 0.2, 0.4, 0.6, 0.8, 1.0], rows = [];
      for (let k = 0; k < 5; k++) rows.push({ d: [], up: [], w: [], own: {} });
      const bi = B['uparm_' + s];
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld);
        const u = v.clone().sub(a).dot(ax) / L2; if (u < 0 || u >= 1) continue;
        const q = a.clone().addScaledVector(ax, u), d = v.distanceTo(q); if (d > 0.22 * H) continue;
        if (Math.sign(v.x) !== Math.sign(a.x)) continue;
        let w = 0, top = 0, topb = -1; for (let k = 0; k < 4; k++) { const ww = sw.getComponent(i, k), b = si.getComponent(i, k); if (b === bi) w += ww; if (ww > top) { top = ww; topb = b; } }
        const row = rows[Math.min(4, Math.floor(u * 5))]; row.d.push(d); row.up.push(v.y - q.y); row.w.push(w);
        const nm = m.skeleton.bones[topb].name; row.own[nm] = (row.own[nm] || 0) + 1;
      }
      const pc = (arr, f) => { const z = [...arr].sort((x, y) => x - y); return z.length ? z[Math.floor((z.length - 1) * f)] : 0; };
      o.slab = rows.map(row => ({ n: row.d.length, d50: r(pc(row.d, 0.5)), d95: r(pc(row.d, 0.95)), below: r(pc(row.up, 0.05)), above: r(pc(row.up, 0.95)), w: +(row.w.reduce((x, y) => x + y, 0) / Math.max(1, row.w.length)).toFixed(2), own: Object.entries(row.own).sort((x, y) => y[1] - x[1]).slice(0, 3).map(e => e[0] + ':' + e[1]).join(' ') }));
      out[s] = o;
    }
    return out;
  };
  window.ready = true;
  </script></body></html>`);
await p.waitForFunction(() => window.ready, { timeout: 30000 });
for (const k of kinds) { const r = await p.evaluate(f => window.measure(f), k + SUF + '.glb'); console.log(k, 'H', r.H, 'verts', r.verts);
  for (const s of ['l', 'r']) { const o = r[s]; console.log(' ', s, 'sh', o.sh, 'el', o.el, 'hand', o.hand, 'droop', o.droop); for (const row of o.slab) console.log('     ', JSON.stringify(row)); } }
await b.close();
