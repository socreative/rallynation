/** The long road of Skye (pipeline/skye/roads/quiraing.py) and the stages that are cut out of it (src/world/course.ts): everything beyond the 1638 m at which a 16 bit number with a sign would end, boards and lines of every stretch, both directions.
 *   node test/sections.test.ts [road | drive]   no word = both, the second half takes most of the time */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { CARS, CAR_IDS } from '../src/cars.ts';
import { GROUPS, metres, placeOf, PLACES, ROADS, STAGES, stagesIn } from '../src/stages.ts';
import { Game } from '../src/game/game.ts';
import { checkRun } from '../src/game/check.ts';
import { fingerprint } from '../src/game/record.ts';
import { looksOf, newWeather, paceNotes, weatherAt } from '../src/game/stage.ts';
import { menuOf, shotsOf, stopOf } from '../src/game/cameras.ts';
import { turnRace } from '../src/render/props_back.ts';
import { RACE } from '../src/world/back.ts';
import { LEAD, ROOM, wayOf } from '../src/world/course.ts';
import { finishRow, foldS, LENGTH, PLANES } from '../src/world/ends.ts';
import { Track } from '../src/world/track.ts';
import { DEFAULT_SETTINGS } from '../src/types.ts';
import { loadTrack } from './physics.lib.ts';

let bad = 0; const ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, turn = a => a - 2 * Math.PI * Math.round(a / (2 * Math.PI)), A = path.join(import.meta.dirname, '../public/assets'), m = Math.max, only = process.argv[2];
const pack = async f => { const p = path.join(A, f); return parsePack(new Uint8Array(fs.readFileSync(p)), p); };
const O = await loadTrack(), oldEnd = PLANES[2].x, T = await Track.from(await pack('quiraing/track.pack'), await pack('quiraing/run.pack')), L = T.length, own = Object.values(STAGES).filter(q => q.road === 'quiraing');

