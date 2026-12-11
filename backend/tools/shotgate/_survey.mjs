// A new game looked over: what the planner made of the sentence, then five pictures
// (as the player starts, the hero close from the front, the hero from high behind,
// the goal from the approach, the goal looking back).   J=N OUT=prefix node _survey.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--disable-gpu-sandbox', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 200)));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
const w = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 120; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {}); await w(6000);
const shot = async k => p.screenshot({ path: `${process.env.OUT}_${k}.jpg`, type: 'jpeg', quality: 86 });
await shot('0start');
const f = await p.evaluate(() => { const s = window.__spec || {}; s.entities = s.entities || []; const wd = s.world || {}, pl = s.player || {};
  const tags = {}; window.__scene.traverse(o => { const t = o.userData && o.userData.fsTag; if (t) tags[t.type] = (tags[t.type] || 0) + 1; });
  const hud = [...document.querySelectorAll('#objective, #goal, #hud, .objective, #quest')].map(e => e.innerText.replace(/\s+/g, ' ').slice(0, 160)).filter(Boolean);
  const r = window.__renderer && window.__renderer.info;
  return { title: s.title, genre: s.genre, world: wd.kind || wd.type || wd.biome, tod: wd.time || wd.tod || wd.timeOfDay, weather: wd.weather, hero: pl.kind || pl.model || pl.hero, goalRule: (s.goal && (s.goal.kind || s.goal.type)) || s.rule, mech: s.mechanic || s.mechanics, level: wd.level && (wd.level.kind || wd.level.type || Object.keys(wd.level).slice(0, 12)), ents: s.entities.map(e => e.name + ':' + e.behavior + 'x' + e.count).slice(0, 14), obj: (s.objectives || []).map(o => o.kind + ' ' + o.count + ' ' + o.label), ev: (s.events || []).map(e => e.when + '>' + e.then.join('|')), extra: { orchard: window.__orchard || null, monk: window.__monk || null, cave: window.__cave ? { tomb: window.__cave.tomb } : null, wreck: window.__wreck ? 1 : 0, ladder: window.__ladderState || null }, tags, hud, pos: window.__game.pos().map(v => +v.toFixed(1)), goal: window.__game.goal && window.__game.goal(), calls: r && r.render.calls, tris: r && r.render.triangles }; });
console.log(JSON.stringify(f));
const [x, y, z] = f.pos;
const yaw = await p.evaluate(() => { let h = null; try { h = window.__game.yaw ? window.__game.yaw() : null; } catch (e) {} return h; });
const g = f.goal;
let dx = 0, dz = 1; if (g) { const d = Math.hypot(g[0] - x, (g[2] ?? g[1]) - z) || 1; dx = (g[0] - x) / d; dz = ((g[2] ?? g[1]) - z) / d; }
await p.evaluate((gx, gz) => { try { window.__game.face(gx, gz); } catch (e) {} }, x + dx * 10, z + dz * 10); await w(600);
await p.evaluate(pn => { window.__camPin = pn; }, { pos: [x + dx * 2.6, y + 1.5, z + dz * 2.6], look: [x, y + 1.25, z] }); await w(2200); await shot('1hero');
await p.evaluate(pn => { window.__camPin = pn; }, { pos: [x - dx * 16, y + 11, z - dz * 16], look: [x + dx * 14, y, z + dz * 14] }); await w(2200); await shot('2over');
if (g) { const gx = g[0], gz = g[2] ?? g[1]; const gy = await p.evaluate((a, c) => window.__hAt ? window.__hAt(a, c) : 0, gx, gz);
  const up = async (cx, cz, lift) => Math.max(gy + lift, (await p.evaluate((a, c) => window.__hAt ? window.__hAt(a, c) : 0, cx, cz)) + 2.2);   // never under the ground
  const c3 = [gx - dx * 20 + dz * 5, gz - dz * 20 - dx * 5], c4 = [gx + dx * 9 - dz * 7, gz + dz * 9 + dx * 7];
  await p.evaluate(pn => { window.__camPin = pn; }, { pos: [c3[0], await up(c3[0], c3[1], 4.5), c3[1]], look: [gx, gy + 2.5, gz] }); await w(2500); await shot('3goal');
  await p.evaluate(pn => { window.__camPin = pn; }, { pos: [c4[0], await up(c4[0], c4[1], 7), c4[1]], look: [x, y, z] }); await w(2500); await shot('4back'); }
console.log(errs.length ? 'ERR ' + errs.join(' | ') : 'no errors');
await b.close();
