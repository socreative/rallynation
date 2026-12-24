/** Both roads from their end to their beginning (src/stages.ts, Track.turned): the same world, counted from the other side.   node test/back.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { CARS, CAR_IDS } from '../src/cars.ts';
import { STAGES, isStage, loadStageId, saveStageId, stageOf } from '../src/stages.ts';
import { Game } from '../src/game/game.ts';
import { checkRun } from '../src/game/check.ts';
import { fingerprint } from '../src/game/record.ts';
import { FINISH, START } from './physics.lib.ts';
import { menuOf, shotsOf } from '../src/game/cameras.ts';
import { centrePoint, Track } from '../src/world/track.ts';
import { RACE as RACES } from '../src/world/back.ts';
import { turnRace, turnOct } from '../src/render/props_back.ts';
import { addEntry, entries } from '../src/ui/results.ts';
import { DEFAULT_SETTINGS } from '../src/types.ts';

let bad = 0; const A = path.join(import.meta.dirname, '../public/assets'), ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, turn = a => a - 2 * Math.PI * Math.round(a / (2 * Math.PI));
const store = new Map(); Object.defineProperty(globalThis, 'localStorage', { value: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k) }, configurable: true });
const pack = async f => { const p = path.join(A, f); return parsePack(new Uint8Array(fs.readFileSync(p)), p); }, boards = [], first = [];

for (const road of ['trollvei', 'skye']) {
const dir = road === 'skye' ? 'skye/' : 'stage/', T = await Track.from(await pack(dir + 'track.pack'), await pack(dir + 'run.pack')); T.use(); const RACE = RACES[road], id = stageOf(road, true), before = JSON.stringify(T.solids.slice(RACE.from, RACE.to)), B = T.turned(), L = T.length; console.log(`\n${STAGES[id].name}`);
ok('the stage knows its road', B.roadId === road && B.back && STAGES[id].back && JSON.stringify(STAGES[id].files) === JSON.stringify(STAGES[stageOf(road, false)].files));

// ------------------------------------------------------------------ the road
{ let place = 0, round = 0, head = 0, slope = 0, bend = 0, high = 0; const a = centrePoint(), b = centrePoint(), w = { x: 0, y: 0, z: 0 }, q = { s: 0, d: 0 };
  for (let s = -40; s < L + 40; s += 3.7) for (const d of [-6, -1.3, 0, 2.1]) { B.toWorld(s, d, w); const o = T.toWorld(L - s, -d); place = Math.max(place, Math.hypot(w.x - o.x, w.y - o.y, w.z - o.z)); B.project(w.x, w.y, s + .4, q); round = Math.max(round, Math.abs(q.s - s) + Math.abs(q.d - d)); high = Math.max(high, Math.abs(B.height(s, d) - w.z)); }
  for (let s = 5; s < L - 5; s += 2.3) { B.sample(s, a); B.sample(s + .5, b); const e = Math.atan2(b.x - a.x, b.y - a.y); head = Math.max(head, Math.abs(turn(e - a.heading))); slope = Math.max(slope, Math.abs((b.z - a.z) / .5 - a.slope)); if (Math.abs(a.curvature) > .004) bend = Math.max(bend, turn(b.heading - a.heading) * a.curvature < 0 ? 1 : 0); }
  ok('the same places in the world', place < 1e-6 && round < 1e-3 && high < 1e-6, `${round.toExponential(1)} m there and back`); ok('it runs forwards: heading, slope and bends belong together', head < .02 && slope < .03 && !bend, `${head.toFixed(4)} rad, slope ${slope.toFixed(3)}`); ok('turned twice it is the first one', B.turned() === T && B.origin(10) === L - 10); }
{ const c = T.sample(500), o = B.sample(L - 500); ok('left and right change sides', o.edgeL === c.edgeR && o.lineD === -c.lineD && o.bank === -c.bank); }

// ------------------------------------------------------------------ what was put up for the race
{ const things = T.solids.slice(RACE.from, RACE.to).map(q => { const p = T.project(q.x, q.y); return `${q.type} ${p.s.toFixed(1)} ${p.d.toFixed(1)}`; }); if (road === 'trollvei') first.push(...things); ok('the same boards on both roads, at the same places', things.length === 17 && things.join() === first.join()); }
{ const q = { s: 0, d: 0 }; let off = 0, still = 0; for (let i = 0; i < T.solids.length; i++) { const a = T.solids[i], b = B.solids[i]; if (i < RACE.from || i >= RACE.to) { still = Math.max(still, Math.hypot(a.x - b.x, a.y - b.y)); continue; } const p = T.project(a.x, a.y); B.project(b.x, b.y, NaN, q); off = Math.max(off, Math.abs(p.s - q.s), Math.abs(p.d - q.d), Math.abs(a.top - T.height(p.s, p.d) - b.top + B.height(q.s, q.d))); if (B.solidsNear(b.x, b.y, .1).every(k => k.index !== i)) off = 99; }
  ok('boards and tape stand at the same s and d as before', off < .01, `${(off * 1000).toFixed(1)} mm`); ok('nothing else moves', still < 1e-3); ok('the first direction keeps its boards', JSON.stringify(T.solids.slice(RACE.from, RACE.to)) === before);
  const wide = [...B.solids.slice(RACE.from, RACE.to)].flatMap(b => B.solidsNear(b.x, b.y, .12).filter(k => k.index < RACE.from || k.index >= RACE.to).map(k => `${b.index} in ${k.type}`)); ok('no board stands in a tree or a pole', !wide.length, wide.join(', ')); }
{ const p = await pack(dir + 'props.pack'), [vb, wh, ib, pc] = [(await p.bytes('vb')).slice(), (await p.bytes('wh')).slice(), (await p.get('ib')).slice(), (await p.get('pieces')).slice()], nodes = structuredClone(p.meta.nodes), row = pc.length / p.shape('pieces')[0], was = { vb: vb.slice(), ib: ib.slice() }, sum = n => n.reduce((a, k) => a + k.draws.reduce((b, d) => b + d.count, 0), 0), all = sum(nodes);
  const pos = (n, v, i) => { const u = new DataView(v.buffer, v.byteOffset); return [0, 1, 2].map(k => n.lo[k] + n.size[k] * u.getUint16(i * 20 + 2 * k, true) / 65535); }, moved = turnRace(T, B.course, nodes, vb, wh, ib, pc, row), fresh = nodes.slice(p.meta.nodes.length), W = new DataView(wh.buffer, wh.byteOffset);
  let foot = 0, rows = 0; for (let i = 0; i < pc.length / row; i++) { const s = Math.round(pc[i * row + 3]); if (s < RACE.from || s >= RACE.to) continue; rows++; foot = Math.max(foot, Math.hypot(pc[i * row] - B.solids[s].x, pc[i * row + 1] - B.solids[s].y)); }
  let far = 0, low = 0, code = 0; for (const n of fresh) for (const d of n.draws) for (let k = d.first; k < d.first + d.count; k++) { const v = ib[k], [x, y, z] = pos(n, vb, v), q = T.project(x, y), h = T.height(q.s, q.d); far = Math.max(far, Math.abs(Math.abs(q.d) - 4.1)); low = Math.max(low, z - h, h - z - .4); code = Math.max(code, Math.abs(W.getUint16(v * 8, true) / 20 - q.s), Math.abs(W.getInt16(v * 8 + 2, true) / 200 - q.d)); }
  ok('the picture of them goes along', rows === RACE.to - RACE.from && moved > 500 && sum(nodes) === all && foot < .05, `${moved} triangles in ${fresh.length} stretches, ${(foot * 1000).toFixed(0)} mm beside their solids`); ok('they stand on the ground beside the road, and their light is looked up there', far < 1.6 && low < 2 && code < .5, `${far.toFixed(2)} ${low.toFixed(2)} ${code.toFixed(2)}`);
  // edges keep their length: nothing is torn or mirrored
  { let worst = 0; for (const n of fresh) for (const d of n.draws) { if (d.kind === 'tape') continue; const home = p.meta.nodes.find(q => q.name + ' race' === n.name); for (let k = d.first; k < d.first + d.count; k += 3) { const a = [0, 1, 2].map(j => pos(n, vb, ib[k + j])), b = [0, 1, 2].map(j => pos(home, was.vb, ib[k + j])), vol = q => (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]); worst = Math.max(worst, Math.abs(Math.hypot(...a[0].map((x, i) => x - a[1][i])) - Math.hypot(...b[0].map((x, i) => x - b[1][i]))), Math.abs(vol(a) - vol(b))); } } ok('nothing is bent or mirrored', worst < .004, `${(worst * 1000).toFixed(2)} mm`); }
  { let e = 0; const dec = (x, y) => { let z = 1 - Math.abs(x) - Math.abs(y); const t = Math.max(-z, 0); x += x >= 0 ? -t : t; y += y >= 0 ? -t : t; const l = Math.hypot(x, y, z); return [x / l, y / l, z / l]; }; for (let i = 0; i < 500; i++) { const x = Math.sin(i * 7.1) * .99, y = Math.cos(i * 3.3) * .99, a = i * .1, m = { sin: Math.sin(a), cos: Math.cos(a) }, n = dec(x, y), q = dec(...turnOct(x, y, m)); e = Math.max(e, Math.hypot(n[0] * m.cos + n[1] * m.sin - q[0], n[1] * m.cos - n[0] * m.sin - q[1], n[2] - q[2])); } ok('normals turn with them', e < 1e-6, e.toExponential(1)); } }

// ------------------------------------------------------------------ cameras, menu, memory
{ const S = shotsOf(B); ok('cameras follow one another without a gap', S.every((q, i) => !i || q.from === S[i - 1].to) && S[0].from < 0 && S.at(-1).to > FINISH && S.every(q => q.kind !== 'stand' || (q.s > 0 && q.s < L)), S.map(q => `${q.name} ${q.from}`).join(', ')); ok('the cameras of the first direction stay', shotsOf(T).length === 18 && shotsOf(T) !== S); const M = menuOf(B), c = B.sample(M.s); ok('the car behind the menu stands on the road, away from the boards', Math.abs(M.d) < 1 && B.solidsNear(c.x, c.y, 7).every(q => q.index < RACE.from || q.index >= RACE.to)); }

// ------------------------------------------------------------------ driving
boards.push(...CAR_IDS.flatMap(id => [fingerprint(T, CARS[id].p), fingerprint(B, CARS[id].p)]));
for (const id of CAR_IDS) {
  const g = new Game(B, null, { ...DEFAULT_SETTINGS }, CARS[id]); g.counts = false; g.demo(); let t = 0, air = 0, worst = 0, wrong = 0, wide = 0, hits = 0, where = 0, up = 0; ok(`${id}: the menu and the start line`, Math.abs(g.car.s - START) < .5 && Math.abs(turn(g.car.yaw - B.sample(START).heading)) < .05);
  while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; up = g.car.wheels.every(w => !w.contact) ? up + 1 / 60 : 0; if (up > worst) { worst = up; where = g.car.s; } wrong += g.hud.wrongWay ? 1 : 0; wide = Math.max(wide, Math.abs(g.car.d)); hits += g.events.filter(e => e.type === 'hit' || e.type === 'crunch').length; }
  const r = g.hud.result; ok(`${id}: the computer drives it to the finish`, g.phase === 'finish' && !wrong && wide < 3.5 && !hits && !r.penalties && r.time > 45 && r.time < 90, `${r?.time.toFixed(2)} s, ${r?.splits.map(q => q.toFixed(1)).join(' ')}, at most ${wide.toFixed(2)} m from the middle, ${worst.toFixed(2)} s in the air at ${where.toFixed(0)}`);
  for (let k = 0; k < 60 * 14; k++) g.update(1 / 60); ok(`${id}: comes to rest on the road behind it`, Math.abs(g.car.speed) < 1 && g.car.s < L && Math.abs(g.car.d) < 3, g.car.s.toFixed(0)); g.replay(); let n = 0; while (g.phase === 'replay' && n++ < 60 * 200) g.update(1 / 60); ok(`${id}: the replay runs to its end`, g.phase === 'finish');
}
{ const g = new Game(B, null, { ...DEFAULT_SETTINGS }); g.counts = false; g.start(); const I = g.input.drive; g.input.poll = () => { I.throttle = 1; const c = g.car, p = B.sample(Math.min(c.s + 12, L)), a = turn(Math.atan2(p.x - c.x, p.y - c.y) - c.yaw); I.steer = a > .03 ? 1 : a < -.03 ? -1 : 0; I.throttle = c.speed < 14 ? 1 : 0; }; let t = 0; while (g.phase !== 'finish' && t < 240) { g.update(1 / 60); t += 1 / 60; } const r = g.hud.result, c = r?.record && checkRun(T, r.record); ok('a run is driven again by whoever only has the first direction', c?.ok && Math.abs(c.result.time - r.time) < 1e-9 && c.game.stage === id, `${r?.time.toFixed(2)} s, +${r?.penalties}`); }
{ const g = new Game(B, null, { ...DEFAULT_SETTINGS }); console.log('notes:', g.notes.map(n => `${n.s0.toFixed(0)} ${n.text}`).join(' | ')); ok('the co-driver has something to say', g.notes.length > 8 && g.notes.every(n => n.s0 < L)); g.demo(300); ok('weather of the place, not of the number', g.weather.sun > .5 && g.weather.rain < .1 && g.weather.sunElevation < .15, `${g.weather.sun} ${g.weather.rain}`); }
}

// ------------------------------------------------------------------ memory, tables
console.log('');
ok('the browser remembers the stage', loadStageId() === 'trollvei' && saveStageId('back') && loadStageId() === 'back' && !isStage('constructor') && Object.keys(STAGES).every(k => STAGES[k].id === k));
{ const e = t => ({ time: t, splits: [], penalties: 0, topSpeed: 30, gearbox: 'auto', date: 1 }); addEntry(e(70)); addEntry(e(60), 'varg', 'back'); addEntry(e(50), 'car2', 'back'); ok('best times of their own', entries()[0].time === 70 && entries('varg', 'back')[0].time === 60 && entries('car2', 'back')[0].time === 50 && entries('car2').length === 0); }
ok('a table for every car, road and direction, the old ones stay', new Set(boards).size === 4 * CAR_IDS.length && [28227, 18184, 2012, 43917, 1312, 30681, 20598, 2636].every(n => boards.includes(n)), boards.join(' '));
console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
