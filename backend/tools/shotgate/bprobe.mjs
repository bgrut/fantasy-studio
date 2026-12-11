import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
const logs = []; p.on('console', m => { if (/building|late|kit/i.test(m.text())) logs.push(m.text().slice(0,160)); });
await p.goto('http://127.0.0.1:8789/games/job_' + process.env.B + '/dist/?noguide=1', { waitUntil:'domcontentloaded', timeout:120000 });
await new Promise(r => setTimeout(r, 9000));
console.log(JSON.stringify(await p.evaluate(() => ({ doors: (window.__doors || []).length, late: (window.__lateBuildings || []).length, ready: !!window.__facadeKitReady, landmark: window.__landmark || null, torches: (window.__torches || []).length }))), '| logs', logs.join(' | ') || 'none');
await b.close();