if (only !== 'drive') {
// ------------------------------------------------------------------ the list
{ const all = GROUPS.flatMap(q => q.stages); ok('every stage stands on one page of the menu, and never more than eight on one', all.length === Object.keys(STAGES).length && new Set(all).size === all.length && GROUPS.every(q => q.stages.length <= 8), GROUPS.map(q => `${q.name} ${q.stages.length}`).join(', ')); }
{ const all = Object.values(STAGES); ok('every stage has a number, a name and a place of its own', new Set(all.map(q => q.number)).size === all.length && new Set(all.map(q => q.name)).size === all.length && Object.values(PLACES).flatMap(q => stagesIn(q.id)).length === all.length && all.every(q => stagesIn(placeOf(q).id).includes(q)));
  ok('lengths for the menu', metres(STAGES.trollvei) === 1490 && metres(STAGES.quiraing) === 3094 && metres(STAGES.staffin) === 1526 && metres(STAGES.staffinback) === 1526, own.map(q => `${q.name} ${metres(q)}`).join(', ')); ok('the road is as long as the list says', L === ROADS.quiraing.length && T.roadId === 'quiraing' && LENGTH === L);
  ok('times of the table of the world fit', own.every(q => metres(q) >= 1490)); }
{ const F = STAGES.quiraing.files, gone = Object.values(F).filter(f => !fs.existsSync(path.join(A, f))); ok('every file is there, none is forgotten', !gone.length && fs.readdirSync(path.join(A, 'quiraing')).filter(f => !f.startsWith('.')).every(f => Object.values(F).includes('quiraing/' + f)), gone.join(' ')); }

// ------------------------------------------------------------------ the road beyond 1638 m
{ const q = { s: 0, d: 0 }, w = { x: 0, y: 0, z: 0 }; let round = 0; for (let s = -200; s < L + 200; s += 1.9) for (const d of [-9, -2.4, 0, 3, 11]) { T.toWorld(s, d, w); T.project(w.x, w.y, NaN, q); round = m(round, Math.abs(q.s - s) + Math.abs(q.d - d)); } ok('every place is found again', round < 5e-3, `${(round * 1000).toFixed(2)} mm`); let step = 0; for (const s0 of [0, L]) for (let d = -30; d <= 30; d += .37) step = m(step, Math.abs(T.height(s0 - 1e-3, d) - T.height(s0 + 1e-3, d))); ok('no step at the seams', step < 1e-3); }
{ const o = { s: 0, d: 0 }; let on = 0, sunk = 0, late = 0; for (const q of T.solids) { T.project(q.x, q.y, NaN, o); const c = T.sample(o.s); if (Math.abs(o.d) - q.r < (o.d < 0 ? c.edgeL : c.edgeR) + .25) on++; if (Math.abs(o.d) < 20 && q.top < T.height(o.s, o.d) - .05) sunk++; if (o.s > 1640) late++; } ok('nothing solid on the road or under the ground, also in the second half', !on && !sunk && late > 200, `${on} ${sunk} of ${T.solids.length}, ${late} beyond 1640 m`); }
{ const p = await pack('quiraing/scatter.pack'), sd = new Uint16Array((await p.bytes('sd')).slice().buffer), d = new Int16Array(sd.buffer), inst = new Float32Array((await p.bytes('inst')).slice().buffer), q = { s: 0, d: 0 }; let far = 0, beyond = 0, n = 0; for (let i = 0; i < sd.length / 2; i += 97) { const s = sd[2 * i] / 20, x = inst[4 * i], y = inst[4 * i + 1]; T.project(x, y, NaN, q); if (q.s < 2 || q.s > L - 2 || Math.abs(d[2 * i + 1] / 200) > 20) continue; n++; if (s > 1640) beyond++; far = m(far, Math.abs(q.s - s)); } ok('plants carry the place where they stand', far < 1.5 && beyond > n * .4, `${beyond} of ${n} beyond 1640 m, ${far.toFixed(2)} m`);
  ok('in cells of 10 m along the whole road', p.meta.classes.every(c => c.cell.length === Math.round(L / 10) + 2 * -p.meta.firstCell + 1 || Math.abs(c.cell.length - (L / 10 - 2 * p.meta.firstCell)) < 3)); }
{ const p = await pack('quiraing/land.pack'), c = await p.get('chunks'), row = p.shape('chunks')[1]; let long = 0, late = 0; const n = c.length / row, at = row - 4; for (let i = 0; i < n; i++) { const a = c[i * row + at], b = c[i * row + at + 1]; if (a > 1640) late++; long = m(long, b - a); } ok('the land comes in short pieces to its end', long < 220 && late > n * .4, `${n} pieces, longest ${long.toFixed(0)} m, ${late} beyond 1640 m`); }
{ const p = await pack('quiraing/light.pack'), e = await pack('quiraing/evening.pack'), g = p.meta.amb, k = e.meta; ok('light from the first metre to the last', (g.S - 1) * g.ds === L && k.amb.s0 + (k.amb.S - 1) * k.amb.ds === L && k.ground.s0 === L - 508 && p.meta.ground.strips * 508 >= L && k.ground.strips === p.meta.ground.strips + 1 && Math.abs(p.meta.params[0] - 1 / (g.S * g.ds)) < 1e-12, `${g.S} places ${g.ds} m apart`); ok('the second sun comes when its light is there', k.amb.s0 - 160 * k.amb.ds < 1690); }
{ const w = newWeather(); let wrong = 0, change = 0; for (let s = 0; s <= L; s++) { weatherAt(s, w, 'quiraing'); if (Math.abs(s - 1690) < 30 && w.sun > 0) change++; if (!(w.sun >= 0 && w.sun <= 1 && w.rain >= 0 && w.rain <= 1)) wrong++; } ok('the suns change behind clouds', !wrong && !change); let looks = 0; for (const q of Object.values(ROADS)) for (const l of looksOf(q.id)) for (let s = 0; s < q.length; s += 9) { weatherAt(s, w, q.id, l); if (![w.sun, w.rain, w.fog, w.sky, w.sunAzimuth, w.sunElevation].every(Number.isFinite) || w.sun < 0 || w.sun > 1 || w.rain < 0 || w.rain > 1) looks++; } ok('every look of every road gives numbers', !looks); weatherAt(100, w, 'quiraing', 'dusk'); ok('an evening from the start', w.sunAzimuth < -1.1); }

// ------------------------------------------------------------------ boards and tape of every stretch
const R = RACE.quiraing, kinds = B => B.solids.slice(R.from, R.to).map(q => { const p = B.project(q.x, q.y); return `${q.type} ${(p.s - B.course.from).toFixed(1)} ${p.d.toFixed(1)}`; }), first = kinds(T);
ok('the boards are found in the list of solids', R.to - R.from === 17 && T.solids.slice(R.from, R.to).every(q => q.type === 'sign' || q.type === 'tape') && T.solids[R.from - 1].type !== 'sign', `${R.from} ${R.to}`);
for (const S of own) {
  const B = T.on(S), C = B.course, Q = kinds(B), near = q => Number(q.split(' ')[1]), want = first.map(q => near(q) > 800 ? near(q) - L + (C.to - C.from) : near(q));
  ok(`${S.name}: boards and tape at the lines`, Q.every((q, i) => Math.abs(near(q) - want[i]) < .15 && q.split(' ')[2] === first[i].split(' ')[2]) && C.start === C.from + LEAD && C.finish === C.to - ROOM, Q.filter(q => q.startsWith('sign')).map(near).join(' '));
  const wide = B.solids.slice(R.from, R.to).flatMap(b => B.solidsNear(b.x, b.y, .12).filter(k => k.index < R.from || k.index >= R.to).map(k => `${b.index} in ${k.type}`)); ok(`${S.name}: no board stands in a post`, !wide.length, wide.join(', '));
  const V = shotsOf(B); ok(`${S.name}: cameras without a gap`, V.every((q, i) => (!i || q.from === V[i - 1].to) && q.to > q.from) && V[0].from < C.from && V.at(-1).to > C.finish && V.length > 9 && stopOf(C).s <= C.to && V.every(q => q.kind !== 'stand' || (q.s > C.from - 1 && q.s < C.to + 1)), V.map(q => `${q.name} ${Math.max(q.from, 0).toFixed(0)}`).join(', '));
  const N = paceNotes(B); ok(`${S.name}: notes`, N.length > 6, N.map(q => `${q.s0.toFixed(0)} ${q.text}`).join(' | '));
}
{ const M = menuOf(T); ok('a place for the menu in the sun', weatherAt(M.s, newWeather(), 'quiraing') === undefined && M.s > 100); }
{ const p = await pack('quiraing/props.pack'); for (const S of [STAGES.staffin, STAGES.flodigarry, STAGES.quiraingback]) { const [vb, wh, ib, pc] = [(await p.bytes('vb')).slice(), (await p.bytes('wh')).slice(), (await p.get('ib')).slice(), (await p.get('pieces')).slice()], nodes = structuredClone(p.meta.nodes), row = pc.length / p.shape('pieces')[0], B = T.on(S), was = nodes.length, moved = turnRace(T, B.course, nodes, vb, wh, ib, pc, row), fresh = nodes.slice(was), W = new DataView(wh.buffer, wh.byteOffset), u = new DataView(vb.buffer, vb.byteOffset); let far = 0, code = 0, foot = 0;
  for (const n of fresh) for (const d of n.draws) for (let k = d.first; k < d.first + d.count; k += 5) { const v = ib[k], [x, y] = [0, 1].map(j => n.lo[j] + n.size[j] * u.getUint16(v * 20 + 2 * j, true) / 65535), q = T.project(x, y); far = m(far, Math.abs(Math.abs(q.d) - 4.1)); code = m(code, Math.abs(W.getUint16(v * 8, true) / 20 - foldS(q.s))); } for (let i = 0; i < pc.length / row; i++) { const s = Math.round(pc[i * row + 3]); if (s >= R.from && s < R.to) foot = m(foot, Math.hypot(pc[i * row] - B.solids[s].x, pc[i * row + 1] - B.solids[s].y)); }
  ok(`${S.name}: the picture of the boards goes along`, moved > 500 && far < 1.7 && code < .5 && foot < .05, `${moved} triangles, ${far.toFixed(2)} m, light ${code.toFixed(2)} m, foot ${(foot * 1000).toFixed(0)} mm`); } }
{ const all = [O, T].flatMap(r => { r.use(); return Object.values(STAGES).filter(q => q.road === r.roadId).flatMap(q => CAR_IDS.map(id => fingerprint(r.on(q), CARS[id].p))); }); T.use(); ok('a table for every stage and car', new Set(all).size === all.length && all[0] === 28227, all.join(' ')); O.use(); ok('the finish goes with the road in use', PLANES[2].x === oldEnd && LENGTH === 1604); T.use(); ok('and back', LENGTH === L && finishRow()[0] === PLANES[2].x); }
}

