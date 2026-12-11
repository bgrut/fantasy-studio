import puppeteer from 'puppeteer-core';
const b = await puppeteer.launch({ headless: 'new', executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', args: ['--use-angle=d3d11','--enable-unsafe-swiftshader'] });
const p = await b.newPage(); await p.setViewport({ width: 1200, height: 420 });
const errs = []; p.on('pageerror', e => errs.push(e.message));
await p.goto('http://127.0.0.1:8789/games/job_252/dist/animview.html?m=assets/' + process.argv[2] + '&clip=' + (process.argv[3] || 'walk'), { waitUntil: 'domcontentloaded' });
for (let i = 0; i < 40; i++) { if (await p.evaluate(() => !!window.__done)) break; await new Promise(r => setTimeout(r, 500)); }
console.log(JSON.stringify(await p.evaluate(() => window.__done)), errs.join(' | '));
await p.screenshot({ path: 'C:/Users/bgrut/AppData/Local/Temp/claude/C--Users-bgrut-Desktop-FantasyAI-fantasy-studio/bf22f1cd-89a7-4f51-80d2-04dba58eb91a/scratchpad/anim_' + process.argv[2].replace('.glb', '') + '.jpg', type: 'jpeg', quality: 85 });
await b.close();
