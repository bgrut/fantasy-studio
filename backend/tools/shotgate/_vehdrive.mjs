// Does a vehicle built in code go nose first? Holds W, then reports the cosine between the way the hero
// travelled and the way the machine's nose points (1 = nose first, -1 = backwards), the distance covered,
// and photographs it from the side while it is still moving.   J=<job> [SECS=5] [D=14] OUT=file.jpg node _vehdrive.mjs
import puppeteer from 'puppeteer-core';
const J = process.env.J, SECS = +(process.env.SECS || 5), D = +(process.env.D || 14);
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
await p.waitForFunction(() => window.__game && document.querySelector('#startbtn'), { timeout: 120000 }).catch(() => {});
await new Promise(r => setTimeout(r, 5000)); await p.click('#startbtn').catch(() => {}); await new Promise(r => setTimeout(r, 3000));
const p0 = await p.evaluate(() => window.__game.pos());
await p.keyboard.down('KeyW'); await new Promise(r => setTimeout(r, SECS * 1000));
const r = await p.evaluate((p0, D) => { const p1 = window.__game.pos(); let v = null, best = 1e9; const wp = new window.__scene.position.constructor();   // the hero's own: the built vehicle nearest where the hero is
  window.__scene.traverse(o => { if (o.userData && o.userData.procVehicle && o.userData.size) { o.getWorldPosition(wp); const dd = Math.hypot(wp.x - p1[0], wp.z - p1[2]); if (dd < best) { best = dd; v = o; } } });
  if (!v) return { err: 'no built vehicle in the scene' };
  const fw = v.getWorldDirection(new window.__scene.position.constructor()), dx = p1[0] - p0[0], dz = p1[2] - p0[2], d = Math.hypot(dx, dz) || 1e-6;
  const sx = dz / d, sz = -dx / d;
  window.__camPin = { pos: [p1[0] + sx * D + dx / d * D * 0.45, p1[1] + D * 0.28, p1[2] + sz * D + dz / d * D * 0.45], look: [p1[0], p1[1] + 0.5, p1[2]] };
  return { kind: v.userData.procVehicle, moved: +d.toFixed(1), climbed: +(p1[1] - p0[1]).toFixed(1), noseCos: +((fw.x * dx + fw.z * dz) / d).toFixed(2) }; }, p0, D);
await new Promise(r => setTimeout(r, 700));
if (process.env.OUT) await p.screenshot({ path: process.env.OUT, type: 'jpeg', quality: 90 });
await p.keyboard.up('KeyW');
console.log(J, JSON.stringify(r), errs.length ? 'errs ' + JSON.stringify(errs.slice(0, 3)) : '');
await b.close();
