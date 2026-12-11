// What is that patch on a face? KIND=botanist [OUT=prefix] [PIX=x,y;x,y] node _facepick.mjs (OUT writes the flat and the lit render)
// (2026-11-17) Renders the head head-on as _faces.mjs does, finds the pixels of the face that are
// not skin-coloured (olive/green), raycasts through their centroid and reports the hit: the face
// index, its UVs, the texel colour under them, how squarely it faces the camera, and how far in
// front of or behind the nearest skin hit it lies. Serve the repo root on 8791 first.
import puppeteer from 'puppeteer-core';
const KIND = process.env.KIND || 'botanist';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11'] });
const p = await b.newPage(); await p.setViewport({ width: 600, height: 600 });
p.on('pageerror', e => console.log('ERR', e.message));
p.on('console', m => console.log(m.text()));
await p.goto('http://127.0.0.1:8791/backend/tools/shotgate/fixtures/README.md');
await p.setContent(`<!doctype html><html><head>
  <script type="importmap">{"imports":{"three":"http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/three.module.js"}}</script></head>
  <body><script type="module">
  import * as THREE from 'three';
  import { GLTFLoader } from 'http://127.0.0.1:8791/backend/app/game_export/runtime/vendor/jsm/loaders/GLTFLoader.js';
  const S = 440;
  const r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }); r.setSize(S, S); r.outputColorSpace = THREE.SRGBColorSpace;
  document.body.appendChild(r.domElement);
  const gl = await new GLTFLoader().loadAsync('http://127.0.0.1:8791/backend/assets/library/${KIND}_anim.glb');
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0x000000);
  const root = gl.scene; sc.add(root); root.updateMatrixWorld(true);
  // flat: the albedo only, so a patch is its texture's, not the light's
  let mesh = null;
  root.traverse(o => { if (o.isMesh && o.material && o.material.map) { mesh = mesh && mesh.geometry.attributes.position.count > o.geometry.attributes.position.count ? mesh : o; } });
  const map = mesh.material.map;
  mesh.material = new THREE.MeshBasicMaterial({ map });
  root.traverse(o => { if (o.isMesh && o !== mesh) o.visible = false; });
  const box = new THREE.Box3().setFromObject(root), H = box.max.y - box.min.y, top = box.max.y - H * 0.14;
  const hb = new THREE.Box3(), v = new THREE.Vector3(), ps = mesh.geometry.attributes.position;
  for (let i = 0; i < ps.count; i += 3) { v.fromBufferAttribute(ps, i).applyMatrix4(mesh.matrixWorld); if (v.y > top) hb.expandByPoint(v); }
  const c = hb.getCenter(new THREE.Vector3()), hh = Math.max(0.05, hb.max.y - hb.min.y);
  const cam = new THREE.PerspectiveCamera(30, 1, 0.01, 50); cam.position.set(c.x, c.y, c.z - hh * 3.6); cam.lookAt(c); cam.updateMatrixWorld();
  r.render(sc, cam);
  const px = new Uint8Array(S * S * 4); const g = r.getContext(); g.readPixels(0, 0, S, S, g.RGBA, g.UNSIGNED_BYTE, px);
  // the texture's own pixels, to read texels
  const im = map.image, cv = document.createElement('canvas'); cv.width = im.width; cv.height = im.height;
  const cx = cv.getContext('2d'); cx.drawImage(im, 0, 0); const T = cx.getImageData(0, 0, im.width, im.height).data;
  const rc = new THREE.Raycaster();
  const hits = [];
  // the middle of the face: green-or-olive pixels (green at least red's, well over blue)
  for (let y = Math.floor(S * 0.3); y < S * 0.8; y += 2) for (let x = Math.floor(S * 0.25); x < S * 0.75; x += 2) {
    const i = (y * S + x) * 4, R = px[i], G = px[i + 1], B = px[i + 2];
    if (G >= R * 0.97 && G > B * 1.25 && G > 40) hits.push([x, y]);
  }
  // PIX=x,y;x,y picks those pixels (top-left origin) instead
  ${process.env.PIX ? `hits.length = 0; for (const q of ${JSON.stringify(process.env.PIX)}.split(';')) { const [x, y] = q.split(',').map(Number); hits.push([x, S - y]); }` : ''}
  console.log('PICK olive pixels in the face', hits.length);
  const out = [];
  for (const [x, y] of hits.filter((_, k) => k % Math.max(1, Math.floor(hits.length / 12)) === 0).slice(0, 12)) {
    rc.setFromCamera(new THREE.Vector2(x / S * 2 - 1, y / S * 2 - 1), cam);
    const all = rc.intersectObject(mesh, false);
    if (!all.length) continue;
    const h = all[0];
    const tu = Math.floor(h.uv.x * im.width), tv = Math.floor((1 - h.uv.y) * im.height), ti = (tv * im.width + tu) * 4;
    const n = h.face.normal.clone().transformDirection(mesh.matrixWorld);
    const facing = -n.dot(rc.ray.direction);
    out.push({ px: [x, S - y], face: h.faceIndex, uv: [+h.uv.x.toFixed(4), +h.uv.y.toFixed(4)], texel: [T[ti], T[ti + 1], T[ti + 2]],
      facing: +facing.toFixed(2), hits: all.length, gapToNext: all[1] ? +((all[1].distance - h.distance) / H).toFixed(4) : null,
      pos: h.point.toArray().map(q => +q.toFixed(3)) });
  }
  console.log('PICK ' + JSON.stringify(out));
  window.flatURL = r.domElement.toDataURL('image/png');
  mesh.material = new THREE.MeshStandardMaterial({ map, roughness: 0.8, metalness: 0 });
  sc.background = new THREE.Color(0x3a3a40);
  sc.add(new THREE.HemisphereLight(0xffffff, 0x404040, 1.6));
  const dl = new THREE.DirectionalLight(0xffffff, 2.2); dl.position.set(1, 2, -3); sc.add(dl);
  r.toneMapping = THREE.ACESFilmicToneMapping; r.render(sc, cam);
  window.litURL = r.domElement.toDataURL('image/png');
  window.done = true;
  </script></body></html>`);
for (let i = 0; i < 120 && !(await p.evaluate(() => window.done)); i++) await new Promise(r => setTimeout(r, 250));
if (process.env.OUT) { const fs = await import('node:fs');
  for (const k of ['flatURL', 'litURL']) { const u = await p.evaluate(k => window[k], k); if (u) fs.writeFileSync(process.env.OUT + '_' + k.replace('URL', '') + '.png', Buffer.from(u.split(',')[1], 'base64')); } }
await b.close();
