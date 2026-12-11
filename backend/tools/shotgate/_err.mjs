import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader'] });
const p = await b.newPage(); const errs=[]; p.on('pageerror', e=>errs.push((e.stack||e.message).slice(0,500))); p.on('console', m=>{ if(m.type()==='error'||m.type()==='warn') errs.push(m.type()+' '+m.text().slice(0,300)); }); p.on('requestfailed', r=>errs.push('REQFAIL '+r.url())); p.on('response', r=>{ if(r.status()>=400) errs.push(r.status()+' '+r.url()); });
await p.goto(`http://127.0.0.1:8789/games/${process.env.J}/dist/index.html`, { waitUntil:'domcontentloaded' });
await new Promise(r=>setTimeout(r,35000));
console.log(await p.evaluate(()=>!!window.__spec), JSON.stringify(errs.filter(e=>!/toNonIndexed/.test(e)).slice(0,8), null, 1));
await b.close();
