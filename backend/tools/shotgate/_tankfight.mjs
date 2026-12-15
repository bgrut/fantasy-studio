// A script fights a tank battle: it steers the hero's tank at the nearest enemy, fires when the gun bears,
// and reports shots, hits, kills, the rounds that came back and the hearts left.  J=<job> [SECS=70] OUT=dir node _tankfight.mjs
import puppeteer from 'puppeteer-core';
const J = process.env.J, SECS = +(process.env.SECS || 70), OUT = process.env.OUT;
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
await p.waitForFunction(() => window.__game && document.querySelector('#startbtn'), { timeout: 120000 }).catch(() => {});
await new Promise(r => setTimeout(r, 5000)); await p.click('#startbtn').catch(() => {}); await new Promise(r => setTimeout(r, 2500));
await p.keyboard.down('KeyW'); let shot = 0;
for (let t = 0; t < SECS * 2; t++) {
  const st = await p.evaluate(() => { const g = window.__game, pp = g.pos(), T = window.__tank; let best = null, bd = 1e9;
    for (const f of T.foes) { if (f.n.dead) continue; const o = f.n.obj.position, d = Math.hypot(o.x - pp[0], o.z - pp[2]); if (d < bd) { bd = d; best = o; } }
    if (best && bd > 30) g.face(best.x, best.z);
    let fired = false; if (best && bd < 80) fired = !!window.__tankFire();
    return { d: best ? Math.round(bd) : null, fired, alive: T.foes.filter(f => !f.n.dead).length, inAir: T.pool.filter(s => s.live).length, foeShells: T.pool.filter(s => s.live && !s.mine).length, cb: (typeof g.combat === 'function') ? g.combat() : null }; });
  if (st.d !== null && st.d <= 30) await p.keyboard.up('KeyW'); else await p.keyboard.down('KeyW');
  if (OUT && ((st.fired && shot < 3) || (st.foeShells && shot < 5 && shot >= 3))) { shot++; await new Promise(r => setTimeout(r, shot === 2 ? 1000 : 40)); await p.screenshot({ path: `${OUT}/fight_${shot}.jpg`, type: 'jpeg', quality: 88 }); }
  if (t % 10 === 0) console.log(t / 2, JSON.stringify(st).slice(0, 230));
  if (st.alive === 0) { await p.evaluate(() => { const f = window.__tank.foes.filter(f => f.wreck).pop(); if (f) { const w = new (window.__scene.position.constructor)(); f.t.getWorldPosition(w); window.__camPin = { pos: [w.x + 9, w.y + 4.5, w.z + 11], look: [w.x, w.y + 2.5, w.z] }; } }); await new Promise(r => setTimeout(r, 1500)); if (OUT) await p.screenshot({ path: `${OUT}/fight_end.jpg`, type: 'jpeg', quality: 88 }); break; }
  await new Promise(r => setTimeout(r, 500)); }
console.log('wreck', JSON.stringify(await p.evaluate(() => { const f = window.__tank.foes.filter(f => f.wreck).pop(); if (!f) return null; const w = new (window.__scene.position.constructor)(); f.t.getWorldPosition(w); window.__camPin = { pos: [w.x + 9, w.y + 5, w.z + 12], look: [w.x, w.y + 3.5, w.z] }; let c = null, n = 0; f.t.traverse(o => { if (o.isMesh) { n++; if (!c && o.material.map) c = o.material.color.getHexString(); } }); return { smokes: (window.__tank.smokes || []).slice(0, 2).map(q => [q.sm.visible, q.sm.parent === window.__scene, q.sm.position.toArray().map(Math.round), +q.sm.material.opacity.toFixed(2), +q.sm.scale.x.toFixed(1)]), at: [w.x, w.y, w.z].map(Math.round), inScene: f.t.parent === window.__scene, visible: f.t.visible, meshes: n, camo: c, hero: window.__game.pos().map(Math.round), pin: window.__camPin }; })));
await new Promise(r => setTimeout(r, 1200)); if (OUT) await p.screenshot({ path: `${OUT}/wreck.jpg`, type: 'jpeg', quality: 88 });
console.log(JSON.stringify(await p.evaluate(() => ({ shots: window.__tankShots || 0, hits: window.__tankHits || 0, alive: window.__tank.foes.filter(f => !f.n.dead).length, wrecks: window.__tank.foes.filter(f => f.wreck).length, objectives: window.__game.objectives() }))).slice(0, 500), errs.slice(0, 3));
await b.close();
