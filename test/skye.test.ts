/** The road of Skye (pipeline/skye, src/stages.ts): its own land, its own finish, the same rules.   node test/skye.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { CARS, CAR_IDS } from '../src/cars.ts';
import { STAGES } from '../src/stages.ts';
import { Game } from '../src/game/game.ts';
import { fingerprint } from '../src/game/record.ts';
import { weatherAt, newWeather } from '../src/game/stage.ts'; import { FINISH, START } from './physics.lib.ts';
import { menuOf, shotsOf } from '../src/game/cameras.ts';
import { centrePoint, Track } from '../src/world/track.ts';
import { endAt, finishRow, foldS, LENGTH, PLANES, reflect } from '../src/world/ends.ts';
import { DEFAULT_SETTINGS } from '../src/types.ts';
import { loadTrack } from './physics.lib.ts';

let bad = 0; const ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, turn = a => a - 2 * Math.PI * Math.round(a / (2 * Math.PI)), A = path.join(import.meta.dirname, '../public/assets'), m = Math.max;
const pack = async f => { const p = path.join(A, f); return parsePack(new Uint8Array(fs.readFileSync(p)), p); };

// ------------------------------------------------------------------ files and the finish
{ const F = STAGES.skye.files, gone = Object.values(F).filter(f => !fs.existsSync(path.join(A, f))), extra = Object.keys(F).filter(f => !fs.existsSync(path.join(A, f))); ok('every file of the stage is there', !gone.length, gone.join(' ')); ok('all but the hills take the place of one of Trollvei', extra.every(f => /^stage\/hills/.test(f)), extra.join(' ')); ok('no file is forgotten', fs.readdirSync(path.join(A, 'skye')).filter(f => !f.startsWith('.')).every(f => Object.values(F).includes('skye/' + f))); }
const O = await loadTrack(), old = { ...PLANES[2] }, four = CAR_IDS.flatMap(id => [fingerprint(O, CARS[id].p), fingerprint(O.turned(), CARS[id].p)]);
const T = await Track.from(await pack('skye/track.pack'), await pack('skye/run.pack')), L = T.length, q2 = PLANES[2], b = T.sample(L), a0 = T.sample(0);
ok('the road knows its name and has the length of the other', T.roadId === 'skye' && O.roadId === 'trollvei' && L === LENGTH); ok('the finish has moved', Math.hypot(q2.x - old.x, q2.y - old.y) > 50);
ok('the mirrors stand across the road', m(Math.abs(a0.x), Math.abs(a0.y), Math.abs(a0.heading), Math.abs(b.x - q2.x), Math.abs(b.y - q2.y), Math.abs(Math.sin(b.heading) - q2.tx), Math.abs(Math.cos(b.heading) - q2.ty)) < 5e-5, `${q2.x.toFixed(1)} ${q2.y.toFixed(1)}`);
ok('the shaders get the same numbers', finishRow().join() === [q2.x, q2.y, q2.tx, q2.ty].join());
// both roads are there for a moment when the player looks at another stage: the finish goes with the one that is in use, and the first road is what it was
{ const at = { ...PLANES[2] }; O.use(); ok('one road after the other', PLANES[2].x === old.x && PLANES[2].tx === old.tx && Track.last === O && fingerprint(new Proxy(O, {}), CARS.varg.p) === four[0]); T.use(); ok('and back', PLANES[2].x === at.x && Track.last === T); }

// ------------------------------------------------------------------ the road and what stands beside it
{ let round = 0, step = 0, place = 0; const q = { s: 0, d: 0 }, w = { x: 0, y: 0, z: 0 }; for (let s = -280; s < L + 280; s += 1.7) for (const d of [-11, -3, 0, 2.4, 9]) { T.toWorld(s, d, w); T.project(w.x, w.y, NaN, q); round = m(round, Math.abs(q.s - s) + Math.abs(q.d - d)); const o = T.toWorld(foldS(s), d), r = reflect(endAt(w.x, w.y), { x: w.x, y: w.y }); place = m(place, Math.hypot(r.x - o.x, r.y - o.y)); }
  for (const s0 of [0, L]) for (let d = -30; d <= 30; d += .37) step = m(step, Math.abs(T.height(s0 - 1e-3, d) - T.height(s0 + 1e-3, d))); ok('every place is found again, also behind the ends', round < 5e-3 && place < 1e-3, `${(round * 1000).toFixed(2)} mm`); ok('no step at the seams', step < 1e-3); }
{ const o = { s: 0, d: 0 }; let on = 0, sunk = 0; for (const q of T.solids) { T.project(q.x, q.y, NaN, o); const c = T.sample(o.s); if (Math.abs(o.d) - q.r < (o.d < 0 ? c.edgeL : c.edgeR) + .25) on++; if (Math.abs(o.d) < 20 && q.top < T.height(o.s, o.d) - .05) sunk++; } ok('nothing solid on the road or under the ground', !on && !sunk, `${on} ${sunk} of ${T.solids.length}`); }
{ const p = await pack('skye/hills.pack'), M = p.meta, v = await p.get('vb'), P = []; for (let s = -300; s <= L + 300; s += 4) P.push(T.toWorld(s, 0)); let near = 1e9, high = 0, out = 0; for (let i = 0; i < v.length; i += 4) { const x = M.lo[0] + v[i] * M.cell, y = M.lo[1] + v[i + 1] * M.cell; high = m(high, v[i + 2] * M.unit + M.low); if (x < -1200 || x > 500 || y < -500 || y > 1600) continue; let d = 1e9, at = 0; P.forEach((c, k) => { const e = (c.x - x) ** 2 + (c.y - y) ** 2; if (e < d) { d = e; at = k; } }); if (at > 5 && at < P.length - 6) near = Math.min(near, Math.sqrt(d)); }
  ok('the hills begin where the land beside the road ends', near > 112 && near < 135, `${near.toFixed(0)} m from the road`); ok('and there are mountains', high > 700 && high < 1100, `${high.toFixed(0)} m`); }

// ------------------------------------------------------------------ cameras, weather, tables
{ const S = shotsOf(T); ok('cameras follow one another without a gap', S.every((q, i) => !i || q.from === S[i - 1].to) && S[0].from < 0 && S.at(-1).to > FINISH && S.every(q => q.kind !== 'stand' || (q.s > 0 && q.s < L))); const M = menuOf(T); ok('the menu has a place of its own, in the sun', M.s !== menuOf(O).s && weatherAt(M.s, newWeather(), 'skye') === undefined); }
{ const w = newWeather(); let both = 0, second = 0; for (let s = 0; s < L; s++) { weatherAt(s, w, 'skye'); const x = Math.sin(w.sunAzimuth) * Math.cos(w.sunElevation); if (s <= 850 ? x < -.8 : x > -.8) both++; if (Math.abs(s - 850) < 30 && w.sun > 0) second++; } ok('the second sun is the evening and only that; they change behind clouds', !both && !second); weatherAt(560, w); ok('the weather of Trollvei stays', w.sun === 1 && Math.abs(w.sunAzimuth + 41 * Math.PI / 180) < 1e-9); }
{ const own = CAR_IDS.map(id => fingerprint(T, CARS[id].p)); ok('tables of their own', new Set([...four, ...own]).size === 3 * CAR_IDS.length && four[0] === 28227, own.join(' ')); }

// ------------------------------------------------------------------ driving
for (const id of CAR_IDS) {
  const g = new Game(T, null, { ...DEFAULT_SETTINGS }, CARS[id]); g.counts = false; ok(`${id}: the game knows the stage`, g.stage === 'skye'); g.demo(); let t = 0, air = 0, up = 0, where = 0, wide = 0, hits = 0, wrong = 0; ok(`${id}: the start line`, Math.abs(g.car.s - START) < .5 && Math.abs(turn(g.car.yaw - T.sample(START).heading)) < .05);
  while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; up = g.car.wheels.every(w => !w.contact) ? up + 1 / 60 : 0; if (up > air) { air = up; where = g.car.s; } wrong += g.hud.wrongWay ? 1 : 0; wide = m(wide, Math.abs(g.car.d)); hits += g.events.filter(e => e.type === 'hit' || e.type === 'crunch').length; }
  const r = g.hud.result; ok(`${id}: the computer drives it to the finish`, g.phase === 'finish' && !wrong && wide < 3.5 && !hits && !r.penalties && r.time > 45 && r.time < 90, `${r?.time.toFixed(2)} s, ${r?.splits.map(q => q.toFixed(1)).join(' ')}, at most ${wide.toFixed(2)} m from the middle, ${air.toFixed(2)} s in the air at ${where.toFixed(0)}`);
  for (let k = 0; k < 60 * 14; k++) g.update(1 / 60); ok(`${id}: comes to rest on the road behind it`, Math.abs(g.car.speed) < 1 && g.car.s < L && Math.abs(g.car.d) < 3, g.car.s.toFixed(0)); g.replay(); let n = 0; while (g.phase === 'replay' && n++ < 60 * 200) g.update(1 / 60); ok(`${id}: the replay runs to its end`, g.phase === 'finish');
}
{ const g = new Game(T, null, { ...DEFAULT_SETTINGS }); console.log('notes:', g.notes.map(n => `${n.s0.toFixed(0)} ${n.text}`).join(' | ')); ok('the co-driver reads the bends', g.notes.filter(n => n.grade).length >= 9 && g.notes.some(n => /hairpin left/.test(n.text)) && g.notes.some(n => /jump/.test(n.text) && Math.abs(n.s0 - 884) < 2)); }
console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
