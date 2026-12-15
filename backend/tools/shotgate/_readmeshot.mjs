// A clean picture of a built game for the README: started, every overlay hidden, from a named view or a pinned camera.
//   J=<job> VIEW=start|hero|over|goal|back|'{"pos":[..],"look":[..]}' OUT=file.jpg [WAIT=ms] [JS="expr run before the shot"] node _readmeshot.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1600,900', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1600, height: 900 });
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(+(process.env.WAIT || 5000));
if (process.env.JS) await p.evaluate(process.env.JS).catch(e => console.log('JS failed', e.message));
await p.evaluate(() => { const big = [...document.querySelectorAll('canvas')].filter(c => c.clientWidth >= 900);
  for (const el of document.body.querySelectorAll('*')) { if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue;
    if (big.includes(el) || big.some(c => el.contains(c))) continue; el.style.setProperty('visibility', 'hidden', 'important'); } });
const v = process.env.VIEW || 'start';
if (v !== 'start') await p.evaluate(async (v, D) => { const [x, y, z] = window.__game.pos(), g = window.__game.goal && window.__game.goal(), h = (a, c) => window.__hAt ? window.__hAt(a, c) : 0;
  let dx = 0, dz = 1; if (g) { const d = Math.hypot(g[0] - x, (g[2] ?? g[1]) - z) || 1; dx = (g[0] - x) / d; dz = ((g[2] ?? g[1]) - z) / d; }
  if (v[0] === '{') { window.__camPin = JSON.parse(v); return; }
  if (v === 'hero') { try { window.__game.face(x + dx * 10, z + dz * 10); } catch (e) {} const K = D || 1; window.__camPin = { pos: [x + (dx * 3.4 + dz * 1.2) * K, y + 1.5 * (K > 1 ? K * 0.6 : 1), z + (dz * 3.4 - dx * 1.2) * K], look: [x, y + (K > 1 ? 0.4 * K : 1.1), z] }; }
  else if (v === 'over') window.__camPin = { pos: [x - dx * 16, y + 11, z - dz * 16], look: [x + dx * 14, y, z + dz * 14] };
  else if (g) { const gx = g[0], gz = g[2] ?? g[1], gy = h(gx, gz), c = v === 'goal' ? [gx - dx * 20 + dz * 5, gz - dz * 20 - dx * 5] : [gx + dx * 9 - dz * 7, gz + dz * 9 + dx * 7];
    window.__camPin = v === 'goal' ? { pos: [c[0], Math.max(gy + 4.5, h(c[0], c[1]) + 2.2), c[1]], look: [gx, gy + 2.5, gz] } : { pos: [c[0], Math.max(gy + 7, h(c[0], c[1]) + 2.2), c[1]], look: [x, y, z] }; } }, v, +(process.env.D || 1));   // D: the hero view from D times as far, for a hero the size of a bus
await w(2600);
await p.screenshot({ path: process.env.OUT, type: 'jpeg', quality: 90 }); console.log('ok', process.env.OUT); await b.close();
