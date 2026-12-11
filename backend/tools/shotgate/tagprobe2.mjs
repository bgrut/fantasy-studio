import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
await p.goto(process.env.URL + '?fresh=1&nointro=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r => setTimeout(r, 6000));
await p.evaluate(async () => {
  const F = window.__factory, TY = F.TYPES; let hub = null;
  for (let i = 0; i < F.N && !hub; i++) for (let j = 0; j < F.N && !hub; j++) if (F.cells[0][i][j].t === TY.HUB) hub = [i, j];
  const w = F.tileWorld(0, hub[0], hub[1]);
  F.player.pos.set(w[0] - 2.6, F.HALF + 1.6, w[2] - 3.2);
  F.player.fwd.set(w[0] - F.player.pos.x, 0, w[2] - F.player.pos.z).normalize(); F.player.pitch = -0.25;
});
let out = null;
for (let k = 0; k < 80 && !out; k++) {
  await new Promise(r => setTimeout(r, 80));
  out = await p.evaluate(() => { const F = window.__factory; const t = F.liveTags[0]; if (!t) return null; const cam = window.__camera;
    const v = cam.position.clone().set(t.x, t.y, t.z).project(cam);
    return { tag: { x: t.x, y: t.y, z: t.z, age: +t.age.toFixed(2), n: [t.nx, t.ny, t.nz] }, proj: [((v.x * 0.5 + 0.5) * innerWidth) | 0, ((-v.y * 0.5 + 0.5) * innerHeight) | 0], tf: t.el.style.transform, camPos: cam.position.toArray().map(x => +x.toFixed(2)), fov: cam.fov, ih: innerHeight }; });
}
console.log(JSON.stringify(out));
await b.close();
