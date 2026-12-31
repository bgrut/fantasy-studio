// (a copy of _benchrun.mjs that also reports every frame over 40 ms: HITCH {json})
// One built game, measured in a real browser: does it run, does the hero move and fall, does the mission close.
//   J=<job> node _benchrun.mjs      (used by tools/bench/bench.py)   prints: BENCH {json}
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', ...(process.env.GPU === 'integrated' ? [] : ['--force_high_performance_gpu']),   // (2026-12-17) headless Chrome drew on the integrated chip beside a GeForce; a player's browser does not. GPU=integrated measures the weak one
  '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const cdp = await p.createCDPSession(); await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 1000 });
await p.evaluateOnNewDocument(() => { window.__np = []; let seen = null, pn = 0, t0 = 0; const f = () => { requestAnimationFrame(f); const r = window.__renderer, sc = window.__scene; if (!r || !sc || !(window.__game && window.__game.ready)) return;
  if (!t0) t0 = performance.now(); const P = r.info.programs || [];
  if (seen === null || performance.now() - t0 < 3000) { seen = new Set(); sc.traverse(o => seen.add(o.uuid)); pn = P.length; return; }
  if (P.length !== pn) { const fresh = []; sc.traverse(o => { if (!seen.has(o.uuid)) { seen.add(o.uuid); if (o.isMesh || o.isPoints || o.isSprite || o.isLine) { const m = Array.isArray(o.material) ? o.material[0] : o.material; fresh.push([o.type, o.name || (o.parent && o.parent.name) || '', m && m.type, m && !!m.map, m && !!m.transparent, m && !!m.onBeforeCompile && String(m.onBeforeCompile).length, m && m.userData && Object.keys(m.userData).join('.')]); } } });
    window.__np.push({ t: Math.round(performance.now() - t0), from: pn, to: P.length, names: P.slice(pn).map(x => (x.cacheKey || '').slice(0, 330)), fresh: fresh.slice(0, 14) }); pn = P.length; }
  else sc.traverse(o => seen.add(o.uuid)); }; requestAnimationFrame(f); });
