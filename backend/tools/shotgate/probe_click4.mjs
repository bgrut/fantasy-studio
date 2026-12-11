import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
await p.goto('http://127.0.0.1:8790/?fresh=1&nointro=1', { waitUntil:'domcontentloaded' }); await new Promise(r=>setTimeout(r,4500));
await p.mouse.click(640, 380); await new Promise(r=>setTimeout(r,300));
await p.keyboard.press('Tab'); await new Promise(r=>setTimeout(r,900));
console.log(await p.evaluate(() => { const F = window.__factory; const sc = F.screenOf(0, 12, 9); const c = F.cellUnder({ clientX: sc[0], clientY: sc[1] }); const c0 = F.cellUnder({ clientX: 640, clientY: 380 }); return JSON.stringify({ overhead: F.overhead, projected: sc.map(v => Math.round(v)), resolves: c, centre: c0 }); }));
await b.close();
