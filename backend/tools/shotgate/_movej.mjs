// Start a job, hold a key (KEY=KeyW HOLD=ms), and with the key still down print the value of an expression. J=10001 JS="expr" [OUT=shot.jpg] node _evalj.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200))); p.on('console', m => { if (/warn|error/.test(m.type()) && !/404|Failed to load/.test(m.text())) errs.push(m.text().slice(0, 200)); });
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
await p.waitForFunction(() => window.__game && document.querySelector('#startbtn'), { timeout: 120000 }).catch(() => {});
await new Promise(r => setTimeout(r, 5000)); await p.click('#startbtn').catch(() => {});
await new Promise(r => setTimeout(r, +(process.env.WAIT || 6000)));
await p.keyboard.down(process.env.KEY || 'KeyW'); await new Promise(r => setTimeout(r, +(process.env.HOLD || 2500)));
console.log(JSON.stringify(await p.evaluate(src => { try { return eval(src); } catch (e) { return 'ERR ' + e.message; } }, process.env.JS)));
await new Promise(r => setTimeout(r, +(process.env.AFTER || 400)));
if (process.env.OUT) await p.screenshot({ path: process.env.OUT, type: 'jpeg', quality: 88 });   // OUT=file.jpg: the frame as the expression left it
console.log('errs', JSON.stringify(errs.slice(0, 6)));
await b.close();
