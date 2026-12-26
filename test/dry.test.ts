/** The dry road: more grip than on the wet one, no water below the tyres, lists of its own; and every number of the wet road as it was.
 *
 *    node test/dry.test.ts              everything, about four minutes
 *    node test/dry.test.ts flat lists   only these parts: flat people computer lists choice
 *    node test/dry.test.ts computer skye winspit   the longest part, on these roads only */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { CARS, CAR_IDS, onDry, ownKey } from '../src/cars.ts';
import { ROADS, STAGES } from '../src/stages.ts';
import { DEFAULT_SETTINGS } from '../src/types.ts';
import { parsePack } from '../src/core/pack.ts';
import { Track } from '../src/world/track.ts';
import { Car, newControls } from '../src/physics/car.ts';
import { Driver, newInput } from '../src/physics/driver.ts';
import { paceFor, Plan } from '../src/physics/ai.ts';
import { CAR, DT, dried, G, HZ } from '../src/physics/params.ts';
import { worn } from '../src/career/wear.ts';
import { Game } from '../src/game/game.ts';
import { checkRun } from '../src/game/check.ts';
import { carOf, fingerprint } from '../src/game/record.ts';
import { loadBest } from '../src/game/tape.ts';
import { draw, isSky, loadSky, lookOn, saveSky } from '../src/game/day.ts';
import { isDry, LOOKS, looksOf, weatherAt } from '../src/game/stage.ts';
import { addEntry, entries } from '../src/ui/results.ts';
import { plane } from './physics.lib.ts';
import { STYLES } from './physics.drivers.ts';
import { playGame } from './physics.replay.ts';

const only = process.argv.slice(2), part = (name: string) => { const on = !only.length || only.includes(name); if (on) console.log('\n' + name); return on; }; let bad = 0; const ok = (what: string, good: boolean, more: unknown = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); };
const store = new Map(); Object.defineProperty(globalThis, 'localStorage', { value: { getItem: k => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: k => store.delete(k) }, configurable: true });
const pack = f => parsePack(new Uint8Array(fs.readFileSync(path.join(import.meta.dirname, '../public/assets', f))), f), road = async id => { const at = f => ROADS[id].files[f] ?? f, T = await Track.from(await pack(at('stage/track.pack')), await pack(at('stage/run.pack'))); T.use(); return T; };
const M = { analogSteer: false, analogPedals: false, help: .5, gearbox: 'auto' }, deg = x => x * 180 / Math.PI, slide = c => deg(Math.atan2(-c.sideSpeed, Math.max(c.speed, .5)));

