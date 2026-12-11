// How every rigged person stands: each *_anim.glb is loaded as shipped, its idle clip held at one second,
// and the pose measured from the bones: how far the knees are bent, how far the trunk leans forward,
// how far the arms are held out from the sides.   [KINDS=a,b] [OUT=sheet.png] node _stance.mjs
// Serve the repo root first (python -m http.server 8791 from the repo root).
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = process.env.LIBDIR ? path.resolve(process.env.LIBDIR) : path.resolve(HERE, '../../assets/library');   // LIBDIR: another folder under the repo root
const REL = path.relative(path.resolve(HERE, '../../..'), LIB).split(path.sep).join('/');
let kinds = process.env.KINDS ? process.env.KINDS.split(',') : fs.readdirSync(LIB).filter(f => f.endsWith('_anim.glb')).map(f => f.replace(/_anim\.glb$/, ''));
kinds = kinds.filter(k => fs.existsSync(path.join(LIB, k + '_anim.glb')) && fs.statSync(path.join(LIB, k + '_anim.glb')).size > 1000);
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11'] });
const p = await b.newPage(); await p.setViewport({ width: 900, height: 600 });
p.on('pageerror', e => console.log('ERR', e.message));
await p.goto('http://127.0.0.1:8791/backend/tools/shotgate/fixtures/README.md');
await p.setContent(`<!doctype html><html><head>
  <script type="importmap">{"imports":{"three":"http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/three.module.js"}}</script></head>
  <body><script type="module">
  import * as THREE from 'three';
  import { GLTFLoader } from 'http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/jsm/loaders/GLTFLoader.js';
  const L = new GLTFLoader();
  const deg = (a, b) => THREE.MathUtils.radToDeg(a.angleTo(b));
  window.measure = async (kind) => {
    const gl = await L.loadAsync('http://127.0.0.1:8791/${REL}/' + kind + '_anim.glb');
    const root = gl.scene; const B = {}; root.traverse(o => { if (o.isBone) B[o.name.toLowerCase()] = o; });
    const names = Object.keys(B);
    const pick = (...res) => { for (const re of res) { const n = names.find(n => re.test(n)); if (n) return B[n]; } return null; };
    const clip = gl.animations.find(c => /idle/i.test(c.name));
    if (!clip) return { kind, err: 'no idle clip', clips: gl.animations.map(c => c.name) };
    const mx = new THREE.AnimationMixer(root); mx.clipAction(clip).play(); mx.setTime(1.0); root.updateMatrixWorld(true);
    const wp = (o) => o.getWorldPosition(new THREE.Vector3());
    const out = { kind };
    const hips = pick(/^hips?$/, /pelvis/, /hip/), neck = pick(/^neck/, /head/), head = pick(/^head/);
    if (!hips || !neck) return { kind, err: 'no hips or neck', names: names.slice(0, 30) };
    const up = wp(neck).sub(wp(hips)); out.trunk = +THREE.MathUtils.radToDeg(Math.atan2(-up.z, up.y)).toFixed(1);   // + is forward (the front is -Z)
    out.side = +THREE.MathUtils.radToDeg(Math.atan2(up.x, up.y)).toFixed(1);
    for (const s of ['l', 'r']) {
      const ul = pick(new RegExp('^upleg_' + s + '$'), new RegExp('thigh.*' + s + '$')), ll = pick(new RegExp('^lowleg_' + s + '$'), new RegExp('shin.*' + s + '$')), ft = pick(new RegExp('^foot_' + s + '$'));
      if (ul && ll && ft) out['knee_' + s] = +deg(wp(ll).sub(wp(ul)), wp(ft).sub(wp(ll))).toFixed(1);
      const ua = pick(new RegExp('^uparm_' + s + '$'), new RegExp('^upperarm_' + s + '$'), new RegExp('^arm_' + s + '$'), new RegExp('upper.*arm.*' + s + '$')), la = pick(new RegExp('^lowarm_' + s + '$'), new RegExp('^forearm_' + s + '$'), new RegExp('fore.*arm.*' + s + '$'));
      if (ua && la) out['arm_' + s] = +deg(wp(la).sub(wp(ua)), new THREE.Vector3(0, -1, 0)).toFixed(1);
    }
    // THE SLEEVE: how far the surface that moves with the upper arm stands off the arm's own line, as the
    // idle holds it. A sleeve is a few centimetres round its bone; one that balloons was modelled spread
    // wide and joined to the body, and is dragged down with the arm
    try {
      let m = null; root.traverse(o => { if (o.isSkinnedMesh && (!m || o.geometry.attributes.position.count > m.geometry.attributes.position.count)) m = o; });
      const si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight, v = new THREE.Vector3(), box = new THREE.Box3().setFromObject(root), H = box.max.y - box.min.y;
      for (const s of ['l', 'r']) {
        const bi = m.skeleton.bones.findIndex(b => b.name.toLowerCase() === 'uparm_' + s), lo = B['lowarm_' + s], up = B['uparm_' + s];
        if (bi < 0 || !lo || !up) continue;
        const a = wp(up), c = wp(lo), seg = new THREE.Line3(a, c), q = new THREE.Vector3(), ds = [];
        for (let i = 0; i < si.count; i += 2) { let w = 0; for (let k = 0; k < 4; k++) if (si.getComponent(i, k) === bi) w += sw.getComponent(i, k); if (w < 0.6) continue;
          m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld); seg.closestPointToPoint(v, true, q); ds.push(v.distanceTo(q)); }
        ds.sort((x, y) => x - y);
        if (ds.length > 20) out['sleeve_' + s] = +(ds[Math.floor(ds.length * 0.95)] / H * 100).toFixed(1);   // percent of the body's height
      }
    } catch (e) { out.sleeveErr = e.message.slice(0, 60); }
    if (out.knee_l === undefined) out.names = names.slice(0, 40);
    return out;
  };
  window.ready = true;
  </script></body></html>`);
await p.waitForFunction(() => window.ready, { timeout: 30000 });
const rows = [];
for (const k of kinds) { try { rows.push(await p.evaluate(k => window.measure(k), k)); } catch (e) { rows.push({ kind: k, err: e.message.slice(0, 80) }); } }
const bad = rows.filter(r => !r.err && (Math.max(r.knee_l || 0, r.knee_r || 0) > 18 || Math.abs(r.trunk) > 8 || Math.max(r.arm_l || 0, r.arm_r || 0) > 28));
console.log('measured', rows.length, '| errors', rows.filter(r => r.err).length, '| standing badly', bad.length);
for (const r of rows.filter(r => r.err).slice(0, 6)) console.log('  ERR', JSON.stringify(r).slice(0, 300));
bad.sort((a, c) => (Math.max(c.knee_l, c.knee_r) + Math.abs(c.trunk)) - (Math.max(a.knee_l, a.knee_r) + Math.abs(a.trunk)));
for (const r of bad) console.log(' ', r.kind.padEnd(22), 'knees', String(r.knee_l).padStart(5), String(r.knee_r).padStart(5), '| trunk', String(r.trunk).padStart(5), '| arms', String(r.arm_l).padStart(5), String(r.arm_r).padStart(5));
const med = (f) => { const v = rows.filter(r => !r.err).map(f).filter(x => x !== undefined).sort((a, c) => a - c); return v[v.length >> 1]; };
console.log('median: knees', med(r => Math.max(r.knee_l, r.knee_r)), '| trunk', med(r => r.trunk), '| arms', med(r => Math.max(r.arm_l, r.arm_r)));
if (process.env.JSON_OUT) fs.writeFileSync(process.env.JSON_OUT, JSON.stringify(rows));
await b.close();
