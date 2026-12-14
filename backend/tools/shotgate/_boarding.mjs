// A ship boarded, played: cross to their deck, fight the crew (walk in, strike, back off when hurt), take what lies on
// the chart table. HELP=1 puts down through the test hook whoever is still standing after SECS, and says how many.
// Then one step off the rail, to see the sea take a heart and the hero come back aboard.   J=<job> OUT=prefix [SECS=150] [HELP=1] node _boarding.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(4000);
const st = () => p.evaluate(() => { const g = window.__game, q = g.pos(), all = g.npcs(), f = g.facts ? g.facts() : {}, qu = g.quest();
  return { q, hs: all.map((n, i) => ({ i, pos: n.pos, dead: !!n.dead, hp: n.hp, h: n.behavior === 'hostile' })).filter(n => n.h), won: !!(f.won || qu.won), lost: !!f.lost, hearts: f.hp ?? f.hearts, active: qu.active, left: (g.objectives().left || []).length }; });
const out = { board: await p.evaluate(() => window.__board), start: (await st()).q.map(v => +v.toFixed(1)), minY: 99, crossed: false };
const shot = async n => { if (process.env.OUT) await p.screenshot({ path: `${process.env.OUT}_${n}.jpg`, type: 'jpeg', quality: 86 }); };
const t0 = Date.now(), SECS = +(process.env.SECS || 150); let walking = false, shots = 0, helped = 0, h0 = null;
const walk = async on => { if (on !== walking) { on ? await p.keyboard.down('KeyW') : await p.keyboard.up('KeyW'); walking = on; } };
while (true) { const s = await st(); if (h0 === null) h0 = s.hearts; out.minY = Math.min(out.minY, s.q[1]); if (s.q[0] > 1.5) out.crossed = true;
  if (await p.evaluate(() => { const bt = [...document.querySelectorAll('button')].find(e => /continue from the last objective/i.test(e.textContent) && e.offsetParent); if (bt) { bt.click(); return true; } return false; })) { out.defeats = (out.defeats || 0) + 1; (out.defeatLog = out.defeatLog || []).push([+((Date.now() - t0) / 1000).toFixed(0), (await p.evaluate(() => window.__game.combat().kills)), s.q.map(v => +v.toFixed(1)).join(',')]); await walk(false); await w(2500); continue; }
  if (s.won || s.lost) break;
  const live = s.hs.filter(n => !n.dead).map(n => ({ ...n, d: Math.hypot(n.pos[0] - s.q[0], n.pos[2] - s.q[2]) })).sort((a, c) => a.d - c.d);
  if (!live.length) break;
  if (Date.now() - t0 > SECS * 1000) { if (!process.env.HELP) break; await walk(false); for (const n of live) { await p.evaluate(i => window.__game.hurt(i, 9), n.i); helped++; await w(250); } continue; }
  const n = live[0]; await p.evaluate((x, z) => window.__game.face(x, z), n.pos[0], n.pos[2]);
  if (n.d > 2.0) await walk(true); else { await walk(false); await p.keyboard.press('KeyF'); await w(380); }
  if (shots < 3 && n.d < 3 && Date.now() - t0 > (shots + 1) * 9000) await shot('fight' + shots++);
  await w(120); }
await walk(false); const mid = await st(); out.fight = { secs: +((Date.now() - t0) / 1000).toFixed(0), down: mid.hs.filter(n => n.dead).length, of: mid.hs.length, helped, hearts: [h0, mid.hearts], lost: mid.lost, crossed: out.crossed, lowestY: +out.minY.toFixed(2) };
if (!mid.lost) { const g = await p.evaluate(() => window.__game.goal()); const t1 = Date.now();          // the chart table
  while (Date.now() - t1 < 40000) { const s = await st(); if (s.won) break; const tg = await p.evaluate(() => { const l = window.__game.objectives().left, g2 = window.__game.goal(); return l && l.length ? [l[0][0], l[0][2]] : [g2[0], g2[2] ?? g2[1]]; });
    await p.evaluate((x, z) => window.__game.face(x, z), tg[0], tg[1]); await walk(true); await w(150); }
  await walk(false); await w(2500); await shot('end'); const e = await st(); out.end = { won: e.won, active: e.active, at: e.q.map(v => +v.toFixed(1)) }; }
out.errors = errs; console.log(JSON.stringify(out)); await b.close();
