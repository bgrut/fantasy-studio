// What a game downloads and how long it stalls. J=13463 node _loadprobe.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const req = []; const cdp = await p.createCDPSession(); await cdp.send('Network.enable');
const urls = {}; cdp.on('Network.responseReceived', e => { urls[e.requestId] = e.response.url; });
cdp.on('Network.loadingFinished', e => { req.push([urls[e.requestId] || '?', e.encodedDataLength]); });
await p.evaluateOnNewDocument(() => { window.__lf = []; let l = performance.now(); const f = () => { const n = performance.now(); if (n - l > 50) window.__lf.push([Math.round(n), Math.round(n - l)]); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); });
const t0 = Date.now();
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
await p.waitForFunction(() => window.__game && document.querySelector('#startbtn'), { timeout: 120000 }).catch(() => {});
const tBtn = Date.now() - t0;
await p.waitForFunction(() => window.__game && window.__game.ready, { timeout: 120000 }).catch(() => {});
const tReady = Date.now() - t0;
const atStart = await p.evaluate(() => Math.round(performance.now()));
await p.click('#startbtn').catch(() => {});
// walk forward and turn for 20 s
await p.evaluate(() => { window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyW', key: 'KeyW', bubbles: true })); });
await new Promise(r => setTimeout(r, 10000));
await p.evaluate(() => { window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyD', key: 'KeyD', bubbles: true })); });
await new Promise(r => setTimeout(r, 10000));
if (process.env.PROFILE) { await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 500 }); await cdp.send('Profiler.start');
  await new Promise(r => setTimeout(r, 4000)); const { profile } = await cdp.send('Profiler.stop');
  const self = {}; const dt = profile.timeDeltas; const byId = {}; for (const n of profile.nodes) byId[n.id] = n;
  profile.samples.forEach((id, i) => { const n = byId[id], k = n.callFrame.functionName + ' ' + n.callFrame.url.split('/').pop() + ':' + n.callFrame.lineNumber; self[k] = (self[k] || 0) + dt[i]; });
  console.log('PROFILE ' + JSON.stringify(Object.entries(self).sort((x, y) => y[1] - x[1]).slice(0, 25).map(([k, v]) => [k, Math.round(v / 1000)]))); }
const lf = await p.evaluate(() => window.__lf);
const tot = req.reduce((a, r) => a + r[1], 0);
const by = {}; for (const [u, n] of req) { const k = (u.split('/dist/')[1] || u).split('/')[0].split('?')[0]; by[k] = (by[k] || 0) + n; }
const play = lf.filter(x => x[0] > atStart + 500);
console.log(JSON.stringify({ requests: req.length, MB: +(tot / 1048576).toFixed(1), buttonMs: tBtn, readyMs: tReady,
  byFolderMB: Object.fromEntries(Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([k, v]) => [k, +(v / 1048576).toFixed(1)])),
  biggest: req.sort((a, b) => b[1] - a[1]).slice(0, 8).map(r => [(r[0].split('/dist/')[1] || r[0]), +(r[1] / 1048576).toFixed(1)]),
  longFramesBeforePlay: lf.length - play.length, longFramesInPlay: play.length, worstInPlayMs: Math.max(0, ...play.map(x => x[1])),
  playHitches: play.map(x => [x[0] - atStart, x[1]]).slice(0, 30) }));
await b.close();
