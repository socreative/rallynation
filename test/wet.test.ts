/**
 * Where does a dry day leave something that mirrors (src/world/wet.ts)? The mirrored picture is only drawn there.
 *   node test/wet.test.ts
 */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { parsePack } from '../src/core/pack.ts';
import { ROADS } from '../src/stages.ts';
import { surfacePoint, Track } from '../src/world/track.ts';
import { WetPlaces } from '../src/world/wet.ts';

let bad = 0; const ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); };
const A = path.join(import.meta.dirname, '../public/assets'), load = async id => { const p = path.join(A, ROADS[id].files['stage/track.pack'] ?? 'stage/track.pack'); return Track.from(await parsePack(new Uint8Array(fs.readFileSync(p)), p)); }, q = surfacePoint();
/** along the racing line: share of the road with the picture, how often it comes and goes, puddles deeper than 60 mm within 60 m in front of the camera without it */
const drive = T => { const W = new WetPlaces(T), deep = []; for (let s = 0; s < T.length; s++) { let m = 0; for (let d = -4; d <= 4; d += .5) m = Math.max(m, T.surface(s, d, q).water); deep.push(m > .06); } let on = 0, n = 0, turns = 0, was = false, lost = 0; for (let s = 10; s < T.length - 100; s++) { const x = W.near(s, T.sample(s).lineD); on += x; n++; turns += x !== was; was = x; if (!x && deep.slice(s, s + 60).includes(true)) lost++; } return { share: on / n, turns, lost }; };
for (const id of Object.keys(ROADS)) { const T = await load(id); for (const [way, R] of [['', T], [' reversed', T.turned()]]) { const r = drive(R); ok(`${id}${way}: every deep puddle has its picture, and it does not flicker`, !r.lost && r.turns <= 1 + T.length / 150, `on ${(100 * r.share).toFixed(0)} % of the road, ${r.turns} changes`); } }
{ const r = drive(await load('winspit')); ok('the quarry has none', r.share === 0); }
{ const T = await load('hive'), r = drive(T), W = new WetPlaces(T); ok('on the beach it is there for less than half of the road', r.share > .1 && r.share < .5); ok('beside the waves it is there', W.near(430, -11) && W.near(620, -11)); ok('in the dunes it is not', !W.near(1200, 0)); ok('a camera that may look anywhere always has it', W.near(1200, 0, true)); }
console.log(bad ? `${bad} WRONG` : 'all fine'); process.exit(bad ? 1 : 0);
