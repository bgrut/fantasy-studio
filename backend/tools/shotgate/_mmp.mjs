import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,720'] });
const p = await b.newPage(); await p.setViewport({width:1280,height:720});
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil:'domcontentloaded' });
await new Promise(r=>setTimeout(r,9000)); await p.click('#startbtn').catch(()=>{}); await new Promise(r=>setTimeout(r,2500));
await p.keyboard.down('KeyW'); await new Promise(r=>setTimeout(r,2500));
const s=[]; for (let i=0;i<8;i++){ s.push(await p.evaluate(()=>{ const m = window.__mm ? window.__mm() : null; const f = window.__game.facts(); return { mm: m && { take: m.take, rate: m.rate, cost: m.cost, jumps: m.jumps, wraps: m.wraps, loops: m.loops, frame: m.frame }, sp: +(window.__pSpeed||0).toFixed(2), eng: f.gait_engine && { lock: f.gait_engine.locks || f.gait_engine.lock } }; })); await new Promise(r=>setTimeout(r,400)); }
console.log(s.map(x=>JSON.stringify(x)).join('\n')); await b.close();