if (part('flat')) for (const id of CAR_IDS) {
  const [wet, dry] = [CARS[id].p, dried(CARS[id].p)].map(p => {
    const stop = help => { const c = new Car(plane(), p), d = new Driver(c), i = newInput(), m = { ...M, help, analogPedals: !help }; c.place(0, 0, 0, 27.78); i.brake = 1; let n = 0; while (c.speed > .3 && n++ < HZ * 9) c.step(d.step(i, m)); return { way: c.pos[1], off: Math.abs(c.pos[0]) }; };
    const go = () => { const c = new Car(plane(), p), d = new Driver(c), i = newInput(); c.place(0, 0); i.throttle = 1; let t = 0; while (c.speed < 27.78 && t++ < HZ * 9) c.step(d.step(i, M)); return t / HZ; };
    const circle = R => { const c = new Car(plane(), p), o = newControls(); let v = 8, steer = 0, e0 = 0, best = 0, roll = 0; c.place(0, 0, 0, v); while (c.t < 50) { v += .5 * DT; const r = Math.hypot(c.pos[0] - R, c.pos[1]) - R, rate = (r - e0) * HZ; e0 = r; steer += (Math.max(-.47, Math.min(.47, 2.46 / R + r * .03 + rate * .04 + (c.rot[2] + c.speed / R) * .15)) - steer) * .05; o.steer = steer; o.throttle = Math.max(0, Math.min(1, (v - c.speed) * .5 + .12)); if (c.drive.rpm > 7000) c.drive.shift(1); c.step(o); if (Math.abs(slide(c)) > 12 || r > 3) break; if (r < 1) { best = Math.max(best, (c.vel[0] ** 2 + c.vel[1] ** 2) / (R + r) / G); roll = Math.max(roll, Math.abs(deg(c.roll))); } } return { g: best, roll }; };
    // full steering at speed, handbrake, throttle: whatever somebody does on the flat, the car stays on its wheels
    let least = 1; for (const v of [15, 22, 28, 34]) for (const help of [0, .5]) for (const hand of [0, 1]) { const c = new Car(plane(), p), d = new Driver(c), i = newInput(); c.place(0, 0, 0, v); for (let k = 0; k < HZ * 5; k++) { const t = k * DT; i.steer = t < .5 ? -1 : t < 1.6 ? 1 : t < 2.4 ? -1 : 0; i.throttle = t > 1 ? 1 : 0; i.handbrake = hand && t > .6 && t < 1 ? 1 : 0; i.brake = !hand && t > .5 && t < .8 ? 1 : 0; c.step(d.step(i, { ...M, help })); least = Math.min(least, c.R[8]); } }
    // a slide with the handbrake, hands off afterwards
    const c = new Car(plane(), p), d = new Driver(c), i = newInput(); let most = 0; c.place(0, 0, 0, 25); for (let k = 0; k < HZ * 5; k++) { const t = k * DT; i.steer = t < .55 ? 1 : 0; i.handbrake = t > .2 && t < .5 ? 1 : 0; i.throttle = t > 1 ? 1 : 0; c.step(d.step(i, M)); most = Math.max(most, Math.abs(slide(c))); }
    return { stop: stop(.5), lock: stop(0), go: go(), g: circle(50), least, most, end: c.speed };
  }); const m = x => x.toFixed(1);
  ok(`${id}: 100 – 0 km/h, brake key`, dry.stop.way < wet.stop.way * .93 && dry.stop.way > 29 && dry.stop.off < .6, `${m(wet.stop.way)} m wet, ${m(dry.stop.way)} m dry`); ok(`${id}: 100 – 0 km/h, wheels locked`, dry.lock.way < wet.lock.way * .95, `${m(wet.lock.way)} m wet, ${m(dry.lock.way)} m dry`);
  ok(`${id}: 0 – 100 km/h`, dry.go < wet.go && dry.go > 2.8, `${wet.go.toFixed(2)} s wet, ${dry.go.toFixed(2)} s dry`); ok(`${id}: steady circle`, dry.g.g > wet.g.g * 1.1 && dry.g.g < 1.15 && dry.g.roll < 6, `${wet.g.g.toFixed(2)} g wet, ${dry.g.g.toFixed(2)} g dry, leans ${m(dry.g.roll)}°`);
  ok(`${id}: never on its side on the flat`, dry.least > .9, `most ${m(deg(Math.acos(dry.least)))}° (wet ${m(deg(Math.acos(wet.least)))}°)`); ok(`${id}: the handbrake still brings the tail round, and it can be caught`, dry.most > 10 && dry.most < 60 && dry.end > 15, `${wet.most.toFixed(0)}° wet, ${dry.most.toFixed(0)}° dry`);
}

if (part('people')) { const S = n => STYLES.find(q => q.name === n); for (const [rid, sid] of [['trollvei', 'trollvei'], ['skye', 'skyeback']]) { const T = (await road(rid)).on(STAGES[sid]); for (const id of CAR_IDS) for (const [name, seeds] of [['careful', [0]], ['good', [0, 1]], ['gamepad', [0]], ['clumsy', [0, 1]], ['full throttle', [0]]]) {
  const times = [CARS[id], onDry(CARS[id])].map(car => seeds.map(seed => { const q = playGame(T, new Plan(T, paceFor(car.p), T.course.finish + 74), S(name), .5, seed, car).g; return q.phase === 'finish' ? q.hud.result : null; })), mean = r => r.reduce((a, q) => a + (q ? q.time : 999), 0) / r.length, pen = r => r.reduce((a, q) => a + (q?.penalties ?? 0), 0), [wet, dry] = times;
  ok(`${sid} ${id}: ${name} arrives`, dry.every(q => q && q.time < 170) && (name !== 'careful' || pen(dry) === 0) && (!['careful', 'good', 'gamepad'].includes(name) || mean(dry) < mean(wet)), `${mean(wet).toFixed(1)} s wet (${pen(wet)} s penalty), ${mean(dry).toFixed(1)} s dry (${pen(dry)} s)`);
} } }

