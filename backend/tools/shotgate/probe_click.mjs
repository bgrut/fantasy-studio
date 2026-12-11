import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
await p.goto('http://127.0.0.1:8790/?fresh=1&nointro=1', { waitUntil:'domcontentloaded' }); await new Promise(r=>setTimeout(r,4500));
await p.mouse.click(640, 380); await new Promise(r=>setTimeout(r,300));
await p.keyboard.press('Digit1'); await p.keyboard.press('Tab'); await new Promise(r=>setTimeout(r,900));
const r = await p.evaluate(() => {
  const F = window.__factory, TY = F.TYPES;
  const seams = []; for (let i = 0; i < F.N; i++) for (let j = 0; j < F.N; j++) if (F.cells[0][i][j].t === TY.NODE) seams.push({ i, j });
  return seams.map(s => { const sc = F.screenOf(0, s.i, s.j); const el = document.elementFromPoint(sc[0], sc[1]); return { s, x: Math.round(sc[0]), y: Math.round(sc[1]), z: +sc[2].toFixed(3), under: el ? el.tagName + '#' + el.id + '.' + el.className : null }; });
});
console.log(JSON.stringify(r));
const t = r.find(x => x.under && x.under.startsWith('CANVAS')) || r[0];
await p.mouse.click(t.x, t.y); await new Promise(r=>setTimeout(r,400));
console.log('after click:', await p.evaluate(s => window.__factory.cells[0][s.i][s.j].t, t.s), 'tool', await p.evaluate(() => window.__factory.tool), 'overhead', await p.evaluate(() => document.body.classList.contains('overhead')));
await b.close();
