// A train robber's run along the roofs, played: run at each gap, jump it, on to the tender; then step off the side
// on purpose and see the fall cost a heart.   J=<job> OUT=prefix node _roofrun.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(5000);
const T = await p.evaluate(() => window.__trainStand);
console.log('train', JSON.stringify(T));
const pos = () => p.evaluate(() => window.__game.pos());
const start = await pos(); console.log('start', start.map(v => +v.toFixed(2)));
const targets = [...T.mids.slice(0, -1).reverse(), T.goal];
let cur = T.mids[T.mids.length - 1], jumps = 0, shots = 0, t0 = Date.now();
await p.keyboard.down('KeyW'); await p.keyboard.down('ShiftLeft');
for (const tg of targets) {
  let jumped = false;
  for (let i = 0; i < 400; i++) { const q = await pos();
    await p.evaluate((x, z) => window.__game.face(x, z), tg[0], tg[1]);
    const dc = Math.hypot(q[0] - cur[0], q[2] - cur[1]), dt = Math.hypot(q[0] - tg[0], q[2] - tg[1]);
    if (!jumped && dc > 4.9 && tg !== T.goal) { await p.keyboard.down('Space'); await w(90); await p.keyboard.up('Space'); jumped = true; jumps++;
      if (shots < 2) { await w(260); await p.screenshot({ path: `${process.env.OUT}_jump${shots++}.jpg`, type: 'jpeg', quality: 86 }); } }
    if (dt < 1.5) break; await w(40); }
  cur = tg;
}
await p.keyboard.up('KeyW'); await p.keyboard.up('ShiftLeft'); await w(800);
const end = await pos();
const st = await p.evaluate(() => ({ falls: window.__roofFalls || 0, won: !!(window.__game.facts && window.__game.facts().won), hud: (document.querySelector('#objective, #quest, .objective') || {}).innerText, hearts: (document.querySelector('#hearts') || {}).innerText }));
console.log('ran', ((Date.now() - t0) / 1000).toFixed(1) + 's', 'jumps', jumps, 'end', end.map(v => +v.toFixed(2)), JSON.stringify(st));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 86 });
// now off the side on purpose, from the middle of the last coach
await p.evaluate((x, z) => window.__game.tp(x, z), T.mids[T.mids.length - 1][0], T.mids[T.mids.length - 1][1]); await w(900);
const q0 = await pos(); console.log('back on roof', q0.map(v => +v.toFixed(2)));
await p.keyboard.down('KeyD'); await w(2600); await p.keyboard.up('KeyD'); await w(900);
const st2 = await p.evaluate(() => ({ falls: window.__roofFalls || 0, hearts: (document.querySelector('#hearts') || {}).innerText, pos: window.__game.pos().map(v => +v.toFixed(2)) }));
console.log('after stepping off', JSON.stringify(st2));
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
