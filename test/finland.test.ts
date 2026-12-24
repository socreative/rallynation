/** The gravel road in Finland (pipeline/finland, src/stages.ts): files, ground, light, both ways, all cars, people of every kind.
 *   node test/finland.test.ts [road | drive | people]   no word = all of it */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { CARS, CAR_IDS, onDry } from '../src/cars.ts';
import { metres, ROADS, STAGES } from '../src/stages.ts';
import { Game } from '../src/game/game.ts';
import { fingerprint } from '../src/game/record.ts';
import { checkRun } from '../src/game/check.ts';
import { isDry, lookText, looksOf, newWeather, weatherAt } from '../src/game/stage.ts';
import { menuOf, shotsOf } from '../src/game/cameras.ts';
import { paceFor, Plan } from '../src/physics/ai.ts';
import { surfacePoint, Track } from '../src/world/track.ts';
import { RACE } from '../src/world/back.ts';
import { DEFAULT_SETTINGS } from '../src/types.ts';
import { STYLES } from './physics.drivers.ts';
import { playGame } from './physics.replay.ts';

const only = process.argv.slice(2), part = name => { const on = !only.length || only.includes(name); if (on) console.log('\n' + name); return on; }; let bad = 0; const ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, m = Math.max;
const store = new Map(); Object.defineProperty(globalThis, 'localStorage', { value: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k) }, configurable: true });
const A = path.join(import.meta.dirname, '../public/assets'), pack = async f => { const p = path.join(A, f); return parsePack(new Uint8Array(fs.readFileSync(p)), p); }, own = Object.values(STAGES).filter(s => s.road === 'kuusijarvi');
const R = await Track.from(await pack('kuusijarvi/track.pack'), await pack('kuusijarvi/run.pack')), L = R.length; R.use();

