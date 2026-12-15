// A script fights with a gunship's rockets or a submarine's torpedoes: it flies or swims at the nearest enemy, matches
// its height, fires when the nose bears, and reports shots, hits, kills, what came back and the hearts left.
// J=<job> [SECS=70] OUT=dir node _ordfight.mjs
import puppeteer from 'puppeteer-core';
const J = process.env.J, SECS = +(process.env.SECS || 70), OUT = process.env.OUT;
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
await p.waitForFunction(() => window.__game && document.querySelector('#startbtn'), { timeout: 120000 }).catch(() => {});
await new Promise(r => setTimeout(r, 5000)); await p.click('#startbtn').catch(() => {}); await new Promise(r => setTimeout(r, 2500));
console.log('hint', await p.evaluate(() => (document.querySelector('#hud .hint') || {}).textContent), 'ord', await p.evaluate(() => !!window.__ord && { hero: !!window.__ord.hero, foes: window.__ord.foes.length, fire: !!window.__ordFire }));
await p.keyboard.down('KeyW'); let shot = 0, held = null;
const hold = async (k) => { if (held === k) return; if (held) await p.keyboard.up(held); held = k; if (k) await p.keyboard.down(k); };
for (let t = 0; t < SECS * 4; t++) {
  const st = await p.evaluate(() => { const g = window.__game, pp = g.pos(), N = g.npcs().filter(n => !n.dead && (n.behavior === 'hostile' || n.behavior === 'guard')); let best = null, bd = 1e9;
    for (const n of N) { const d = Math.hypot(n.pos[0] - pp[0], n.pos[2] - pp[2]); if (d < bd) { bd = d; best = n; } }
    if (best) g.face(best.pos[0], best.pos[2]);
    let fired = false; if (best && bd < 110 && window.__ordFire) fired = !!window.__ordFire();
    const O = window.__ord || { pool: [] };
    return { d: best ? Math.round(bd) : null, dy: best ? +(best.pos[1] - pp[1]).toFixed(1) : 0, y: +pp[1].toFixed(1), fired, alive: N.length, mine: O.pool.filter(s => s.live && s.mine).length, theirs: O.pool.filter(s => s.live && !s.mine).length, cb: (typeof g.combat === 'function') ? g.combat() : null, won: g.won ? g.won() : null }; });
  if (st.d !== null && st.d <= +(process.env.KEEP || 45)) await p.keyboard.up('KeyW'); else await p.keyboard.down('KeyW');
  { const dy = st.dy + +(process.env.ALT || 0); await hold(dy > 2.5 ? 'Space' : dy < -2.5 ? 'KeyC' : null); }   // ALT=10 holds ten metres over what it hunts
  if (OUT && ((st.mine && shot < 3) || (st.theirs && shot < 6 && shot >= 3))) { shot++; await new Promise(r => setTimeout(r, shot === 2 ? 300 : 60)); await p.screenshot({ path: `${OUT}/ord_${J}_${shot}.jpg`, type: 'jpeg', quality: 88 }); }
  if (t % 16 === 0) console.log(t / 4, JSON.stringify(st).slice(0, 260));
  if (st.alive === 0) break;
  await new Promise(r => setTimeout(r, 250)); }
await hold(null); await p.keyboard.up('KeyW');
const down = await p.evaluate(() => { const f = (window.__ord ? window.__ord.foes : []).filter(f => f.down).pop(); if (!f) return null; const w = f.v.position; window.__camPin = { pos: [w.x + 10, w.y + 5, w.z + 13], look: [w.x, w.y + 2, w.z] }; return { at: w.toArray().map(n => +n.toFixed(1)), stage: f.down }; });
console.log('down', JSON.stringify(down)); await new Promise(r => setTimeout(r, 4500)); if (OUT && down) await p.screenshot({ path: `${OUT}/ord_${J}_down.jpg`, type: 'jpeg', quality: 88 });
console.log(JSON.stringify(await p.evaluate(() => ({ shots: window.__ordShots || 0, hits: window.__ordHits || 0, alive: window.__game.npcs().filter(n => !n.dead && n.behavior === 'hostile').length, downed: (window.__ord ? window.__ord.foes : []).filter(f => f.down).map(f => f.down), objectives: window.__game.objectives(), combat: window.__game.combat && window.__game.combat() }))).slice(0, 700), errs.slice(0, 4));
await b.close();
