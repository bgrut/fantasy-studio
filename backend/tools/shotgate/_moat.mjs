// Into the moat: put the hero over the water beside the drawbridge, and see what the game does.  J=<job> OUT=prefix node _moat.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(3000);
const S = await p.evaluate(() => window.__storm); console.log('storm', JSON.stringify(S));
const hearts = () => p.evaluate(() => ((document.querySelector('#hearts') || {}).innerText || '').split('♥').length - 1);
const pos = () => p.evaluate(() => window.__game.pos().map(v => +v.toFixed(2)));
const h0 = await hearts();
// from the bridge's foot, look at the moat
await p.evaluate((z) => { window.__game.tp(3.2, z); window.__game.face(12, z + 9); }, S.bridge[0] - 3); await w(1500);
await p.screenshot({ path: `${process.env.OUT}_look.jpg`, type: 'jpeg', quality: 88 });
await p.evaluate((x, z) => window.__game.tp(x, z), +(process.env.X || 6), S.moat); await w(700);
await p.screenshot({ path: `${process.env.OUT}_in.jpg`, type: 'jpeg', quality: 88 });
console.log('0.7s after', JSON.stringify(await pos()));
await w(3000); console.log('3.7s after', JSON.stringify(await pos()), 'hearts', h0, '->', await hearts(), 'falls', await p.evaluate(() => (window.__moat || {}).falls));
await p.screenshot({ path: `${process.env.OUT}_after.jpg`, type: 'jpeg', quality: 88 });
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
