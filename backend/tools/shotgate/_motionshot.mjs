// The hero in motion, seen from the side: hold the keys, and take N frames a little apart with the camera
// pinned beside the body.   J=N OUT=prefix [KEYS=KeyW,ShiftLeft] [N=4] [GAP=220] [DIST=3.2] node _motionshot.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(4500);
const keys = (process.env.KEYS === 'none' ? '' : (process.env.KEYS || 'KeyW')).split(',').filter(Boolean), N = +(process.env.N || 4), D = +(process.env.DIST || 3.2);
await p.evaluate(() => { const st = document.createElement('style'); st.textContent = 'body > *:not(canvas):not(#app):not(script):not(style){visibility:hidden !important} #app > *:not(canvas){visibility:hidden !important}'; document.head.appendChild(st); });
for (const k of keys) await p.keyboard.down(k);
await w(1400);
// the camera rides beside the hero: to the right of the way he is going, level with the chest
await p.evaluate((D) => { let last = window.__game.pos(), dir = [0, 1];
  window.__camPin = () => { const q = window.__game.pos(), dx = q[0] - last[0], dz = q[2] - last[2], l = Math.hypot(dx, dz); if (l > 0.004) dir = [dx / l, dz / l]; last = q;
    return { pos: [q[0] + dir[1] * D + dir[0] * 0.6, q[1] + 1.2, q[2] - dir[0] * D + dir[1] * 0.6], look: [q[0], q[1] + 0.9, q[2]] }; }; }, D);
await w(700);
if (process.env.ORBIT) await p.evaluate(() => { window.__orbitK = 0; });
for (let i = 0; i < N; i++) { if (process.env.ORBIT) { await p.evaluate((i, N, D) => { const q = window.__game.pos(), a = i / N * Math.PI * 2; window.__camPin = { pos: [q[0] + Math.sin(a) * D, q[1] + 1.1, q[2] + Math.cos(a) * D], look: [q[0], q[1] + 0.95, q[2]] }; }, i, N, D); await w(900); } await p.screenshot({ path: `${process.env.OUT}_${i}.jpg`, type: 'jpeg', quality: 88 }); await w(+(process.env.GAP || 220)); }
for (const k of keys) await p.keyboard.up(k);
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
