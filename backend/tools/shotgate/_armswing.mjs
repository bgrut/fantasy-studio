// How the arms are carried through a clip: for each rigged person the clip is sampled across its length
// and the bones measured: the elbow's bend, how far the upper arm and the forearm stand from straight
// down, and how far the hand is held out to the side of its shoulder (percent of height).
//   KINDS=a,b [CLIP=walk] [N=8] [LIBDIR=dir] node _armswing.mjs      (serve the repo root on 8791 first)
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = process.env.LIBDIR ? path.resolve(process.env.LIBDIR) : path.resolve(HERE, '../../assets/library');
const REL = path.relative(path.resolve(HERE, '../../..'), LIB).split(path.sep).join('/');
const CLIP = process.env.CLIP || 'walk', N = +(process.env.N || 8), VERBOSE = !!process.env.VERBOSE;
let kinds = process.env.KINDS ? process.env.KINDS.split(',') : fs.readdirSync(LIB).filter(f => f.endsWith('_anim.glb')).map(f => f.replace(/_anim\.glb$/, ''));
kinds = kinds.filter(k => fs.existsSync(path.join(LIB, k + '_anim.glb')) && fs.statSync(path.join(LIB, k + '_anim.glb')).size > 1000);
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
  const deg = (a, b) => THREE.MathUtils.radToDeg(a.angleTo(b));
  window.measure = async (kind, clipName, N) => {
    const gl = await L.loadAsync('http://127.0.0.1:8791/${REL}/' + kind + '_anim.glb');
    const root = gl.scene; const B = {}; root.traverse(o => { if (o.isBone) B[o.name.toLowerCase()] = o; });
    const clip = gl.animations.find(c => c.name.toLowerCase() === clipName);
    if (!clip || !B.uparm_l || !B.hand_l) return { kind, err: 'no clip or arm bones' };
    const mx = new THREE.AnimationMixer(root); mx.clipAction(clip).play();
    const wp = (o) => o.getWorldPosition(new THREE.Vector3());
    const box = new THREE.Box3().setFromObject(root), H = box.max.y - box.min.y, down = new THREE.Vector3(0, -1, 0);
    const rows = [];
    for (let i = 0; i < N; i++) {
      mx.setTime(clip.duration * i / N); root.updateMatrixWorld(true);
      const r = {};
      for (const s of ['l', 'r']) {
        const sh = wp(B['uparm_' + s]), el = wp(B['lowarm_' + s]), ha = wp(B['hand_' + s]);
        const ua = el.clone().sub(sh), fa = ha.clone().sub(el);
        r['elbow_' + s] = +deg(ua, fa).toFixed(0); r['up_' + s] = +deg(ua, down).toFixed(0); r['fore_' + s] = +deg(fa, down).toFixed(0);
        r['out_' + s] = +(Math.abs(ha.x - sh.x) / H * 100).toFixed(1);       // the hand's sideways distance from its shoulder
        r['fwd_' + s] = +((sh.z - ha.z) / H * 100).toFixed(1);               // ahead of the shoulder (+) or behind (the front is -Z)
      }
      rows.push(r);
    }
    const col = (k) => rows.map(r => r[k]);
    const mean = (a) => +(a.reduce((x, y) => x + y, 0) / a.length).toFixed(1);
    const both = (k) => col(k + '_l').concat(col(k + '_r'));
    return { kind, dur: +clip.duration.toFixed(2), elbow: mean(both('elbow')), elbowMax: Math.max(...both('elbow')), elbowMin: Math.min(...both('elbow')),
      fore: mean(both('fore')), up: mean(both('up')), out: mean(both('out')), fwdMin: Math.min(...both('fwd')), fwdMax: Math.max(...both('fwd')), rows };
  };
  window.ready = true;
  </script></body></html>`);
await p.waitForFunction('window.ready');
const all = [];
for (const k of kinds) {
  try {
    const r = await p.evaluate((k, c, n) => window.measure(k, c, n), k, CLIP, N);
    all.push(r);
    if (r.err) { console.log(k.padEnd(20), r.err); continue; }
    console.log(k.padEnd(20), `elbow ${r.elbow} (${r.elbowMin}..${r.elbowMax})  forearm from down ${r.fore}  upper ${r.up}  hand out ${r.out}%  hand fwd ${r.fwdMin}..${r.fwdMax}%`);
    if (VERBOSE) for (const row of r.rows) console.log('   ', JSON.stringify(row));
  } catch (e) { console.log(k, 'ERR', e.message.slice(0, 100)); }
}
if (process.env.JSON_OUT) fs.writeFileSync(process.env.JSON_OUT, JSON.stringify(all));
await b.close();
