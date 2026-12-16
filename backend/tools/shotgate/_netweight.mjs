// How much a browser downloads before a built game is playable, and after 20 s in it. J=<job> node _netweight.mjs, or URL=<a published link> node _netweight.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const got = []; p.on('response', async r => { try { const u = new URL(r.url()); const buf = await r.buffer(); got.push([u.pathname.replace(/^.*\/dist\//, ''), buf.length]); } catch (e) {} });
const w = ms => new Promise(r => setTimeout(r, ms)), mb = n => +(n / 1048576).toFixed(1), sum = () => got.reduce((a, g) => a + g[1], 0);
const t0 = Date.now();
await p.goto(process.env.URL || `http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: "domcontentloaded" });
for (let i = 0; i < 240; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
const ready = { mb: mb(sum()), files: got.length, s: +((Date.now() - t0) / 1000).toFixed(1) };
await w(3000); await p.click('#startbtn').catch(() => {}); await w(20000);
const by = {}; for (const [f, n] of got) { const k = f.includes('/') ? f.split('/')[0] : f; by[k] = (by[k] || 0) + n; }
if (process.env.OUT) await p.screenshot({ path: process.env.OUT, type: "jpeg", quality: 85 });
console.log(JSON.stringify({ ready, after20s: { mb: mb(sum()), files: got.length }, by: Object.fromEntries(Object.entries(by).sort((a, c) => c[1] - a[1]).slice(0, 8).map(([k, v]) => [k, mb(v)])),
  biggest: got.sort((a, c) => c[1] - a[1]).slice(0, 8).map(([f, n]) => f + ' ' + mb(n)) }, null, 1)); await b.close();
