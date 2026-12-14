// Fires to light: stands at each laid fire in turn, holds E until it catches, and photographs the last one burning.
// The hero is stood at each fire (tp); the lighting is the game's own hold-E.   J=<job> OUT=prefix node _campfires.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1600,900', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1600, height: 900 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(3000);
const out = { spots: await p.evaluate(() => window.__repairSpots().length), lit: 0, secs: [] };
for (let k = 0; k < 8; k++) {
  const spots = await p.evaluate(() => window.__repairSpots()); if (!spots.length) break;
  const [x, z] = spots[0];
  await p.evaluate((x, z) => window.__game.tp(x, z), x, z); await w(700);
  const t0 = Date.now(); await p.keyboard.down('KeyE');
  for (let i = 0; i < 60; i++) { await w(150); if ((await p.evaluate(() => window.__repairSpots().length)) < spots.length) { out.lit++; out.secs.push(+((Date.now() - t0) / 1000).toFixed(1)); break; } }
  await p.keyboard.up('KeyE'); await w(900);
  if (process.env.OUT) { await p.evaluate(() => { const big = [...document.querySelectorAll('canvas')].filter(c => c.clientWidth >= 900); for (const el of document.body.querySelectorAll('*')) { if (big.includes(el) || big.some(c => el.contains(c))) continue; el.style.setProperty('visibility', 'hidden', 'important'); } });
    await p.evaluate((x, z) => { const y = window.__hAt ? window.__hAt(x, z) : 0; window.__camPin = { pos: [x + 3.0, y + 1.5, z + 2.3], look: [x - 0.4, y + 0.7, z - 0.4] }; }, x, z); await w(1800);
    await p.screenshot({ path: `${process.env.OUT}_fire${k}.jpg`, type: 'jpeg', quality: 90 }); await p.evaluate(() => { window.__camPin = null; }); }
}
out.quest = await p.evaluate(() => { const q = window.__game.quest(); return { active: q.active, won: q.won }; });
out.errors = errs; console.log(JSON.stringify(out)); await b.close();
