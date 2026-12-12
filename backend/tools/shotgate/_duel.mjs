// A fight played through: walk at the nearest living hostile, strike when in reach, until none stand or time is up.
// J=<job> OUT=prefix [SECS=90] node _duel.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(5000);
const st = () => p.evaluate(() => { const g = window.__game, q = g.pos(), ns = g.npcs().filter(n => n.behavior === 'hostile');
  const f = g.facts ? g.facts() : {}; return { q, hs: ns.map(n => ({ pos: n.pos, dead: !!n.dead, hp: n.hp })), won: !!f.won, lost: !!f.lost, hearts: f.hp ?? f.hearts }; });
console.log('start', JSON.stringify(await st()));
const t0 = Date.now(), SECS = +(process.env.SECS || 90); let shots = 0, walking = false, last = null;
while (Date.now() - t0 < SECS * 1000) { const s = await st(); last = s; if (s.won || s.lost) break;
  const live = s.hs.filter(h => !h.dead); if (!live.length) break;
  live.sort((a, c) => Math.hypot(a.pos[0] - s.q[0], a.pos[2] - s.q[2]) - Math.hypot(c.pos[0] - s.q[0], c.pos[2] - s.q[2]));
  const h = live[0], d = Math.hypot(h.pos[0] - s.q[0], h.pos[2] - s.q[2]);
  await p.evaluate((x, z) => window.__game.face(x, z), h.pos[0], h.pos[2]);
  if (d > 1.9) { if (!walking) { await p.keyboard.down('KeyW'); walking = true; } }
  else { if (walking) { await p.keyboard.up('KeyW'); walking = false; } await p.keyboard.press('KeyF');
    if (shots < 3) { await w(180); await p.screenshot({ path: `${process.env.OUT}_fight${shots++}.jpg`, type: 'jpeg', quality: 86 }); } await w(320); }
  await w(60); }
if (walking) await p.keyboard.up('KeyW'); await w(1500);
// with nobody left standing, walk on to where the way ends (GOAL=1)
if (process.env.GOAL) { const g = await p.evaluate(() => window.__game.goal()); await p.keyboard.down('KeyW'); await p.keyboard.down('ShiftLeft');
  for (let i = 0; i < 700; i++) { const q = await p.evaluate(() => window.__game.pos()); const via = (process.env.VIA ? JSON.parse(process.env.VIA) : []).find(v => !v.done);
    const tg = via ? via : g; if (via && Math.hypot(q[0] - via[0], q[2] - via[1]) < 1.2) via.done = true;
    await p.evaluate((x, z) => window.__game.face(x, z), tg[0], tg[1]); if (!via && Math.hypot(q[0] - g[0], q[2] - g[1]) < 1.0) break; await w(50); }
  await p.keyboard.up('KeyW'); await p.keyboard.up('ShiftLeft'); await w(2500);
  console.log('at the end', JSON.stringify(await p.evaluate(() => ({ pos: window.__game.pos().map(v => +v.toFixed(1)), gaol: window.__gaol || null, card: (document.querySelector('#endcard, .endcard, #win, .win') || {}).innerText }))).slice(0, 300)); }
const e = await st();
console.log('after', ((Date.now() - t0) / 1000).toFixed(0) + 's', JSON.stringify({ hs: e.hs.map(h => [h.dead, h.hp]), won: e.won, lost: e.lost, hearts: e.hearts }), 'hud', JSON.stringify(await p.evaluate(() => (document.querySelector('#objective, #quest, .objective') || {}).innerText)));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 86 });
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
