// A train robber's run along the roofs, played: run at each gap, jump it, on to the tender; then step off the side
// on purpose and see the fall cost a heart. Works on a standing train and on one that runs its circuit.
// J=<job> OUT=prefix [RIDE=8] node _roofrun.mjs      (RIDE: seconds to stand still on the roof first, to see it carry you)
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(1500);
const T = await p.evaluate(() => window.__trainStand);
console.log('train', JSON.stringify({ coaches: T.coaches, loop: T.loop, roof: T.roof, pitch: T.pitch }));
const pos = () => p.evaluate(() => window.__game.pos());
// where the coaches' middles are now (nearest the engine first), and where the run ends
const mids = () => p.evaluate(() => window.__trainRun ? window.__trainRun().cars.slice(1) : window.__trainStand.mids);
const goal = () => p.evaluate(() => window.__game.goal());
const r2 = a => a.map(v => +v.toFixed(2));
console.log('start', r2(await pos()));
if (T.loop) { const RIDE = +(process.env.RIDE || 8); await w(RIDE * 1000); const q = await pos(), m = await mids(), run = await p.evaluate(() => window.__trainRun());
  console.log(`rode ${RIDE}s standing still: hero`, r2(q), 'last coach', m[m.length - 1], 'off its middle by', Math.hypot(q[0] - m[m.length - 1][0], q[2] - m[m.length - 1][1]).toFixed(2), 'm | train', JSON.stringify({ v: run.v, travel: run.travel, len: run.len, loot: run.loot }), 'falls', await p.evaluate(() => window.__roofFalls || 0));
  await p.screenshot({ path: `${process.env.OUT}_ride.jpg`, type: 'jpeg', quality: 86 }); }
let jumps = 0, shots = 0; const t0 = Date.now(), n = (await mids()).length;
await p.keyboard.down('KeyW'); await p.keyboard.down('ShiftLeft');
for (let leg = n - 2; leg >= -1; leg--) { let jumped = false;
  for (let i = 0; i < 500; i++) { const q = await pos(), m = await mids(), tg = leg >= 0 ? m[leg] : await goal(), cur = m[leg + 1];
    await p.evaluate((x, z) => window.__game.face(x, z), tg[0], tg[1]);
    const dc = Math.hypot(q[0] - cur[0], q[2] - cur[1]), dt = Math.hypot(q[0] - tg[0], q[2] - tg[1]);
    if (!jumped && dc > 4.9 && leg >= 0) { await p.keyboard.down('Space'); await w(90); await p.keyboard.up('Space'); jumped = true; jumps++;
      if (shots < 2) { await w(260); await p.screenshot({ path: `${process.env.OUT}_jump${shots++}.jpg`, type: 'jpeg', quality: 86 }); } }
    if (dt < 1.5) break; await w(40); } }
await p.keyboard.up('KeyW'); await p.keyboard.up('ShiftLeft'); await w(800);
const st = await p.evaluate(() => ({ falls: window.__roofFalls || 0, at: window.__roofFallAt || [], hud: (document.querySelector('#objective, #quest, .objective') || {}).innerText, obj: window.__game.objectives ? window.__game.objectives() : null }));
console.log('ran', ((Date.now() - t0) / 1000).toFixed(1) + 's', 'jumps', jumps, 'end', r2(await pos()), 'goal', r2(await goal()), JSON.stringify(st).slice(0, 400));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 86 });
// now off the side on purpose
const f0 = st.falls; await p.keyboard.down('KeyD'); await w(2600); await p.keyboard.up('KeyD'); await w(900);
const st2 = await p.evaluate(() => ({ falls: window.__roofFalls || 0, pos: window.__game.pos().map(v => +v.toFixed(2)) }));
console.log('after stepping off: falls', st2.falls - f0, JSON.stringify(st2));
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