if (part('road')) {
  { const F = Object.values(ROADS.kuusijarvi.files), gone = F.filter(f => !fs.existsSync(path.join(A, f))); ok('every file is there, none is forgotten', !gone.length && fs.readdirSync(path.join(A, 'kuusijarvi')).filter(f => !f.startsWith('.')).every(f => F.includes('kuusijarvi/' + f)), gone.join(' ')); }
  ok('two stages, both as long as the menu says', own.length === 2 && own.every(s => metres(s) === 1490) && L === 1604 && R.roadId === 'kuusijarvi' && R.meta.gravel === true && ROADS.kuusijarvi.gravel === true);
  { const g = surfacePoint(); let low = 1, most = 0, water = 0, rough = 0; for (let s = 5; s < L - 5; s += 1) for (const d of [-1.6, -.75, 0, .75, 1.6]) { R.surface(s, d, g); low = Math.min(low, g.dirt); most = m(most, g.soft); if (g.water > .02) water++; } for (let s = 5; s < L - 5; s += .25) rough = m(rough, Math.abs(R.height(s + .25, .75) - 2 * R.height(s, .75) + R.height(s - .25, .75))); ok('loose from edge to edge, but no soft ground on the road', low > .7 && most < .4, `dirt ${low.toFixed(2)} or more, soft ${most.toFixed(2)} at most, puddles on ${(water / (L - 10) / 5 * 100).toFixed(1)} % of it, steps of ${(rough * 1000).toFixed(0)} mm`); }
  { const o = { s: 0, d: 0 }; let on = 0, sunk = 0; for (const q of R.solids) { R.project(q.x, q.y, NaN, o); const c = R.sample(o.s); if (Math.abs(o.d) - q.r < (o.d < 0 ? c.edgeL : c.edgeR) + .2) on++; if (Math.abs(o.d) < 20 && q.top < R.height(o.s, o.d) - .1) sunk++; } ok('nothing solid on the road or under the ground', !on && !sunk, `${on} ${sunk} of ${R.solids.length}`); }
  { const B = R.on(STAGES.kuusijarviback), q = RACE.kuusijarvi, kinds = T => T.solids.slice(q.from, q.to).map(x => { const p = T.project(x.x, x.y); return `${x.type} ${p.s.toFixed(0)} ${p.d.toFixed(1)}`; }), a = kinds(R.on(STAGES.kuusijarvi)), b = kinds(B); ok('the boards of the start and the finish stand the same way in both directions', a.length === 17 && a.join() === b.join(), a.slice(0, 3).join(', ')); R.use(); }
  { const p = await pack('kuusijarvi/light.pack'), e = await pack('kuusijarvi/evening.pack'), g = p.meta.amb; ok('light from the first metre to the last, for the closed sky and the summer day', (g.S - 1) * g.ds >= L && JSON.stringify(e.meta.amb.S) === JSON.stringify(g.S)); const s = await pack('kuusijarvi/sun.pack'); ok('and the shadows of the summer sun', !!s.meta, JSON.stringify(s.meta).slice(0, 120)); }
  { const w = newWeather(); let wrong = 0; for (const l of looksOf('kuusijarvi')) for (let s = 0; s <= L; s += 5) { weatherAt(s, w, 'kuusijarvi', l); if (l === 'own' ? !(w.sun === 1 && w.wet === 0 && w.rain === 0 && w.sunElevation > .4) : !(w.sun === 0 && w.wet === 1)) wrong++; } ok('sun and dust on a summer day, wet gravel in rain and mist', !wrong && isDry('own', 'kuusijarvi') && !isDry('fog', 'kuusijarvi') && !isDry('own', 'trollvei') && lookText('kuusijarvi', 'own').name === 'Summer day' && lookText('skye', 'own').name !== 'Summer day', wrong); }
  for (const s of own) { const T = R.on(s), S = shotsOf(T), M = menuOf(T); ok(`${s.id}: cameras without a gap, a place for the menu`, S.every((q, i) => !i || q.from === S[i - 1].to) && S.at(-1).to > T.course.finish && M.s > 20 && M.s < L - 20); }
  ok('tables of their own', new Set(own.flatMap(s => CAR_IDS.flatMap(id => [CARS[id], onDry(CARS[id])].map(c => fingerprint(R.on(s), c.p))))).size === 4 * CAR_IDS.length); R.use();
}
if (part('drive')) for (const s of own) for (const id of CAR_IDS) {
  const T = R.on(s), g = new Game(T, null, { ...DEFAULT_SETTINGS }, onDry(CARS[id])); g.counts = false; g.demo(); let t = 0, up = 0, wide = 0, hits = 0, wrong = 0, top = 0; const jumps = [];
  while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; if (g.car.wheels.every(w => !w.contact)) up += 1 / 60; else { if (up > .3) jumps.push(`${up.toFixed(2)} s at ${g.car.s.toFixed(0)}`); up = 0; } wrong += g.hud.wrongWay ? 1 : 0; wide = m(wide, Math.abs(g.car.d)); top = m(top, g.car.speed * 3.6); hits += g.events.filter(e => (e.type === 'hit' || e.type === 'crunch') && (e.solid !== undefined || e.strength > .25)).length; /* the belly may touch the gravel after a jump */ }
  const r = g.hud.result; ok(`${s.id} ${id}: the computer gets there`, g.phase === 'finish' && !wrong && !hits && !r.penalties && !g.damage.state.dents.length && wide < 3 && r.time > 50 && r.time < 65, `${r?.time.toFixed(2)} s, top ${top.toFixed(0)} km/h, at most ${wide.toFixed(2)} m from the middle`); ok(`${s.id} ${id}: it flies`, jumps.length >= 1, jumps.join(', '));
  for (let k = 0; k < 60 * 14; k++) g.update(1 / 60); g.replay(); let n = 0; while (g.phase === 'replay' && n++ < 60 * 200) g.update(1 / 60); ok(`${s.id} ${id}: comes to rest, and the replay runs to its end`, g.phase === 'finish' && Math.abs(g.car.s) < L);
  if (s.back) continue; const notes = g.notes.map(q => q.text).join(' | '); if (id === 'varg') { console.log('notes:', notes); ok('the co-driver calls the jumps', /jump/.test(notes)); }
}
if (part('people')) for (const s of own) for (const id of CAR_IDS) {
  const T = R.on(s), car = onDry(CARS[id]), run = (name, seed) => playGame(T, new Plan(T, paceFor(car.p), T.course.finish + 74), STYLES.find(q => q.name === name), .5, seed, car).g, all = [['careful', 0], ['good', 1], ['gamepad', 0], ['full throttle', 0]].map(([n, seed]) => [n, run(n, seed)]);
  ok(`${s.id} ${id}: people arrive`, all.every(([n, g]) => g.phase === 'finish' && g.hud.result.time < (n === 'full throttle' ? 170 : 80) && (n === 'full throttle' || !g.hud.result.penalties)), all.map(([n, g]) => `${n} ${g.hud.result?.time.toFixed(1)} s`).join(', ')); if (id === 'car4') { const g = all[1][1], c = checkRun(T, g.hud.result.record); ok(`${s.id}: the server can check the run`, c.ok && c.result.time === g.hud.result.time); }
}
console.log(bad ? `\n${bad} wrong` : '\nall fine'); process.exit(bad ? 1 : 0);
