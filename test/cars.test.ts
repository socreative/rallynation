/** The choice of cars: every car has its own numbers, its own table and its own memory, and the server knows which one was driven.   node test/cars.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { CARS, CAR_IDS, isCar, loadCarId, saveCarId } from '../src/cars.ts';
import { Car, newControls } from '../src/physics/car.ts';
import { Driver, newInput } from '../src/physics/driver.ts';
import { Game } from '../src/game/game.ts';
import { checkRun } from '../src/game/check.ts';
import { carOf, fingerprint } from '../src/game/record.ts';
import { checkPost, cut } from '../src/net/rules.ts';
import { boardOf } from '../src/net/scores.ts';
import { addEntry, entries } from '../src/ui/results.ts';
import { onRequest } from '../functions/api/scores.ts';
import { openDatabase } from '../tools/scores_server.ts';
import { Engine } from '../src/audio/engine.ts';
import { BLOCK, FRAME, Sampler, SR } from '../src/audio/dsp.ts';
import { Kit } from '../src/audio/kit.ts';
import { parsePack } from '../src/core/pack.ts';
import { loadTrack, plane } from './physics.lib.ts';
import { STYLES, planFor } from './physics.drivers.ts';
import { playGame } from './physics.replay.ts';

const AUTHOR = { car2: 'Swiss_Fox', car3: 'TheTallOne', car4: 'Mac CGI', car5: 'la_freizz' }; let bad = 0; const ok = (what: string, good: boolean, more: unknown = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, root = path.join(import.meta.dirname, '..');
const store = new Map(); Object.defineProperty(globalThis, 'localStorage', { value: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k) }, configurable: true });
const track = await loadTrack(), plan = planFor(track), M = { analogSteer: false, analogPedals: false, help: .5, gearbox: 'auto' };

// ------------------------------------------------------------------ the list
ok('the first car is what it always was', fingerprint(track, CARS.varg.p) === 28227 && fingerprint(track) === 28227, fingerprint(track));
const boards = CAR_IDS.map(id => fingerprint(track, CARS[id].p)); ok('every car has a table of its own', new Set(boards).size === boards.length, boards); ok('a number leads back to its car', CAR_IDS.every((id, i) => carOf(track, boards[i])?.id === id) && carOf(track, boards.reduce((a, b) => a + b, 1) % 65536) === null);
ok('the browser remembers the car', loadCarId() === 'varg' && saveCarId('car2') && loadCarId() === 'car2'); store.set('trollvei84.car', 'toString'); ok('nonsense in the store is no car', loadCarId() === 'varg' && !isCar('constructor'));
for (const id of CAR_IDS) { const { order, trim } = CARS[id].beat; ok(`${id}: every cylinder fires once`, trim.length === order.length && [...order].sort((a, b) => a - b).every((c, i) => c === i)); }

// ------------------------------------------------------------------ on a flat place
for (const id of CAR_IDS) {
  const p = CARS[id].p; { const c = new Car(plane(), p), d = new Driver(c), i = newInput(); c.place(0, 0); let v = 0; for (let k = 0; k < 480 * 2; k++) { c.step(d.step(i, M)); v = Math.max(v, Math.abs(c.speed)); } ok(`${id}: stands still by itself`, Math.abs(c.speed) < .3 && c.R[8] > .99, v.toFixed(2)); }
  { const c = new Car(plane(), p), d = new Driver(c), i = newInput(); c.place(0, 0); i.throttle = 1; let t = 0, top = 0; for (let k = 0; k < 480 * 30; k++) { c.step(d.step(i, M)); if (!t && c.speed > 27.78) t = k / 480; top = Math.max(top, c.speed); } ok(`${id}: 0 – 100 km/h, and slower than the server believes`, t > 3 && t < (p.frontShare % 1 ? 5 : 6.5) && top < 43, `${t.toFixed(2)} s, top ${top.toFixed(1)} m/s`); }
  { const c = new Car(plane(), p), d = new Driver(c), i = newInput(); c.place(0, 0, 0, 27.78); i.brake = 1; const s = c.s; while (c.speed > .3) c.step(d.step(i, M)); ok(`${id}: 100 – 0 km/h`, c.s - s > 34 && c.s - s < 48, `${(c.s - s).toFixed(1)} m`); }
  { const c = new Car(plane(), p), o = newControls(), w = []; c.place(0, 0, 0, 25); for (let k = 0; k < 480 * 4; k++) { o.steer = k < 100 ? .04 : 0; c.step(o); if (k > 480 * 3) w.push(Math.abs(c.rot[2])); } ok(`${id}: a touch of the steering dies away`, Math.max(...w) < .01, Math.max(...w).toExponential(1)); }
}

// ------------------------------------------------------------------ the stage: people arrive, the run can be checked, the memories are apart
store.clear(); const by = {}; for (const id of CAR_IDS) {
  const S = n => STYLES.find(q => q.name === n), g = playGame(track, plan, S('good'), .5, 1, CARS[id]).g, r = by[id] = g.hud.result, c = checkRun(track, r.record); ok(`${id}: a good driver arrives, driven again to the last digit`, r.best && c.ok && c.game.spec.id === id && c.result.time === r.time && boardOf(r.record) === fingerprint(track, CARS[id].p), r.time.toFixed(3));
  if (id !== 'varg') for (const [name, seeds] of [['careful', [0]], ['clumsy', [0, 1, 2]], ['full throttle', [0, 1]]]) for (const seed of seeds) { const q = playGame(track, plan, S(name), .5, seed, CARS[id]).g; ok(`${id}: ${name} ${seed} arrives`, q.phase === 'finish' && q.hud.result.time < 150 && (name !== 'careful' || !q.hud.result.penalties), q.hud.result?.time.toFixed(1)); }
}
for (const id of CAR_IDS) { const g = new Game(track, null, undefined, CARS[id]); ok(`${id}: a new page knows the best run of this car only`, g.hud.best > 0 && g.hud.best <= by[id].time, g.hud.best?.toFixed(3)); } ok('two best runs in the store', store.has('trollvei84.best') && store.has('trollvei84.best.car2'));
{ // the ghost is kept apart from the time: a browser without room loses the ghost only, and what older versions wrote is still read
  const { loadBest, saveBest } = await import('../src/game/tape.ts'), b = loadBest(), kept = new Map(store); ok('a best run has its ghost, kept apart', b?.ghost?.seconds > 20 && store.has('trollvei84.best.ghost') && store.get('trollvei84.best').length < 400);
  const { data } = JSON.parse(store.get('trollvei84.best.ghost')); store.delete('trollvei84.best.ghost'); ok('without its ghost the time is there', loadBest()?.time === b.time && loadBest().ghost === null); store.set('trollvei84.best', JSON.stringify({ time: b.time, splits: b.splits, ghost: data })); ok('time and ghost in one entry, as before', loadBest()?.time === b.time && loadBest().ghost?.seconds === b.ghost.seconds);
  const set = localStorage.setItem; localStorage.setItem = (k, v) => { if (v.length > 5000) throw new Error('full'); set(k, v); }; saveBest({ time: b.time - 1, splits: b.splits, ghost: b.ghost }); localStorage.setItem = set; ok('no room for the ghost: the time stays', loadBest()?.time === b.time - 1 && loadBest().ghost === null); store.clear(); for (const [k, v] of kept) store.set(k, v);
}
const entry = t => ({ time: t, splits: [], penalties: 0, topSpeed: 30, gearbox: 'auto', date: 1 }); addEntry(entry(70)); addEntry(entry(60), 'car2'); ok('two lists of best times', entries().length === 1 && entries()[0].time === 70 && entries('car2').length === 1 && entries('car2')[0].time === 60);

// ------------------------------------------------------------------ the server drives every run with the right car
const env = { DB: await openDatabase(':memory:', fs.readFileSync(path.join(root, 'schema.sql'), 'utf8')), SALT: 'test', CHECK: '1', ASSETS: { fetch: async u => new Response(fs.readFileSync(path.join(root, 'public', new URL(String(u)).pathname))) } };
const call = async (method, q, body) => { const t = body && JSON.stringify(body), r = await onRequest({ request: new Request('http://test/api/scores' + q, { method, body: t, headers: { 'content-length': String(t?.length ?? 0), 'CF-Connecting-IP': '1.2.3.4' } }), env }); return { status: r.status, ...(await r.json()) }; };
const post = id => { const r = by[id]; return { board: boardOf(r.record), id: 'a'.repeat(32), name: 'Moose', record: r.record, time: cut(r.time), splits: r.splits.map(cut), pen: Math.round(r.penalties), top: r.topSpeed, gear: 'auto', help: 50 }; };
for (const id of CAR_IDS) { const q = post(id), a = await call('POST', '', q); ok(`${id}: posted, checked, first of its table`, 'run' in checkPost(q) && a.status === 200 && a.n === 1 && a.top[0].ok && a.top[0].time === q.time, a.error ?? ''); } { const a = await call('POST', '', { ...post('car2'), board: boards[0] }); ok('a run cannot be passed off as one of the other car', a.status === 400, a.error); }

// ------------------------------------------------------------------ the sound: the note of the exhaust follows the number of cylinders
{ const k = parsePack(new Uint8Array(fs.readFileSync(path.join(root, 'public/assets/audio/audio.pack')))), arrays = {}; for (const n in k.entries) arrays[n] = { shape: k.shape(n), data: await k.get(n) };
  for (const id of CAR_IDS) { const kit = new Kit({ meta: k.meta, arrays }), s = new Sampler(kit.sounds(), Array.from({ length: 16 }, () => new Float32Array(FRAME)), 512), e = new Engine(kit, s, 0, 1, CARS[id].beat), y = [], d = { rpm: 6000, throttle: 1, boost: .9, gear: 3, clutch: 0, limiter: false, spark: 1, speed: 20, air: 0, jolt: 0 }; e.snap(6000);
    for (let i = 0; i < SR * 2 / FRAME; i++) { e.begin(); e.block(d, 0); e.block(d, BLOCK); e.frame(); if (i > SR / 2 / FRAME) y.push(...e.hot); } const at = hz => { let a = 0, b = 0; for (let i = 0; i < y.length; i++) { const w = .5 - .5 * Math.cos(2 * Math.PI * i / y.length); a += w * y[i] * Math.cos(2 * Math.PI * hz * i / SR); b += w * y[i] * Math.sin(2 * Math.PI * hz * i / SR); } return Math.hypot(a, b); }, band = hz => { let m = 0; for (let q = hz - 4; q <= hz + 4; q++) m = Math.max(m, at(q)); return m; }, four = band(200), five = band(250), n = CARS[id].beat.order.length;
    ok(`${id}: ${n} cylinders are heard at 6000 rpm`, y.every(Number.isFinite) && (n === 4 ? four > 3 * five : five > 3 * four), `200 Hz ${four.toFixed(0)}, 250 Hz ${five.toFixed(0)}`); } }

// the body of every further car: files are there, no triangle points nowhere, the damage model means the same vertices, and the bodywork suits the cabin: the frame of the windscreen stands where cabin and rain expect it, or the car has a room of its own and nothing that the driver sees of it reaches into the cabin
{ const read = f => parsePack(new Uint8Array(fs.readFileSync(path.join(root, 'public/assets', f))), f), max = a => a.reduce((m, x) => Math.max(m, x), 0), points = async p => { const n = p.meta.nodes.find(n => n.name === 'body'), v = await p.bytes('vb'), u = new Uint16Array(v.buffer, v.byteOffset, v.length / 2); return i => [0, 1, 2].map(k => n.lo[k] + n.size[k] * u[i * 10 + k] / 65535); }, one = read('car/exterior.pack'), first = await points(one), tri = await one.get('ib'), skin = new Set(one.meta.nodes.find(n => n.name === 'body').draws.flatMap(d => [...tri.subarray(d.first, d.first + d.count)]));
  for (const id of CAR_IDS) { const F = CARS[id].files, at = f => F[f] ?? f; if (id !== 'varg') ok(`${id}: its own files are there`, Object.entries(F).length > 0 && Object.entries(F).every(([a, b]) => [a, b].every(f => fs.existsSync(path.join(root, 'public/assets', f)))));
    const e = read(at('car/exterior.pack')), h = read(at('car/hurt.pack')), n = e.shape('vb')[0], ib = await e.get('ib'), hib = await h.get('ib'), mid = await h.get('mid'), all = h.meta.base + mid.length / 2, body = e.meta.nodes.find(q => q.name === 'body');
    ok(`${id}: triangles of the whole and of the damaged car`, max(ib) < n && h.meta.base === n + h.entries.extra.shape[0] / 20 && max(hib) < all && max(mid) < all && h.shape('part')[0] === all && ['room', 'room_in'].every(k => h.shape(k)[0] === Math.ceil(all / 4) * 4) && h.meta.draws.every(d => body.draws.some(q => q.name === d.name) && d.parts.reduce((s, q) => s + q[2], 0) === d.count), `${n} vertices`);
    const p = await points(e); if (e.meta.ownCabin) { let back = 9, seen = 0; for (const d of body.draws) if (d.hero && d.kind === 'opaque') for (let k = d.first; k < d.first + d.count; k++) { const a = p(ib[k]); seen++; if (Math.abs(a[0]) < .62) back = Math.min(back, a[1]); } ok(`${id}: bonnet and mirrors stay out of the cabin`, seen > 3000 && back > .5, `${back.toFixed(2)} m`);
      const at = name => { const q = e.meta.nodes.find(q => q.name === name); return q && [q.pivot, q.lo[2], q.size[1]]; }; ok(`${id}: the wheels stand where the physics has them`, [['fl', -1, 1], ['fr', 1, 1], ['rl', -1, -1], ['rr', 1, -1]].every(([n, x, y]) => { const w = at('wheel_' + n); return w && at('hub_' + n) && at('flap_' + n) && Math.hypot(w[0][0] - x * .78, w[0][1] - y * 1.23, w[0][2] - .325) < .001 && Math.abs(w[1]) < .01 && Math.abs(w[2] - .65) < .02; }));
      ok(`${id}: its author is named`, ['CREDITS.md', 'public/licences.txt', 'src/ui/pages.ts'].every(f => fs.readFileSync(path.join(root, f), 'utf8').includes(AUTHOR[id]))); continue; }
    let far = 0, many = 0; for (const i of skin) { const a = first(i); if (Math.abs(a[0]) < .74 && a[1] > .2 && a[1] < .8 && a[2] > .9 && a[2] < 1.44) { many++; const b = p(i); far = Math.max(far, Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])); } } ok(`${id}: the windscreen stays`, many > 300 && far < .004, `${(far * 1000).toFixed(1)} mm, ${many} points`); } }

console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
