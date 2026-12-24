// How fast the rivals of the championship are: the computer drives every stage in every car, from careful to flat out, and its times and splits go into src/career/pace.ts.
//   node tools/rivals.mjs           measures everything again and writes the file (half a minute); needed whenever a road, a car or the physics changes
//   node tools/rivals.mjs check     drives a few of the runs again and compares: exit code 1 when the file is out of date
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { fork } from 'node:child_process';
import { parsePack } from '../src/core/pack.ts'; import { CARS, CAR_IDS } from '../src/cars.ts'; import { ROADS, STAGES } from '../src/stages.ts'; import { Track } from '../src/world/track.ts';
import { Game } from '../src/game/game.ts'; import { fingerprint } from '../src/game/record.ts'; import { PACE, Plan } from '../src/physics/ai.ts'; import { DEFAULT_SETTINGS } from '../src/types.ts';

const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.join(HERE, '../src/career/pace.ts'), PACES = [.45, .55, .65, .75, .85, .95, 1.05, 1.15, 1.25];
const pack = f => parsePack(new Uint8Array(fs.readFileSync(path.join(HERE, '../public/assets', f))), f);
async function road(id) { const at = f => ROADS[id].files[f] ?? f; const T = await Track.from(await pack(at('stage/track.pack')), await pack(at('stage/run.pack'))); T.use(); return T; }
/** seconds to the finish and to the three splits, and how often it hit something or was put back */
export function run(track, car, k) {
  const g = new Game(track, null, { ...DEFAULT_SETTINGS }, CARS[car]); g.counts = false; g.ai.plan = new Plan(track, { side: PACE.side * k, push: PACE.push * k, stop: PACE.stop * k, top: PACE.top * Math.min(1, Math.sqrt(k)) }, track.course.finish + 74); g.demo(); let s = 0, hits = 0;
  while (g.phase !== 'finish' && s < 400) { g.update(1 / 60); s += 1 / 60; for (const e of g.events) if (e.type === 'hit' && e.strength > .08) hits++; } const r = g.hud.result; return r ? { all: [r.time, ...r.splits].map(x => Math.round(x * 100) / 100), hits: hits + r.penalties } : null;
}

if (process.send) {
  const id = process.argv[2], T = await road(id); for (const s of Object.values(STAGES)) if (s.road === id) for (const car of CAR_IDS) { const t = T.on(s); process.send({ stage: s.id, car, physics: fingerprint(t, CARS[car].p), runs: PACES.map(k => run(t, car, k)) }); } process.disconnect();
} else if (process.argv[2] === 'check') {
  const P = await import('../src/career/pace.ts'); let bad = 0; for (const id of Object.keys(ROADS)) { const T = await road(id); for (const s of Object.values(STAGES)) if (s.road === id) for (const car of CAR_IDS) { const t = T.on(s), same = P.PHYSICS[s.id][car] === fingerprint(t, CARS[car].p), k = (s.number + CAR_IDS.indexOf(car)) % 4 + 3, r = s.part || s.back ? null : run(t, car, P.PACES[k]), off = r ? Math.abs(r.all[0] - P.TIMES[s.id][car][k][0]) : 0; if (!same || off > .02) { bad++; console.log('WRONG', s.id, car, same ? `pace ${P.PACES[k]}: ${off.toFixed(2)} s off` : 'other physics'); } } } console.log(bad ? 'src/career/pace.ts is out of date: node tools/rivals.mjs' : 'src/career/pace.ts fits the game'); process.exit(bad ? 1 : 0);
} else {
  const all = []; await Promise.all(Object.keys(ROADS).map(id => new Promise((ok, no) => { const c = fork(fileURLToPath(import.meta.url), [id]); c.on('message', m => { all.push(m); console.log(m.stage.padEnd(15), m.car.padEnd(5), m.runs.map(r => r ? r.all[0].toFixed(1) + (r.hits ? '!' + r.hits : '') : '-').join('  ')); }); c.on('exit', x => x ? no(new Error(id + ' failed')) : ok()); })));
  const table = f => '{\n' + Object.keys(STAGES).map(s => `  ${s}: { ${CAR_IDS.map(c => `${c}: ${f(all.find(q => q.stage === s && q.car === c))}`).join(', ')} },`).join('\n') + '\n}';
  fs.writeFileSync(OUT, `/** Made by tools/rivals.mjs, do not edit: the computer has driven every stage in every car at these shares of its usual pace. */
import type { CarId } from '../cars.ts';
import type { StageId } from '../stages.ts';

export const PACES = ${JSON.stringify(PACES)};
/** Per pace: seconds to the finish, then to the three splits. */
export const TIMES: Record<StageId, Record<CarId, number[][]>> = ${table(q => JSON.stringify(q.runs.map(r => r.all)))};
/** Fingerprints of the physics that was driven (game/record.ts): with other ones the table is out of date. */
export const PHYSICS: Record<StageId, Record<CarId, number>> = ${table(q => q.physics)};
`); console.log('->', path.relative(process.cwd(), OUT));
}