if (part('computer')) for (const rid of Object.keys(ROADS).filter(r => !only.some(q => ROADS[q]) || only.includes(r))) { const R = await road(rid); for (const s of Object.values(STAGES)) if (s.road === rid) for (const id of CAR_IDS) {
  const T = R.on(s), r = [CARS[id], onDry(CARS[id])].map(car => { const g = new Game(T, null, { ...DEFAULT_SETTINGS }, car); g.counts = false; g.demo(); let t = 0, hits = 0; while (g.phase !== 'finish' && t < 200) { g.update(1 / 60); t += 1 / 60; for (const e of g.events) if (e.type === 'hit' && (e.solid !== undefined || e.strength > (R.meta.gravel ? .25 : .08))) hits++; } return { time: g.hud.result?.time ?? 999, hits, pen: g.hud.penalties }; }), gain = 1 - r[1].time / r[0].time;
  ok(`${s.id} ${id}: clean, and quicker in the dry`, !r[1].hits && !r[1].pen && gain > (R.meta.gravel ? .015 : .04) && gain < .1, `${r[0].time.toFixed(2)} s, ${r[1].time.toFixed(2)} s, ${(gain * 100).toFixed(1)} %`);
} }

if (part('lists')) {
  store.clear();      // the people above have left their best times
  ok('the wet numbers are what they always were', CAR.dry === 0 && CAR.tarmac.mu === .95 && CAR.soft.mu === .60); ok('the same car dries only once', dried(CAR) === dried(CAR) && onDry(CARS.varg) === onDry(CARS.varg) && onDry(onDry(CARS.varg)) === onDry(CARS.varg));
  const w = worn(CAR, { engine: .5, suspension: 0, steering: 0, brakes: .5, body: 0 }); ok('a worn car dries as well', dried(w).dry === 1 && dried(w).torque[4] === w.torque[4] && dried(w).brakeFront === w.brakeFront && dried(w).tarmac.mu > w.tarmac.mu);
  const all = []; for (const rid of Object.keys(ROADS)) { const R = await road(rid); for (const s of Object.values(STAGES)) if (s.road === rid) for (const id of CAR_IDS) for (const c of [CARS[id], onDry(CARS[id])]) { const T = R.on(s), n = fingerprint(T, c.p); all.push(n); if (carOf(T, n) !== c) ok(`${s.id} ${id}: the number leads back`, false, n); } } ok('every stage, car and surface has a table of its own', new Set(all).size === all.length && all.length === 2 * CAR_IDS.length * Object.keys(STAGES).length, all.length);
  const T = await road('trollvei'); ok('the oldest number of all', fingerprint(T) === 28227); const good = STYLES.find(q => q.name === 'good'), run = car => playGame(T, new Plan(T, paceFor(car.p)), good, .5, 1, car).g, wet = run(CARS.varg), dry = run(onDry(CARS.varg)), a = wet.hud.result, b = dry.hud.result;
  ok('two best times, each with its ghost', loadBest().time === a.time && loadBest('varg', 'trollvei', true).time === b.time && loadBest('varg', 'trollvei', true).ghost?.seconds > 20 && b.best && b.previousBest === null, `${a.time.toFixed(2)} s, ${b.time.toFixed(2)} s`); ok('nothing of the other car', loadBest('car2', 'trollvei', true) === null);
  const c = checkRun(T, b.record); ok('a dry run can be checked, to the last digit', c.ok && c.result.time === b.time && c.game.dry && c.game.spec.id === 'varg'); const q = checkRun(T, a.record); ok('and a wet one', q.ok && q.result.time === a.time && !q.game.dry);
  const e = t => ({ time: t, splits: [], penalties: 0, topSpeed: 30, gearbox: 'auto', date: 1 }); addEntry(e(70)); addEntry(e(60), 'varg', 'trollvei', true); ok('two lists', entries().length === 1 && entries()[0].time === 70 && entries('varg', 'trollvei', true)[0].time === 60); ok('names in the store', ownKey('a', 'varg') === 'a' && ownKey('a', 'car2', 'skye', true) === 'a.car2.skye.dry' && ownKey('a', 'varg', 'trollvei', true) === 'a.dry');
  // a puddle of 3 cm carries a fast tyre in the wet and is gone in the dry; a ditch still has water
  const pool = (water, p) => { const P = plane(), f = P.surface.bind(P); P.surface = (s, d, o) => { const r = f(s, d, o); r.water = water; return r; }; const car = new Car(P, p); car.place(0, 0, 0, 28); const o = newControls(); let splash = 0; for (let k = 0; k < HZ; k++) { car.step(o); splash += car.events.filter(q => q.type === 'splash').length; car.events.length = 0; } return { v: car.speed, splash, water: car.water[0] }; };
  const [A, B, C] = [pool(.03, CAR), pool(.03, dried(CAR)), pool(.09, dried(CAR))]; ok('puddles have run away, ditches have not', A.splash > 0 && !B.splash && B.water === 0 && B.v > A.v + .3 && C.water > .04 && C.splash > 0, `${A.v.toFixed(1)}, ${B.v.toFixed(1)}, ${C.v.toFixed(1)} m/s after a second`);
}
if (part('choice')) {
  const roads = Object.keys(ROADS); ok('every road can be dry', roads.every(r => looksOf(r).some(l => isDry(l, r)) && looksOf(r)[0] === 'own')); ok('a look that a road does not know becomes its own', lookOn('trollvei', 'dusk') === 'own' && lookOn('skye', 'dusk') === 'dusk' && roads.every(r => isDry(lookOn(r, 'dry'), r)) && lookOn('trollvei', 'dry') === 'dry' && lookOn('kuusijarvi', 'dry') === 'own');
  for (const r of roads) { const seen = {}; let last = null, twice = 0; for (let i = 0; i < 6000; i++) { const q = draw(r, last); if (q === last) twice++; seen[q] = (seen[q] ?? 0) + 1; last = q; } const n = looksOf(r).length; ok(`${r}: random brings every weather equally often, never the same twice running`, (!twice || n === 1 /* a road with one kind of day */) && Object.keys(seen).length === n && Object.values(seen).every(x => Math.abs(x / 6000 * n - 1) < .15), JSON.stringify(seen)); }
  ok('the ends of the dice', draw('skye', null, 0) === 'own' && draw('skye', null, 1) === looksOf('skye').at(-1) && draw('skye', 'own', 0) === 'dry'); store.clear(); ok('kept for the next visit', loadSky() === 'own' && saveSky('random') && loadSky() === 'random' && saveSky('dry') && loadSky() === 'dry'); store.set('trollvei84.weather', 'snow'); ok('what nobody knows is no weather', loadSky() === 'own' && !isSky('snow') && !isSky(null) && !isSky('toString') && Object.keys(LOOKS).every(isSky));
  // the glass is made wet with the weather that a new game has before its first update
  { const T = await road('trollvei'), of = (look, car = CARS.varg) => { const g = new Game(T, null, { ...DEFAULT_SETTINGS }, car); g.look = look; const now = { ...g.weather }; g.update(1 / 60); return [now, g.weather]; }, [a, a1] = of('dry', onDry(CARS.varg)), [b, b1] = of('storm'), [c, c1] = of('own'); ok('a new game has its weather at once', a.rain === 0 && a.wet === 0 && b.rain > c.rain && c.rain > .1 && [[a, a1], [b, b1], [c, c1]].every(([x, y]) => Math.abs(x.rain - y.rain) < .02 && x.wet === y.wet), [a, b, c].map(w => w.rain.toFixed(2)).join(', ')); }
  // physics and picture always mean the same road
  for (const r of roads) { const T = await road(r), s = Object.values(STAGES).find(q => q.road === r), t = T.on(s); T.use(); ok(`${r}: only a dry day has a dry picture, and then no rain`, looksOf(r).every(l => [0, .2, .5, .8, 1].every(x => { const w = { sun: 0, rain: 0, fog: 0, sky: 0, sunAzimuth: 0, sunElevation: 0, wet: 1 }; weatherAt(t.course.from + x * (t.course.to - t.course.from), w, r, l); return w.wet === (isDry(l, r) || ROADS[r].snow ? 0 : 1) && (!isDry(l, r) || w.rain === 0); }))); }
}
console.log(bad ? `\n${bad} wrong` : '\nall fine'); process.exit(bad ? 1 : 0);
