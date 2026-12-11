import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1600,900'] });
const p = await b.newPage(); await p.setViewport({width:1600,height:900});
await p.goto('http://127.0.0.1:8790/?fresh=1&noguide=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r=>setTimeout(r,12000));
const info = await p.evaluate(() => {
  const F = window.__factory, TY = F.TYPES, out = [];
  for (let i = 0; i < F.N; i++) for (let j = 0; j < F.N; j++) { const c = F.cells[0][i][j]; if (c.t === TY.BELT || c.t === TY.NODE) out.push([i, j, c.t === TY.BELT ? 'belt' : 'node']); }
  return { N: F.N, cells: out.slice(0, 30), keys: Object.keys(F).slice(0, 40) };
});
console.log(JSON.stringify(info));
await b.close();
