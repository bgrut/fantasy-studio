// Several frames from one pinned camera, a little apart (something that moves on a beat):
//   J=N PIN='{"pos":[..],"look":[..]}' OUT=prefix [N=4] [GAP=800] node _pinseq.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(4000);
await p.evaluate((pin) => { window.__camPin = pin; const st = document.createElement('style'); st.textContent = 'body > *:not(canvas):not(#app):not(script):not(style){visibility:hidden !important} #app > *:not(canvas){visibility:hidden !important}'; document.head.appendChild(st); }, JSON.parse(process.env.PIN));
await w(2000);
for (let i = 0; i < +(process.env.N || 4); i++) { await p.screenshot({ path: `${process.env.OUT}_${i}.jpg`, type: 'jpeg', quality: 88 }); await w(+(process.env.GAP || 800)); }
await b.close();
