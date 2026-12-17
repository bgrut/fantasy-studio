// A player who has not moved is left alone; one who sets off is not. J=<job> node _gracecheck.mjs
import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11', '--window-size=1280,720', '--disable-renderer-backgrounding', '--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows'] });
const p = await b.newPage(); await p.setViewport({ width: 1280, height: 720 });
const w = ms => new Promise(r => setTimeout(r, ms));
await p.goto(`http://127.0.0.1:8789/games/job_${process.env.J}/dist/index.html?noguide=1`, { waitUntil: 'domcontentloaded' });
for (let i = 0; i < 240; i++) { if (await p.evaluate(() => !!(window.__game && window.__game.ready))) break; await w(500); }
await w(4000); await p.click('#startbtn').catch(() => {});
const hp = () => p.evaluate(() => { const c = window.__game.combat(); return [c.hp, c.lost, c.hostiles]; });
await w(35000); const still = await hp();
await p.keyboard.down('KeyW'); await w(4000); await p.keyboard.up('KeyW');
let after = null, t = 0; for (; t < 60; t += 3) { await w(3000); after = await hp(); if (after[0] < still[0] || after[1]) break; }
const near = await p.evaluate(() => { const P = window.__game.pos(); return Math.min(...window.__game.npcs().filter(n => (n.behavior === 'hostile' || n.behavior === 'guard') && !n.dead).map(n => Math.hypot(n.pos[0] - P[0], n.pos[2] - P[2]))); });
console.log(JSON.stringify({ job: process.env.J, hp_after_35s_still: still[0], hurt_after_moving: after[0] < still[0] || !!after[1], seconds_to_first_hit: after[0] < still[0] || after[1] ? t + 3 + 4 : null, nearest_foe_m: +near.toFixed(1) }));
await b.close();
