// Photograph the vehicles built in code on the turntable (vehview.html, served from the repo root on 8791).
// SHOTS='tank:az=40;bus:az=140&variant=school' OUT=dir node _vehshot.mjs   -> dir/<n>_<kind>.jpg and each one's numbers
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 300))); p.on('console', m => { if (/warn|error/.test(m.type())) errs.push(m.text().slice(0, 300)); });
let n = 0;
for (const s of (process.env.SHOTS || 'bicycle').split(';')) { const [kind, qs] = s.split(':'); n++;
  await p.goto(`http://127.0.0.1:8791/backend/tools/shotgate/vehview.html?kind=${kind}&${qs || ''}`, { waitUntil: 'load', timeout: 60000 });
  await p.waitForFunction(() => window.__veh, { timeout: 20000 }).catch(() => {});
  await new Promise(r => setTimeout(r, +(process.env.WAIT || 500)));
  const f = `${process.env.OUT || '.'}/${String(n).padStart(2, '0')}_${kind}.jpg`; await p.screenshot({ path: f, type: 'jpeg', quality: 90 });
  console.log(f, JSON.stringify(await p.evaluate(() => window.__veh || null))); }
console.log('errs', JSON.stringify(errs.slice(0, 8)));
await b.close();