await p.evaluateOnNewDocument(() => { window.__lf = []; let l = performance.now(); const f = () => { const n = performance.now(); if (n - l > 40 && window.__game && window.__game.ready) window.__lf.push([Math.round(n), Math.round(n - l)]); l = n; requestAnimationFrame(f); }; requestAnimationFrame(f); });
const errs = []; p.on('pageerror', e => errs.push(e.message.slice(0, 160)));
const w = ms => new Promise(r => setTimeout(r, ms));
const R = { runs: false, fps: null, moves: null, falls: null, closes: null, errs };
try {
  await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.waitForFunction(() => window.__game && window.__game.ready, { timeout: 120000 }).catch(() => {}); await cdp.send('Profiler.start');
  for (let i = 0; i < 240; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
  await w(4000); await p.click('#startbtn').catch(() => {}); await w(5000);
  const ready = await p.evaluate(() => !!(window.__game && window.__game.ready));
  // frames in five seconds
  const fps = await p.evaluate(() => new Promise(res => { let n = 0; const t0 = performance.now(); const f = () => { n++; if (performance.now() - t0 < 5000) requestAnimationFrame(f); else res(Math.round(n / 5)); }; requestAnimationFrame(f); }));
  R.fps = fps; R.runs = ready && errs.length === 0 && fps >= 20;
  R.gpu = await p.evaluate(() => { try { const gl = window.__renderer.getContext(), d = gl.getExtension('WEBGL_debug_renderer_info'); return d ? String(gl.getParameter(d.UNMASKED_RENDERER_WEBGL)).replace(/^ANGLE \(([^,]+), ([^,(]+?)(?: \(0x[0-9A-Fa-f]+\))? Direct3D.*$/, '$2').trim() : null; } catch (e) { return null; } });
  const mode = await p.evaluate(() => { try { return (window.SPEC || {}).player ? window.SPEC.player.mode : null; } catch (e) { return null; } });
  const spec = await p.evaluate(() => fetch('spec.json').then(r => r.json()).catch(() => null));
  const pmode = (spec && spec.player && spec.player.mode) || mode || 'walk';
  const genre = spec && spec.genre;
  R.mode = pmode; R.genre = genre;
  if (genre !== 'factory') {
    // W for two seconds
    const a = await p.evaluate(() => window.__game.pos());
    const fwd = spec.view === 'side' ? 'KeyD' : 'KeyW';   // a side-on game walks with A and D
    await p.keyboard.down(fwd); await w(2200); await p.keyboard.up(fwd);
    const c = await p.evaluate(() => window.__game.pos());
    R.moved_m = +Math.hypot(c[0] - a[0], c[2] - a[2]).toFixed(2); R.moves = R.moved_m > 0.5;
    // lifted six metres and let go (a body on foot)
    if (pmode === 'walk' && !(spec.world && spec.world.platforms)) {
      const g0 = await p.evaluate(() => window.__game.bpos());
      await p.evaluate(g => window.__game.tpy(g[0], g[1] + 6, g[2]), g0); await w(120);
      const up = await p.evaluate(() => window.__game.bpos()); await w(3000);
      // (2026-12-17) set down inside a roof slab the body takes two seconds to work free before it drops: wait for it to
      // come to rest (up to eight seconds more), not for a fixed three
      let dn = await p.evaluate(() => window.__game.bpos());
      for (let i = 0; i < 16; i++) { await w(500); const d2 = await p.evaluate(() => window.__game.bpos()); const still = Math.abs(d2[1] - dn[1]) < 0.02; dn = d2; if (still) break; }
      R.lift_m = +(up[1] - g0[1]).toFixed(2); R.rest_m = +(dn[1] - g0[1]).toFixed(2);
      await w(600); const dn2 = await p.evaluate(() => window.__game.bpos());
      // it fell, and it is standing on something (the ground, or a roof or deck that was over its head)
      R.falls = up[1] - g0[1] > 2 && dn[1] < up[1] - 1.5 && Math.abs(dn2[1] - dn[1]) < 0.05;
      R.on_ground = Math.abs(dn[1] - g0[1]) < 0.6;
      // indoors, six metres up is above the ceiling and the body comes to rest on the floor over it: that says nothing
      // about falling. Under a roof the test is two metres, inside the room
      if (!R.falls && Math.abs(dn2[1] - dn[1]) < 0.05 && dn[1] - g0[1] > 2) {
        await p.evaluate(g => window.__game.tpy(g[0], g[1] + 2, g[2]), g0); await w(120);
        const up2 = await p.evaluate(() => window.__game.bpos()); await w(2500);
        const dn3 = await p.evaluate(() => window.__game.bpos()); await w(500); const dn4 = await p.evaluate(() => window.__game.bpos());
        R.lift_m = +(up2[1] - g0[1]).toFixed(2); R.rest_m = +(dn3[1] - g0[1]).toFixed(2); R.under_roof = true;
        R.falls = up2[1] - g0[1] > 1 && dn3[1] < up2[1] - 1 && Math.abs(dn4[1] - dn3[1]) < 0.05;
        R.on_ground = Math.abs(dn3[1] - g0[1]) < 0.6;
      }
    }
    // (2026-12-17) the mission is played from a fresh start: a thief who stood through the walk and fall tests above had
    // been caught by the museum's guards, and the game, rightly lost, would not close
    await p.reload({ waitUntil: 'domcontentloaded', timeout: 90000 });
    for (let i = 0; i < 240; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
    await w(3000); await p.click('#startbtn').catch(() => {}); await w(2500);
    // the mission: touch every pickup, strike every foe down, stand on the goal; is it won
    const closes = await p.evaluate(async () => { const G = window.__game, s = ms => new Promise(r => setTimeout(r, ms));
      const q0 = G.quest(); if (!q0 || !q0.total) return null;
      for (let round = 0; round < 60 && !G.quest().won; round++) {
        const left = G.objectives().left;
        // a thing to mend, light, or find: stand at it and hold E until it is done
        const spots = (!left.length && window.__repairSpots) ? window.__repairSpots() : [];
        if (spots.length) { const t = spots[0]; G.tp(t[0], t[1]); await s(300); G.keys.KeyE = true; await s(5200); G.keys.KeyE = false; await s(200); continue; }
        if (left.length) { const t = left[0]; G.tp(t[0], t[2]); await s(450); try { window.dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e' })); window.dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyE', key: 'e' })); } catch (e) {} await s(250); continue; }
        // (2026-12-18) a walk that comes before the fight is walked first: the foes are not there to strike until it is done
        if (/^(reach|get to|go to)\b/i.test(G.quest().active || '')) { const g0 = (G.goalAt && G.goalAt()) || G.goal(); if (g0) { G.tp(g0[0], g0[2] ?? g0[1]); await s(1200); continue; } }
        const foes = G.npcs().map((n, i) => [n, i]).filter(([n]) => (n.behavior === 'hostile' || n.behavior === 'guard') && !n.dead);
        if (foes.length) { for (let k = 0; k < 8; k++) G.hurt(foes[0][1], 99); await s(350); continue; }
        const g = (G.goalAt && G.goalAt()) || G.goal(); if (g) { G.tp(g[0], g[2] ?? g[1]); await s(900); }
        await s(300);
      }
      const q = G.quest(); return { won: !!q.won, lost: !!q.lost, step: q.step, total: q.total, active: q.active }; });
    // the script can touch pickups, strike foes down and stand on the goal. A mission that asks for something else
    // (herd, deliver, repair, hold out, name a culprit) is not a failure of the game; it is outside what this can play
    if (closes) { R.quest = closes;
      R.closes = closes.won ? true : (/^(collect|gather|find|defeat|destroy|sink|shoot|hunt|reach|get to|go to|put down|pick)/i.test(closes.active || '') ? false : null);
      if (R.closes === null) R.unplayed = closes.active; }
  }
} catch (e) { R.error = String(e.message || e).slice(0, 200); }
try { const { profile } = await cdp.send('Profiler.stop'); const byId = {}; for (const n of profile.nodes) byId[n.id] = n; const par = {}; for (const n of profile.nodes) for (const c of (n.children || [])) par[c] = n.id;
  // samples that fall inside a stall: runs of non-idle samples longer than 150 ms
  const name = id => { const f = byId[id].callFrame; return f.functionName + ' ' + f.url.split('/').pop() + ':' + f.lineNumber; };
  let t = profile.startTime, run = [], runT = 0; const stalls = [];
  const flush = () => { if (runT > 150000) { const self = {}; for (const [id, d] of run) { let k = name(id); self[k] = (self[k] || 0) + d; let q = id, st = []; while (par[q] && st.length < 40) { q = par[q]; st.push(name(q)); } const g = st.find(x => / game\.js:/.test(x)) || '?'; self['<-' + g] = (self['<-' + g] || 0) + d; }
      stalls.push({ ms: Math.round(runT / 1000), top: Object.entries(self).sort((x, y) => y[1] - x[1]).slice(0, 9).map(([k, v]) => [k, Math.round(v / 1000)]) }); } run = []; runT = 0; };
  profile.samples.forEach((id, i) => { const d = profile.timeDeltas[i]; const fn = byId[id].callFrame.functionName; if (fn === '(idle)') flush(); else { run.push([id, d]); runT += d; } }); flush();
  console.log('STALLS ' + JSON.stringify(stalls.sort((x, y) => y.ms - x.ms).slice(0, 5)));
} catch (e) { console.log('STALLS err ' + e.message); }
try { console.log('NEWPROG ' + JSON.stringify(await p.evaluate(() => window.__np))); } catch (e) {}
try { const lf = await p.evaluate(() => window.__lf); console.log('HITCH ' + JSON.stringify({ n: lf.length, worst: Math.max(0, ...lf.map(x => x[1])), over100: lf.filter(x => x[1] > 100), list: lf.slice(0, 60) })); } catch (e) { console.log('HITCH err ' + e.message); }
console.log('BENCH ' + JSON.stringify(R)); await b.close();
