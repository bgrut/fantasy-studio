import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
p.on('console', m => console.log('  page:', m.text()));
await p.goto('http://127.0.0.1:8790/?fresh=1&nointro=1', { waitUntil:'domcontentloaded' }); await new Promise(r=>setTimeout(r,4500));
await p.keyboard.press('Digit1'); await p.keyboard.press('Tab'); await new Promise(r=>setTimeout(r,900));
const t = await p.evaluate(() => {
  const F = window.__factory; const sc = F.screenOf(0, 12, 9);
  window.__renderer.domElement.addEventListener('pointerdown', e => {
    console.log('pointerdown seen: client', e.clientX, e.clientY, 'button', e.button, 'overhead', F.overhead, 'tool', F.tool, 'tile', JSON.stringify(F.cellUnder(e)), 'inspect', document.body.classList.contains('inspect'));
  }, true);
  return { x: Math.round(sc[0]), y: Math.round(sc[1]) };
});
await p.mouse.click(t.x, t.y); await new Promise(r=>setTimeout(r,400));
console.log('tile after:', await p.evaluate(() => window.__factory.cells[0][12][9].t), '(1 = miner, 4 = node)');
await b.close();
