// A castle stormed and FOUGHT, every blow by hand: no test hook touches a guard. The fighter does what a
// player would: strikes when a guard is in reach, runs clear when a heavy one winds up (the red ring), keeps
// moving under the crossbow, and takes them one at a time.   J=<job> OUT=prefix node _stormfight.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(4000);
const S = await p.evaluate(() => ({ storm: window.__storm, gaol: window.__gaol, goal: window.__game.goal() }));
const st = () => p.evaluate(() => { const g = window.__game, q = g.pos(); return { q, hp: g.combat().hp, lost: g.combat().lost, won: g.quest().won,
  hs: g.npcs().map((n, i) => ({ i, pos: n.pos, role: n.role, wind: n.wind, hp: n.hp, arms: n.arms, armed: n.armed, hostile: n.behavior === 'hostile', dead: n.dead })).filter(n => n.hostile && !n.dead) }; });
const s0 = await st(); console.log('guards', JSON.stringify(s0.hs.map(h => [h.role, h.arms, h.armed, h.hp, h.pos.map(v => +v.toFixed(1))])));
const way = [[0, S.storm.bridge[0] - 2], [0, S.storm.gate + 3], [0, 9], S.goal]; let wi = 0, held = null, lastRoll = 0, rolls = 0, blows = 0, fled = 0, shots = 0, lastHp = s0.hp; const t0 = Date.now();
const go = async (x, z, key = 'KeyW') => { await p.evaluate((x, z) => window.__game.face(x, z), x, z); if (held !== key) { if (held) await p.keyboard.up(held); await p.keyboard.down(key); held = key; } };
const stop = async () => { if (held) { await p.keyboard.up(held); held = null; } };
while (Date.now() - t0 < 300000 && wi < way.length) { const s = await st(); if (s.lost || s.won) break;
  if (s.hp < lastHp) console.log(`  hit at ${((Date.now() - t0) / 1000).toFixed(0)}s: ${lastHp} -> ${s.hp} hearts at`, s.q.map(v => +v.toFixed(1)).join(',')); lastHp = s.hp;
  const hs = s.hs.map(h => ({ ...h, d: Math.hypot(h.pos[0] - s.q[0], h.pos[2] - s.q[2]) })).sort((a, c) => a.d - c.d), near = hs[0];
  const wind = hs.find(h => h.wind && (h.role === 'brute' || h.role === 'boss') && h.d < (h.role === 'boss' ? 5.2 : 4.2));
  if (wind) { fled++; await go(s.q[0] * 2 - wind.pos[0], s.q[2] * 2 - wind.pos[2]); await p.keyboard.press('KeyR'); await w(80); continue; }     // out from under the slam
  // struck without a telegraph: after three blows roll clear and come back in, the way a player would
  if (near && near.d < 2.0 && blows - lastRoll >= 3 && near.role !== 'spitter') { lastRoll = blows; rolls++; await go(s.q[0] * 2 - near.pos[0], s.q[2] * 2 - near.pos[2]); await p.keyboard.press('KeyR'); await w(650); continue; }
  if (near && near.d < 2.0) { await stop(); await p.evaluate((x, z) => window.__game.face(x, z), near.pos[0], near.pos[2]); await p.keyboard.press('KeyF'); blows++;
    if (shots < 3 && blows % 4 === 1) { await w(140); await p.screenshot({ path: `${process.env.OUT}_fight${shots++}.jpg`, type: 'jpeg', quality: 88 }); }
    await w(300); continue; }
  const tg = near && near.d < 16 ? [near.pos[0], near.pos[2]] : way[wi];
  if (tg === way[wi] && Math.hypot(s.q[0] - tg[0], s.q[2] - tg[1]) < (wi === way.length - 1 ? 0.9 : 1.6)) { wi++; continue; }
  await go(tg[0], tg[1]); await w(60); }
await stop(); await w(5000);
const e = await p.evaluate(() => ({ card: !!(document.body.innerText.match(/play again/i)), won: window.__game.quest().won, lost: window.__game.combat().lost, hearts: window.__game.combat().hp, gaol: window.__gaol.open, left: window.__game.combat().hostiles, shots: window.__shots || [], moat: (window.__moat || {}).falls }));
console.log('took', ((Date.now() - t0) / 1000).toFixed(0) + 's | blows', blows, '| rolled clear', rolls, '| ran from a wind-up', fled, 'ticks |', JSON.stringify(e));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 88 });
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
