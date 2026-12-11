import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
await p.goto(process.env.URL + '?fresh=1&nointro=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r => setTimeout(r, 5000));
const r = await p.evaluate(async () => {
  const F = window.__factory, TY = F.TYPES; let hub = null;
  for (let i = 0; i < F.N && !hub; i++) for (let j = 0; j < F.N && !hub; j++) if (F.cells[0][i][j].t === TY.HUB) hub = [i, j];
  const w = F.tileWorld(0, hub[0], hub[1]);
  F.player.pos.set(w[0] - 2.6, F.HALF + 1.6, w[2] - 3.2);
  F.player.fwd.set(w[0] - F.player.pos.x, 0, w[2] - F.player.pos.z).normalize(); F.player.pitch = -0.25;
  await new Promise(r => setTimeout(r, 600));
  const cam = window.__camera;
  const pr = (x, y, z) => { const v = cam.position.clone().set(x, y, z).project(cam); return [((v.x * 0.5 + 0.5) * innerWidth) | 0, ((-v.y * 0.5 + 0.5) * innerHeight) | 0, +v.z.toFixed(3)]; };
  return { w: w.map(v => +v.toFixed(2)), HALF: F.HALF, n: F.FACES[0].n, at0: pr(w[0], w[1], w[2]), at13: pr(w[0], w[1] + 1.3, w[2]), screenOf: F.screenOf(0, hub[0], hub[1]), camPos: cam.position.toArray().map(v => +v.toFixed(2)), fov: cam.fov };
});
console.log(JSON.stringify(r));
await b.close();
