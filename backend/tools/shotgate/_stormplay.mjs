// A castle stormed, played: from the road, over the drawbridge, through the gate, across the ward to the gaol.
// The walking is real keys; a guard who comes within reach is struck with F, and (HELP=1, the default) finished
// through the game's own test hook if he is still standing after six blows, so the way through can be checked
// even though this script cannot dodge.   J=<job> OUT=prefix node _stormplay.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(4000);
const S = await p.evaluate(() => ({ storm: window.__storm, gaol: window.__gaol, goal: window.__game.goal() }));
console.log('castle', JSON.stringify(S));
const st = () => p.evaluate(() => { const g = window.__game, q = g.pos(), all = g.npcs(); return { q, hs: all.map((n, i) => ({ i, pos: n.pos, hostile: n.behavior === 'hostile', dead: !!n.dead })).filter(n => n.hostile && !n.dead) }; });
const HELP = process.env.HELP !== '0'; let blows = 0, helped = 0, shots = 0, maxZ = -99; const hits = new Map();
const way = [[0, S.storm.bridge[0] - 2], [0, S.storm.gate + 3], [0, 9], S.goal]; let wi = 0, walking = false; const t0 = Date.now();
let lastH = null;
while (Date.now() - t0 < 240000 && wi < way.length) { const s = await st(); maxZ = Math.max(maxZ, s.q[2]);
  { const h = await p.evaluate(() => ((document.querySelector('#hearts') || {}).innerText || '').split('♥').length - 1); if (lastH !== null && h < lastH) console.log('  a heart lost at', s.q.map(v => +v.toFixed(1)), 'nearest guard', (s.hs.map(g => Math.hypot(g.pos[0] - s.q[0], g.pos[2] - s.q[2])).sort((a, c) => a - c)[0] || 99).toFixed(1), '| said:', JSON.stringify(await p.evaluate(() => (document.querySelector('#toast, .toast, #pop, .poptext') || {}).innerText || ''))); lastH = h; }
  const near = s.hs.map(h => ({ ...h, d: Math.hypot(h.pos[0] - s.q[0], h.pos[2] - s.q[2]) })).sort((a, c) => a.d - c.d)[0];
  if (process.env.FAR && near && near.d < 8) { await p.evaluate(i => window.__game.hurt(i, 9), near.i); helped++; await w(200); continue; }   // FAR=1: the ending only, guards put down from range by the hook
  if (near && near.d < 2.1) { if (walking) { await p.keyboard.up('KeyW'); walking = false; }
    await p.evaluate((x, z) => window.__game.face(x, z), near.pos[0], near.pos[2]); await p.keyboard.press('KeyF'); blows++; hits.set(near.i, (hits.get(near.i) || 0) + 1);
    if (shots < 2) { await w(160); await p.screenshot({ path: `${process.env.OUT}_fight${shots++}.jpg`, type: 'jpeg', quality: 86 }); }
    if (HELP && hits.get(near.i) >= +(process.env.HITS || 6)) { await p.evaluate(i => window.__game.hurt(i, 9), near.i); helped++; hits.delete(near.i); }
    await w(330); continue; }
  const tg = near && near.d < 9 ? [near.pos[0], near.pos[2]] : way[wi];
  if (tg === way[wi] && Math.hypot(s.q[0] - tg[0], s.q[2] - tg[1]) < (wi === way.length - 1 ? 0.9 : 1.6)) { if (wi === 0) await p.screenshot({ path: `${process.env.OUT}_bridge.jpg`, type: 'jpeg', quality: 86 }); wi++; continue; }
  await p.evaluate((x, z) => window.__game.face(x, z), tg[0], tg[1]);
  if (!walking) { await p.keyboard.down('KeyW'); walking = true; } await w(60); }
if (walking) await p.keyboard.up('KeyW'); await w(3000);
await w(2500); await p.screenshot({ path: `${process.env.OUT}_freed.jpg`, type: 'jpeg', quality: 86 });
const e = await p.evaluate(() => ({ won: !!(document.body.innerText.match(/play again/i)), pos: window.__game.pos().map(v => +v.toFixed(1)), gaol: window.__gaol, left: window.__game.npcs().filter(n => n.behavior === 'hostile' && !n.dead).length, hud: (document.querySelector('#objective, #quest, .objective') || {}).innerText, lost: !!document.querySelector('.lost, #lose') }));
console.log('took', ((Date.now() - t0) / 1000).toFixed(0) + 's', 'reached leg', wi, 'of', way.length, '| furthest north z', maxZ.toFixed(1), '| blows', blows, 'finished by the hook', helped, '|', JSON.stringify(e).slice(0, 500));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 86 });
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
