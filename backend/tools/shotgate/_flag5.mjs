import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1600,900'] });
const p = await b.newPage(); await p.setViewport({width:1600,height:900});
await p.goto('http://127.0.0.1:8790/?fresh=1&noguide=1', { waitUntil:'domcontentloaded', timeout:90000 });
await new Promise(r=>setTimeout(r,12000));
for (const [name, tile, off] of [['belt', [7, 28], [2.2, 1.6, 2.2]], ['seam', [12, 9], [3.5, 2.6, 3.5]]]) {
  await p.evaluate((tile, off) => {
    const F = window.__factory, w = F.tileWorld(0, tile[0], tile[1]);
    const t = Array.isArray(w) ? w : [w.x, w.y, w.z];
    // the face's up: top face (0) is +y in this worldlet
    window.__camPin = { pos: [t[0] + off[0], t[1] + off[1], t[2] + off[2]], look: [t[0], t[1] + 0.2, t[2]] };
  }, tile, off);
  await new Promise(r=>setTimeout(r,2000));
  await p.screenshot({ path: `${process.env.OUT}/flag_${name}.jpg`, type:'jpeg', quality:90 });
}
await b.close();
