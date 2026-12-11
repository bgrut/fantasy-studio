// The art pass, checked the way art has to be checked: is the thing on screen,
// is it moving, and did it cost what it was supposed to cost.
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new',
  executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',
  args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage();
await p.setViewport({ width:1280, height:760 });
const errs = [];
p.on('pageerror', e => errs.push(e.message.slice(0,200)));
const URL = process.env.URL ||
  ('http://127.0.0.1:8789/games/job_' + process.env.J + '/dist/');
// debug=1 makes the framebuffer readable so a pixel can be asserted on
await p.goto(URL + '?fresh=1&debug=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r=>setTimeout(r,6000));

// 1. every tool in the bar carries an icon, and a locked one is dimmed
const icons = await p.evaluate(()=>{
  const t = [...document.querySelectorAll('.tool')];
  // an icon is a RENDER of the machine now, not a drawing of one — so it is an
  // <img> with a data URL, and only ERASE is still a glyph
  return { tools: t.length,
           withIcon: t.filter(o => o.querySelector('img,svg')).length,
           rendered: t.filter(o => { const i = o.querySelector('img');
             return i && i.src.startsWith('data:image/png') && i.src.length > 4000; }).length,
           locked: t.filter(o => o.classList.contains('locked')).length };
});
console.log('tool bar  :', icons.withIcon, 'of', icons.tools, 'have an icon |',
            icons.rendered, 'are rendered machines |', icons.locked, 'locked');

// 2. belts are instanced: many belts, few draw calls
const inst = await p.evaluate(async ()=>{
  const F = window.__factory, TY = F.TYPES;
  let n = 0;
  for (let j = 4; j < Math.min(F.N - 4, 24); j += 2)
    for (let i = 4; i < Math.min(F.N - 4, 24); i++)
      if (F.cells[0][i][j].t === TY.EMPTY && F.place(0, i, j, TY.BELT, 0)) n++;
  await new Promise(r => setTimeout(r, 900));
  return { belts: n, calls: window.__game.stats().calls, seams: window.__game.facts().nodes };
});
console.log('instanced :', inst.belts, 'belts ->', inst.calls, 'draw calls total |', inst.seams, 'seams, budget', 108 + 2 * inst.seams);
const series = await p.evaluate(async () => { const out = []; for (let k = 0; k < 6; k++) { await new Promise(r => setTimeout(r, 1500)); const f = window.__game.facts(); out.push([window.__game.stats().calls, f.landing, f.warmed, window.__scene.getObjectByName('drone').visible ? 'D' : '-', f.drone.flights].join(':')); } return out.join(' '); });
console.log('series', series);
await b.close();
