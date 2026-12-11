// A sheet of rigged people, each drawn from the front as shipped: in the bind pose with the bones drawn
// over them (BIND=1), or holding the idle (default).   KINDS=a,b [BIND=1] [CLIP=walk T=0.3] [YAW=90] [LIBDIR=dir] [COLS=9] OUT=sheet.png node _herosheet.mjs
// Serve the repo root first (python -m http.server 8791 from the repo root).
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const LIB = process.env.LIBDIR ? path.resolve(process.env.LIBDIR) : path.resolve(HERE, '../../assets/library');
const SUF = process.env.SUF ?? '_anim';
const kinds = (process.env.KINDS || '').split(',').filter(k => k && fs.existsSync(path.join(LIB, k + SUF + '.glb')));
const COLS = +(process.env.COLS || 9), CW = +(process.env.CW || 210), CH = +(process.env.CH || 300), ROWS = Math.ceil(kinds.length / COLS);
const BIND = !!process.env.BIND, YAW = +(process.env.YAW || 0), CLIP = process.env.CLIP || 'idle', TM = +(process.env.T || 1.0);
const REL = path.relative(path.resolve(HERE, '../../..'), LIB).split(path.sep).join('/');
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11'] });
const p = await b.newPage(); await p.setViewport({ width: COLS * CW, height: ROWS * CH });
p.on('pageerror', e => console.log('ERR', e.message));
await p.goto('http://127.0.0.1:8791/backend/tools/shotgate/fixtures/README.md');
await p.setContent(`<!doctype html><html><head><style>body{margin:0;background:#8a93a0}canvas{display:block}</style>
  <script type="importmap">{"imports":{"three":"http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/three.module.js"}}</script></head>
  <body><canvas id="c" width="${COLS * CW}" height="${ROWS * CH}"></canvas><script type="module">
  import * as THREE from 'three';
  import { GLTFLoader } from 'http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/jsm/loaders/GLTFLoader.js';
  const L = new GLTFLoader(), W = ${COLS * CW}, Ht = ${ROWS * CH};
  const R = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, preserveDrawingBuffer: true });
  R.setSize(W, Ht, false); R.autoClear = false; R.setClearColor(0x8a93a0); R.clear(); R.setScissorTest(true);
  window.draw = async (file, i, bind, yaw) => {
    const gl = await L.loadAsync('http://127.0.0.1:8791/${REL}/' + file);
    const sc = new THREE.Scene(); sc.add(new THREE.HemisphereLight(0xffffff, 0x666677, 2.2)); const d = new THREE.DirectionalLight(0xffffff, 2.0); d.position.set(1.5, 3, -3); sc.add(d);
    const root = gl.scene; sc.add(root); root.traverse(o => { if (o.isSkinnedMesh) o.frustumCulled = false; });
    if (!bind) { const clip = gl.animations.find(c => c.name.toLowerCase() === '${CLIP}'); if (clip) { const mx = new THREE.AnimationMixer(root); mx.clipAction(clip).play(); mx.setTime(${TM}); } }
    root.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(root), c = box.getCenter(new THREE.Vector3()), H = box.max.y - box.min.y;
    if (bind) { const sk = new THREE.SkeletonHelper(root); sk.material.depthTest = false; sk.material.color = new THREE.Color(0xff2020); sk.material.vertexColors = false; sk.material.linewidth = 2; sc.add(sk); }
    const cam = new THREE.PerspectiveCamera(30, ${CW / CH}, 0.01, 100), dist = H * 2.35, a = yaw * Math.PI / 180;
    cam.position.set(c.x - Math.sin(a) * dist, c.y, c.z - Math.cos(a) * dist); cam.lookAt(c);   // the front is -Z
    const x = (i % ${COLS}) * ${CW}, y = Ht - (Math.floor(i / ${COLS}) + 1) * ${CH};
    R.setViewport(x, y, ${CW}, ${CH}); R.setScissor(x, y, ${CW}, ${CH}); R.clearDepth(); R.render(sc, cam);
    root.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.material) { if (o.material.map) o.material.map.dispose(); o.material.dispose(); } });
    return true;
  };
  window.ready = true;
  </script></body></html>`);
await p.waitForFunction(() => window.ready, { timeout: 30000 });
for (let i = 0; i < kinds.length; i++) { try { await p.evaluate((f, i, bd, y) => window.draw(f, i, bd, y), kinds[i] + SUF + '.glb', i, BIND, YAW); } catch (e) { console.log('ERR', kinds[i], e.message.slice(0, 100)); } }
await p.screenshot({ path: process.env.OUT || 'herosheet.png' });
console.log('drew', kinds.length, '->', process.env.OUT || 'herosheet.png', '\n' + kinds.map((k, i) => (i % COLS ? '' : '\n') + k).join('  '));
await b.close();
