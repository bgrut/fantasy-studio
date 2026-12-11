import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1600,900'] });
const p = await b.newPage(); await p.setViewport({width:1600,height:900, deviceScaleFactor: 2});
await p.goto('http://127.0.0.1:8790/?fresh=1&noguide=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r=>setTimeout(r,12000));
await p.keyboard.press('KeyG').catch(()=>{});
await new Promise(r=>setTimeout(r,2000));
await p.screenshot({ path: process.env.OUT + '/flag_hi.png', clip: { x: 350, y: 80, width: 1200, height: 300 } });
await b.close();