// ------------------------------------------------------------------ driving
if (only !== 'road') for (const S of own) {
  const B = T.on(S), C = B.course, long = wayOf(C) / 1490; for (const id of CAR_IDS) {
    const g = new Game(B, null, { ...DEFAULT_SETTINGS }, CARS[id]); g.counts = false; g.demo(); let t = 0, up = 0, air = 0, where = 0, wide = 0, hits = 0, wrong = 0; const at = Math.abs(g.car.s - C.start) < .5 && Math.abs(turn(g.car.yaw - B.sample(C.start).heading)) < .05;
    while (g.phase !== 'finish' && t < 260) { g.update(1 / 60); t += 1 / 60; up = g.car.wheels.every(w => !w.contact) ? up + 1 / 60 : 0; if (up > air) { air = up; where = g.car.s; } wrong += g.hud.wrongWay ? 1 : 0; wide = m(wide, Math.abs(g.car.d)); hits += g.events.filter(e => e.type === 'hit' || e.type === 'crunch').length; }
    const r = g.hud.result; ok(`${S.name}, ${id}: from line to line without a scratch`, g.stage === S.id && at && g.phase === 'finish' && !wrong && wide < 3.6 && !hits && !r.penalties && r.splits.length === 3 && r.time > 44 * long && r.time < 75 * long, `${r?.time.toFixed(2)} s, ${r?.splits.map(q => q.toFixed(1)).join(' ')}, at most ${wide.toFixed(2)} m from the middle, ${air.toFixed(2)} s in the air at ${where.toFixed(0)}, ${hits} hits`);
    for (let k = 0; k < 60 * 14; k++) g.update(1 / 60); const rest = Math.abs(g.car.speed) < 1 && g.car.s < C.to && Math.abs(g.car.d) < 3, s = g.car.s; if (id === 'varg') { g.replay(); let n = 0; while (g.phase === 'replay' && n++ < 60 * 260) g.update(1 / 60); } ok(`${S.name}, ${id}: stops before the end${id === 'varg' ? ', the replay runs through' : ''}`, rest && g.phase === 'finish', (C.to - s).toFixed(0) + ' m left');
  }
  const g = new Game(B, null, { ...DEFAULT_SETTINGS }); g.counts = false; g.start(); const I = g.input.drive; g.input.poll = () => { const c = g.car, p = B.sample(Math.min(c.s + 12, L)), a = turn(Math.atan2(p.x - c.x, p.y - c.y) - c.yaw); I.steer = a > .03 ? 1 : a < -.03 ? -1 : 0; I.throttle = c.speed < 13 ? 1 : 0; I.brake = c.speed > 15 ? .4 : 0; }; let t = 0; while (g.phase !== 'finish' && t < 400) { g.update(1 / 60); t += 1 / 60; }
  const r = g.hud.result, c = r?.record && checkRun(T, r.record); ok(`${S.name}: a recorded run counts and is told apart`, !!c?.ok && c.game.stage === S.id && c.result.time === r.time, r ? r.time.toFixed(2) : `stuck at ${g.car.s.toFixed(0)}`);
}
console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
