import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--enable-unsafe-swiftshader', '--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 760 });
await p.goto((process.env.URL || 'http://127.0.0.1:8790/') + '?fresh=1&debug=1', { waitUntil: 'domcontentloaded', timeout: 60000 });
await new Promise(r => setTimeout(r, 6000));
const r = await p.evaluate(async () => {
  const F = window.__factory, G = window.__game, TY = F.TYPES, wait = ms => new Promise(r => setTimeout(r, ms));
  for (let j = 4; j < Math.min(F.N - 4, 24); j += 2) for (let i = 4; i < Math.min(F.N - 4, 24); i++)
    if (F.cells[0][i][j].t === TY.EMPTY) F.place(0, i, j, TY.BELT, 0);
  await wait(2600);
  const samp = async () => { const s = []; for (let k = 0; k < 12; k++) { await wait(150); s.push(G.stats().calls); } return s; };
  const out = { on: await samp() };
  const sc = window.__scene || F.scene, st = [];
  sc.traverse(o => { if (o.isInstancedMesh && (o.geometry === F.GEO.detailStone || o.geometry === F.GEO.detailPebbles)) st.push(o); });
  st.forEach(o => o.visible = false); out.off = await samp();
  out.shadowCasters = 0; sc.traverse(o => { if (o.castShadow && o.visible) out.shadowCasters++; });
  out.lights = []; sc.traverse(o => { if (o.isLight && o.castShadow) out.lights.push(o.type); });
  return out;
});
console.log(JSON.stringify(r));
await b.close();
