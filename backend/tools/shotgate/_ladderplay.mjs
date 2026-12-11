// The ladder rescue played through: stand in the basket, press E, ride up, bring one down, and again
// for each one waiting at the window.   J=N OUT=prefix node _ladderplay.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(5000);
const st = () => p.evaluate(() => ({ ...(window.__ladderState || {}), won: !!document.querySelector('#win, .win')?.offsetParent, hud: (document.querySelector('#hud')?.innerText || '').replace(/\s+/g, ' ').slice(-90) }));
const n = (await st()).of || 1;
console.log('waiting at the window:', n);
for (let k = 0; k < n; k++) {
  await p.evaluate(() => { const r = window.__fireRescue.rest; window.__game.tp(r[0], r[1]); }); await w(1500);
  await p.keyboard.press('KeyE');
  for (let i = 0; i < 60; i++) { await w(500); const s = await st(); if (i === 16 && process.env.OUT) await p.screenshot({ path: `${process.env.OUT}_${k}.jpg`, type: 'jpeg', quality: 86 }); if (s.phase === 'rest' && s.saved === k + 1 || s.phase === 'done') break; }
  console.log('ride', k + 1, JSON.stringify(await st()));
}
await w(2500);
if (process.env.OUT) await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 86 });
console.log('end', JSON.stringify(await p.evaluate(() => ({ text: document.body.innerText.replace(/\s+/g, ' ').slice(0, 260) }))));
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
