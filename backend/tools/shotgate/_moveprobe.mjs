// How the hero moves, in numbers: the ramp up to a walk and a run, the stop, a turn-about, a standing jump,
// a running jump (tap and held), a jump just after stepping off (coyote) and the lean of the body.
//   J=N [OUT=prefix] node _moveprobe.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(5000);
await p.evaluate(() => { window.__mp = []; const f = () => { const q = window.__game.bpos(), L = (window.__game.facts().lean || {}), h = [L.pitch || 0, L.roll || 0]; const F = window.__game.facts(); window.__mp.push([performance.now(), q[0], q[1] - (window.__hAt ? window.__hAt(q[0], q[2]) : 0), q[2], h[0], h[1], F.walk_v || 0]); requestAnimationFrame(f); }; f(); });
const mark = async () => p.evaluate(() => window.__mp.length);
const seg = async (a, c) => p.evaluate((a, c) => window.__mp.slice(a, c), a, c);
const sp = (s) => s.map(q => [q[0], q[6]]);   // the game's own ground speed
const out = {};
// 1 — walk: hold W
let a = await mark(); await p.keyboard.down('KeyW'); await w(2200); let c = await mark(); let s = sp(await seg(a, c));
const vWalk = Math.max(...s.slice(-20).map(q => q[1])); out.walk = { top: +vWalk.toFixed(2), to90: +(((s.find(q => q[1] > vWalk * 0.9) || s[s.length - 1])[0] - s[0][0]) / 1000).toFixed(2) };
// 2 — run: add Shift
a = await mark(); await p.keyboard.down('ShiftLeft'); await w(2600); c = await mark(); s = sp(await seg(a, c));
const vRun = Math.max(...s.slice(-20).map(q => q[1])); out.run = { top: +vRun.toFixed(2), to90: +(((s.find(q => q[1] > vWalk + (vRun - vWalk) * 0.9) || s[s.length - 1])[0] - s[0][0]) / 1000).toFixed(2) };
const lean = await seg(c - 12, c); out.runLean = { pitch: +(lean.reduce((t, q) => t + q[4], 0) / lean.length).toFixed(3) };
// 3 — stop from a run
a = await mark(); await p.keyboard.up('KeyW'); await w(1500); c = await mark(); let raw = await seg(a, c);
out.stop = { dist: +Math.hypot(raw[raw.length - 1][1] - raw[0][1], raw[raw.length - 1][3] - raw[0][3]).toFixed(2) };
// 4 — turn about at a run: W then S
await p.keyboard.down('KeyW'); await w(1800); a = await mark(); await p.keyboard.up('KeyW'); await p.keyboard.down('KeyS'); await w(1600); c = await mark(); raw = await seg(a, c);
{ const d0 = [raw[3][1] - raw[0][1], raw[3][3] - raw[0][3]], l = Math.hypot(...d0) || 1; let far = 0, tFar = 0; for (const q of raw) { const along = ((q[1] - raw[0][1]) * d0[0] + (q[3] - raw[0][3]) * d0[1]) / l; if (along > far) { far = along; tFar = q[0]; } }
  out.turnAbout = { overshoot: +far.toFixed(2), after: +((tFar - raw[0][0]) / 1000).toFixed(2), roll: +Math.max(...raw.map(q => Math.abs(q[5]))).toFixed(3) }; }
await p.keyboard.up('KeyS'); await p.keyboard.up('ShiftLeft'); await w(1200);
// 5 — a standing jump, Space held
const jump = async (holdMs) => { const a = await mark(); await p.keyboard.down('Space'); await w(holdMs); await p.keyboard.up('Space'); await w(2000 - Math.min(holdMs, 1900)); const c = await mark(); const r = await seg(a, c);
  const y0 = r[0][2]; let apex = 0, t0 = null, t1 = null; for (const q of r) { const h = q[2] - y0; if (h > apex) apex = h; if (h > 0.03 && t0 === null) t0 = q[0]; if (t0 !== null && h > 0.03) t1 = q[0]; }
  return { apex: +apex.toFixed(2), air: +(((t1 || 0) - (t0 || 0)) / 1000).toFixed(2), dist: +Math.hypot(r[r.length - 1][1] - r[0][1], r[r.length - 1][3] - r[0][3]).toFixed(2) }; };
out.jumpHeld = await jump(900);
out.jumpTap = await jump(70);
// 6 — a running jump
await p.keyboard.down('ShiftLeft'); await p.keyboard.down('KeyW'); await w(1500); out.runJump = await jump(900); await p.keyboard.up('KeyW'); await p.keyboard.up('ShiftLeft'); await w(800);
// 7 — holding Space: does the hero hop again and again?
a = await mark(); await p.keyboard.down('Space'); await w(4000); await p.keyboard.up('Space'); c = await mark(); raw = await seg(a, c);
{ let hops = 0, up = false; const y0 = raw[0][2]; for (const q of raw) { const h = q[2] - y0; if (!up && h > 0.3) { up = true; hops++; } if (up && h < 0.05) up = false; } out.heldSpaceHops = hops; }
console.log(JSON.stringify(out));
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
