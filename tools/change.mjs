/**
 * Other cars and stages while the page stays (docs/app.md): clicks and keys in the real menu.
 *
 *   node tools/change.mjs [lost quick early keys memory]        BASE=address of the page, OUT=folder for pictures (shots/change)
 *
 * lost = files do not come (needs a built game, `npm run build` and `node tools/serve.ts`: only that has the list of files which are fetched before anything is changed); quick = many choices at once; early = start while a car is loading; keys = without a mouse; memory = a round through everything leaves nothing behind on the graphics card. Exit code 1 when a check fails.
 */
import fs from 'node:fs'; import path from 'node:path'; import { openBrowser } from './browser.mjs';

const parts = process.argv.slice(2), all = !parts.length, has = q => all || parts.includes(q), BASE = process.env.BASE || 'http://localhost:5199/', out = process.env.OUT || path.join(import.meta.dirname, '../shots/change'); fs.mkdirSync(out, { recursive: true });
const NAME = { varg: 'VARG R4', car2: 'RONIN RS', trollvei: 'Trollvei', back: 'Trollvei reversed', skye: 'Skye', skyeback: 'Skye reversed', quiraing: 'Quiraing', staffin: 'Staffin', staffinback: 'Staffin reversed', flodigarry: 'Flodigarry', flodigarryback: 'Flodigarry reversed' }, PLACE = q => ['trollvei', 'back'].includes(q) ? 'Norway' : 'Isle of Skye', sleep = ms => new Promise(r => setTimeout(r, ms)), secs = t => ((Date.now() - t) / 1000).toFixed(1) + ' s';
let bad = 0; const ok = (good, what) => { console.log(good ? 'ok   ' : 'WRONG', what); if (!good) bad++; }, B = await openBrowser({ w: 1280, h: 720, timeout: 100000 });
/** counts buffers and textures that are alive */
const count = () => { const m = window.__alive = { buffers: 0, textures: 0 }, live = new WeakSet(), D = GPUDevice.prototype; for (const [make, kind, C] of [['createBuffer', 'buffers', GPUBuffer], ['createTexture', 'textures', GPUTexture]]) { const f = D[make], end = C.prototype.destroy; D[make] = function (o) { const q = f.call(this, o); live.add(q); m[kind]++; return q; }; C.prototype.destroy = function () { if (live.delete(this)) m[kind]--; return end.call(this); }; } };
try {
  const p = await B.browser.newPage(), said = []; let block = null, loads = 0; await p.setViewport({ width: 1280, height: 720 }); await p.evaluateOnNewDocument(count); await p.setRequestInterception(true);
  p.on('request', r => { if (block?.test(r.url())) r.abort(); else r.continue(); }); p.on('load', () => loads++); p.on('pageerror', e => said.push('page error ' + e.message)); p.on('console', m => { if (/error|warn/.test(m.type()) && !/Failed to load resource/.test(m.text())) said.push(m.text().slice(0, 300)); });
  const state = () => p.evaluate(() => { const a = window.__app, w = a.changes.want; return { car: a.spec.id, stage: a.stage.id, game: a.game.stage, want: w.car.id + ' ' + w.stage.id, phase: a.phase, warn: document.querySelector('.page .warn')?.textContent ?? '', menu: [...document.querySelectorAll('.page button.item')].slice(0, 3).map(e => e.innerText.replace(/\s+/g, ' ')).join(' | ') }; });
  const until = (f, ms = 60000) => p.waitForFunction(f, { timeout: ms, polling: 50 }), idle = () => until(() => window.__app?.game && window.__app.phase === 'menu' && window.__app.changes.ready), warned = () => until(() => document.querySelector('.page .warn')?.textContent), line = () => until(() => window.__app.phase === 'countdown'), menu = async () => { await p.evaluate(() => window.__app.game.toMenu()); await sleep(300); };
  const click = name => p.evaluate(name => { const b = [...document.querySelectorAll('.page button.item')].filter(e => !e.closest('.under')).find(e => e.firstElementChild.textContent === name); if (!b) throw new Error('no ' + name); b.click(); }, name), car = async q => { await click('Car'); await click(NAME[q]); }, stage = async q => { await click('Stage'); await click(PLACE(q)); await click(NAME[q]); }, shot = name => p.screenshot({ path: `${out}/${name}.png` });
  const go = async () => { const t = Date.now(); await click('Start stage'); await line(); const took = secs(t); await menu(); return took; };
  let t = Date.now(), s; await p.goto(BASE + '?test=1&quality=low&scale=.5&audio=1', { waitUntil: 'domcontentloaded' }); await idle(); console.log('loaded', secs(t)); await sleep(500);
  if (has('lost')) {
    block = /assets\/car2\//; await car('car2'); await warned(); s = await state(); await shot('lost_car'); ok(s.car === 'varg' && s.want === 'varg trollvei' && s.phase === 'menu', 'the car did not come: ' + s.warn + ' / ' + s.menu);
    block = null; t = Date.now(); await car('car2'); await idle(); s = await state(); ok(s.car === 'car2' && !s.warn && !/loading|%/.test(s.menu), 'it comes the second time, ' + secs(t) + ' / ' + s.menu);
    block = /assets\/skye\/(land|ground|scatter)/; await stage('skye'); await sleep(400); await click('Start stage'); await warned(); s = await state(); await shot('lost_stage'); ok(s.stage === 'trollvei' && s.phase === 'menu', 'the stage did not come: ' + s.warn + ' / ' + s.menu);
    block = null; const took = await go(); s = await state(); ok(s.stage === 'skye' && s.game === 'skye' && !/loading|%/.test(s.menu), 'it comes the second time, ' + took + ' / ' + s.menu); said.length = 0;
  }
  if (has('quick')) {
    for (const c of ['varg', 'car2', 'varg', 'car2']) { await car(c); await sleep(120); } s = await state(); const near = s.stage.startsWith('skye') ? 'skyeback' : 'back'; for (const q of ['trollvei', 'skye', near]) { await stage(q); await sleep(80); } await idle(); s = await state(); ok(s.car === 'car2' && s.stage === near && s.game === near, 'many choices end with the last one: ' + s.car + ' ' + s.stage + ' / ' + s.menu);
  }
  if (has('early')) {
    s = await state(); const c = s.car === 'varg' ? 'car2' : 'varg', q = s.stage.startsWith('skye') ? 'trollvei' : 'skye'; await car(c); await sleep(30); await stage(q); await sleep(30); t = Date.now(); await click('Start stage'); await sleep(300); await shot('early'); await line(); const took = secs(t); s = await state(); ok(s.car === c && s.stage === q && s.game === q, 'start while the car is loading, ' + took);
    await until(() => window.__app.phase === 'drive'); await p.keyboard.down('ArrowUp'); await sleep(2500); await p.keyboard.up('ArrowUp'); const v = await p.evaluate(() => window.__app.game.car.speed); await shot('driving'); ok(v > 8, `and it drives: ${(v * 3.6).toFixed(0)} km/h after 2.5 s`); await menu();
  }
  if (has('keys')) {
    const at = () => p.evaluate(() => document.activeElement?.innerText?.replace(/\s+/g, ' ') ?? ''), key = async k => { await p.keyboard.press(k); await sleep(120); }, to = async name => { for (let i = 0; i < 12 && !(await at()).startsWith(name); i++) await key('ArrowDown'); };
    await to('Stage'); await key('Enter'); await key('Enter'); await key('ArrowDown'); await key('Enter'); await sleep(400); await to('Start'); await key('Enter'); await line(); s = await state(); ok(s.want === s.car + ' ' + s.stage, 'another stage without a mouse: ' + s.stage); await menu();
  }
  if (has('memory')) {
    const list = ['car2', 'varg', 'skyeback', 'staffinback', 'flodigarry', 'skye', 'back', 'quiraing', 'trollvei'], alive = () => p.evaluate(async () => { await window.__app.damaged; return { ...window.__alive }; }), round = async say => { for (const q of list) { t = Date.now(); if (CARS.includes(q)) { await car(q); await idle(); if (say) console.log('     ', q, secs(t)); } else { await stage(q); await sleep(300); const took = await go(); if (say) console.log('     ', q, took); } } await sleep(500); return alive(); }, CARS = ['varg', 'car2'];
    await stage('trollvei'); await sleep(200); await go(); const one = await round(false), two = await round(true); ok(one.buffers === two.buffers && one.textures === two.textures, `a round through everything leaves nothing behind: ${JSON.stringify(one)} ${JSON.stringify(two)}`);
  }
  ok(loads === 1, 'the page has loaded once'); ok(!said.length, 'the console is quiet ' + said.slice(0, 4).join(' / '));
} catch (e) { bad++; console.log('WRONG', e.message); } finally { await B.close(); }
console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
