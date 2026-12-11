import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless:'new', executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe', args:['--use-angle=d3d11','--enable-unsafe-swiftshader','--window-size=1280,760'] });
const p = await b.newPage(); await p.setViewport({ width:1280, height:760 });
await p.goto('http://127.0.0.1:8790/?fresh=1&nointro=1', { waitUntil:'domcontentloaded' }); await new Promise(r=>setTimeout(r,4500));
await p.mouse.click(640, 380); await new Promise(r=>setTimeout(r,300));
await p.keyboard.press('Digit2'); await p.keyboard.press('Tab'); await new Promise(r=>setTimeout(r,900));
const t = await p.evaluate(() => { const F = window.__factory; const sc = F.screenOf(0, 12, 9); return { x: Math.round(sc[0]), y: Math.round(sc[1]), tool: F.tool, dpr: devicePixelRatio, iw: innerWidth, ih: innerHeight, cw: window.__renderer.domElement.width, ch: window.__renderer.domElement.height, cssw: window.__renderer.domElement.clientWidth }; });
console.log(JSON.stringify(t));
await p.mouse.click(t.x, t.y); await new Promise(r=>setTimeout(r,400));
const r = await p.evaluate(() => { const F = window.__factory, TY = F.TYPES; const out = []; for (let i = 0; i < F.N; i++) for (let j = 0; j < F.N; j++) { const c = F.cells[0][i][j]; if (c.t === TY.BELT) out.push([i, j]); } return { belts: out.length, near: out.filter(([i, j]) => Math.abs(i - 12) < 4 && Math.abs(j - 9) < 4) }; });
console.log('belts near the seam after a real click:', JSON.stringify(r));
// now a synthetic pointerdown on the canvas at the same point
const r2 = await p.evaluate(t => { const cv = window.__renderer.domElement; cv.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, clientX: t.x, clientY: t.y, button: 0, pointerType: 'mouse', isPrimary: true })); window.dispatchEvent(new PointerEvent('pointerup', { bubbles: true, button: 0 })); const F = window.__factory, TY = F.TYPES; const out = []; for (let i = 0; i < F.N; i++) for (let j = 0; j < F.N; j++) if (F.cells[0][i][j].t === TY.BELT && Math.abs(i - 12) < 4 && Math.abs(j - 9) < 4) out.push([i, j]); return out; }, t);
console.log('after a synthetic pointerdown:', JSON.stringify(r2));
await b.close();
