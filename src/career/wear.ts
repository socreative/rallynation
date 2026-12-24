/** What a rally does to the car. The damage that can be seen (damage/model.ts) never changes how the car drives; in a championship it does so from the next stage on: at the finish it is counted as wear of five groups, and a worn car drives with other numbers (physics/params.ts).
 *
 * A healthy car, and one with a few scratches, keeps its numbers exactly. So its times are good for the usual lists as well. */
import type { CarParams, GripSet } from '../physics/params.ts';
import { COUNT, PARTS, type DamageState } from '../damage/types.ts';
import type { Jerk } from '../damage/model.ts';

/** 0 = new … 1 = nothing of it is left that could get worse */
export interface Wear { engine: number; suspension: number; steering: number; brakes: number; body: number }
export type Group = keyof Wear;
export const GROUPS: readonly Group[] = ['engine', 'suspension', 'steering', 'brakes', 'body'];
export const GROUP_NAMES: Record<Group, { name: string; about: string }> = {
  engine: { name: 'Engine', about: 'Radiator and engine: less power when worn' }, suspension: { name: 'Suspension', about: 'Dampers, bars and wheels: less grip, a softer car' },
  steering: { name: 'Steering', about: 'A smaller lock and a slower answer' }, brakes: { name: 'Brakes', about: 'Longer ways to stop' }, body: { name: 'Bodywork', about: 'Panels, lamps and glass: more drag, less light' },
};
export const healthy = (): Wear => ({ engine: 0, suspension: 0, steering: 0, brakes: 0, body: 0 });
/** Below this nobody feels it. */
export const FELT = .12;
const lim = (x: number) => x < 0 ? 0 : x > 1 ? 1 : x, cut = (x: number) => Math.round(x * 1000) / 1000;
/** Share of the full effect, 0 … 1. */
const felt = (w: number) => Math.max(0, (w - FELT) / (1 - FELT));

/** A kilometre on wet tarmac without touching anything. */
const PER_KM: Wear = { engine: .012, suspension: .017, steering: .008, brakes: .018, body: 0 };
/** What it means for the bodywork that a part is gone; those that are not named count .015. */
const PANELS: Partial<Record<string, number>> = { bumperF: .09, bonnet: .12, bumperR: .06, spoiler: .13, pod: .05, headL: .06, headR: .06, windscreen: .14, skirtL: .03, skirtR: .03, rear: .03 };

/** What stands in the damage of a car, group by group. */
export function read(D: Pick<DamageState, 'dents' | 'fate' | 'bent' | 'leak'>): Wear {
  const bent = D.bent.map(b => Math.abs(b.camber) / .13), front = bent[0] + bent[1], rear = bent[2] + bent[3]; let body = .5 * D.dents.reduce((sum, d) => sum + d.depth, 0);
  for (let i = 1; i < COUNT; i++) { const f = D.fate[i], k = PANELS[PARTS[i]] ?? .015; if (f.gone < Infinity) body += k; else if (f.loose < Infinity) body += k / 2; }
  return { engine: .8 * D.leak, suspension: .32 * front + .32 * rear, steering: .5 * front, brakes: .12 * (front + rear), body };
}
/** Wear at the finish. before, after = the damage on the car at the start and now; jerks = the blows of this stage. */
export function wearAfter(w: Wear, before: Wear, after: Wear, jerks: readonly Jerk[], km: number): Wear {
  let blows = 0; for (const j of jerks) blows += Math.max(0, Math.hypot(j.x, j.y, j.z) - 1.5); const add: Wear = { engine: .008 * blows, suspension: .018 * blows, steering: .012 * blows, brakes: .004 * blows, body: 0 };
  return Object.fromEntries(GROUPS.map(g => [g, cut(lim(w[g] + Math.max(0, after[g] - before[g]) + Math.min(.5, add[g]) + PER_KM[g] * km))])) as unknown as Wear;
}

