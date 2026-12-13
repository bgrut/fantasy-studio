// The Moon traverse, driven: W held, A and D steering by the rover's own track, out to each rock sample in turn and
// back to where the drive ends. Nothing is teleported.   J=<job> OUT=prefix node _moondrive.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(3000);
const st = () => p.evaluate(() => { const g = window.__game; return { q: g.pos(), left: g.objectives().left, got: g.objectives().collected, goal: g.goal(), quest: g.quest() }; });
const s0 = await st(); console.log('moon', JSON.stringify(await p.evaluate(() => ({ m: window.__moon, lm: window.__moonLM, st: window.__moonStation }))), '| samples', s0.left.length, '| ends at', JSON.stringify(s0.goal.map(v => +v.toFixed(1))), '|', s0.quest.active);
await p.keyboard.down('KeyW'); let last = s0.q, sign = 1, key = null, worse = 0, lastErr = 0, dist = 0, lo = 0, hi = 0, shots = 0, stuck = 0; const t0 = Date.now();
const steer = async k => { if (key === k) return; if (key) await p.keyboard.up(key); if (k) await p.keyboard.down(k); key = k; };
while (Date.now() - t0 < 420000) { await w(110); const s = await st(); if (s.quest.won) break;
  const tg = s.left.length ? s.left.map(c => [c[0], c[2]]).sort((a, c) => Math.hypot(a[0] - s.q[0], a[1] - s.q[2]) - Math.hypot(c[0] - s.q[0], c[1] - s.q[2]))[0] : s.goal;
  const vx = s.q[0] - last[0], vz = s.q[2] - last[2], sp = Math.hypot(vx, vz); dist += sp; lo = Math.min(lo, s.q[1]); hi = Math.max(hi, s.q[1]); last = s.q;
  if (sp < 0.02) { if (++stuck > 25) { await steer(null); await p.keyboard.up('KeyW'); await p.keyboard.down('KeyS'); await w(1300); await p.keyboard.up('KeyS'); await p.keyboard.down('KeyW'); stuck = 0; } continue; } stuck = 0;
  const tx = tg[0] - s.q[0], tz = tg[1] - s.q[2], err = Math.atan2(vx * tz - vz * tx, vx * tx + vz * tz);
  if (Math.abs(err) > Math.abs(lastErr) + 0.02 && key) { if (++worse > 9) { sign = -sign; worse = 0; } } else worse = 0; lastErr = err;
  await steer(Math.abs(err) < 0.1 ? null : (err * sign > 0 ? 'KeyA' : 'KeyD'));
  if (shots < 3 && s.q[1] < s0.q[1] - 0.8 - shots * 0.3) { await p.screenshot({ path: `${process.env.OUT}_crater${shots++}.jpg`, type: 'jpeg', quality: 88 }); } }
await steer(null); await p.keyboard.up('KeyW'); await w(3000);
const e = await st();
console.log('took', ((Date.now() - t0) / 1000).toFixed(0) + 's | drove', dist.toFixed(0), 'm | lowest', (lo - s0.q[1]).toFixed(1), 'highest', (hi - s0.q[1]).toFixed(1), '| samples', e.got, '| won', e.quest.won, '| card', await p.evaluate(() => !!document.body.innerText.match(/play again/i)));
await p.screenshot({ path: `${process.env.OUT}_end.jpg`, type: 'jpeg', quality: 88 });
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