const times = (a: readonly number[], k: number) => a.map(x => x * k), slick = (g: GripSet, k: number): GripSet => ({ ...g, mu: g.mu * k });
/** The numbers of a worn car; those of a healthy one are the very same object, so its fingerprint stays (game/record.ts). */
export function worn(p: CarParams, w: Wear): CarParams {
  if (GROUPS.every(g => felt(w[g]) === 0)) return p; const e = felt(w.engine), s = felt(w.suspension), t = felt(w.steering), b = felt(w.brakes), o = felt(w.body), grip = 1 - .12 * s,
    // the brakes are twice as strong as a wet road can take: what is above that goes first, only the rest is missed
    stop = (1 - .54 * Math.min(1, b / .15)) * (1 - .5 * b);
  return { ...p, torque: times(p.torque, 1 - .55 * e), damperBump: times(p.damperBump, 1 - .5 * s), damperRebound: times(p.damperRebound, 1 - .5 * s), bar: times(p.bar, 1 - .6 * s), tarmac: slick(p.tarmac, grip), dirt: slick(p.dirt, grip), soft: slick(p.soft, grip), steerMax: p.steerMax * (1 - .22 * t), relaxY: p.relaxY * (1 + t), brakeFront: p.brakeFront * stop, brakeRear: p.brakeRear * stop, handbrakeRear: p.handbrakeRear * (1 - .3 * b), drag: p.drag * (1 + 1.4 * o), liftFront: p.liftFront * (1 - .6 * o), liftRear: p.liftRear * (1 - .6 * o) };
}

// ---------------------------------------------------------------- service
/** Minutes of one service, and what each one beyond them costs, s. */
export const MINUTES = 30, LATE = 10;
/** Minutes that it takes to make a group new that is worn out altogether. */
const FULL: Wear = { engine: 26, suspension: 22, steering: 14, brakes: 14, body: 20 };
/** 0 = left as it is · 1 = the worst of it, in less than half the time · 2 = as new */
export type Job = 0 | 1 | 2;
export type Jobs = Record<Group, Job>;
export const minutes = (w: number, g: Group, job: Job) => !job || w <= 0 ? 0 : Math.ceil(FULL[g] * w * (job === 2 ? 1 : .42) + (job === 2 ? 1 : .5));
export const allMinutes = (w: Wear, jobs: Jobs) => GROUPS.reduce((sum, g) => sum + minutes(w[g], g, jobs[g]), 0);
export const late = (w: Wear, jobs: Jobs) => Math.max(0, allMinutes(w, jobs) - MINUTES) * LATE;
export const repaired = (w: Wear, jobs: Jobs): Wear => Object.fromEntries(GROUPS.map(g => [g, jobs[g] === 2 ? 0 : jobs[g] ? cut(w[g] * .4) : w[g]])) as unknown as Wear;
/** What it is worth, about: seconds that a worn group costs in a kilometre. */
const COSTS: Wear = { engine: 2.5, suspension: 4, steering: 1.2, brakes: 1.5, body: .7 };
/** The best use of the time, without being late. All combinations are tried, there are only 243. */
export function suggested(w: Wear): Jobs {
  let best: Jobs = { engine: 0, suspension: 0, steering: 0, brakes: 0, body: 0 }, most = -1; for (let n = 0; n < 243; n++) {
    let k = n; const jobs = Object.fromEntries(GROUPS.map(g => { const j = k % 3; k = (k - j) / 3; return [g, j]; })) as unknown as Jobs, m = allMinutes(w, jobs); if (m > MINUTES) continue; const after = repaired(w, jobs);
    const value = GROUPS.reduce((sum, g) => sum + COSTS[g] * (felt(w[g]) - felt(after[g]) + .05 * (w[g] - after[g])), 0) - 1e-4 * m; if (value > most + 1e-9) { most = value; best = jobs; }
  } return best;
}

// ---------------------------------------------------------------- the damage that stays on the car
/** What the mechanics have left on it. Times are of no use any more: it all happened long before the next start. */
export interface Kept { dents: number[][]; stars: number[][]; /** number in PARTS, 1 = loose, 2 = gone, then side, force, place, how much of it has already given way */ parts: number[][]; /** camber, toe, back of the four wheels */ bent: number[][]; leak: number }
/** The lamps, panes and panels that belong to a group; dents and scratches go with the bodywork. */
export function mend(k: Kept | null, jobs: Jobs): Kept | null {
  if (!k) return null; const o: Kept = { ...k }; if (jobs.engine) o.leak = jobs.engine === 2 ? 0 : cut(k.leak * .4); if (jobs.suspension === 2 || jobs.steering === 2) o.bent = []; else if (jobs.suspension || jobs.steering) o.bent = k.bent.map(b => b.map(x => cut(x * .4)));
  // half a job on the bodywork: glass, lamps and what hangs down. The metal stays bent
  if (jobs.body) { o.parts = []; o.stars = []; } if (jobs.body === 2) o.dents = []; return o.dents.length || o.stars.length || o.parts.length || o.bent.length || o.leak ? o : null;
}
