/** The other nine drivers and their times. Nobody drives them while the stage runs: the computer has driven every stage at several paces beforehand (pace.ts), and a time between two of those belongs to every pace between them. So each of these times could really be driven.
 *
 * Everything accidental comes from the number that the season was begun with. The same season always gives the same times. */
import type { CarId } from '../cars.ts';
import type { StageId } from '../stages.ts';
import { isDry } from '../game/stage.ts';
import { DRY, PACES, TIMES } from './pace.ts';
import { isOpen, roadOf, type RallyStage } from './season.ts';

export interface Rival {
  name: string; /** as on the side window */ short: string; nation: string; car: CarId;
  /** 0 = as fast as the best of the level … 1 = as its slowest */ place: number;
  /** 0 … 1: how much alike the days of this driver are, and how rarely something goes wrong */ steady: number;
  /** what suits this driver, −1 … 1 */ dry: number; storm: number; fog: number; dusk: number; open: number;
}
const rival = (name: string, nation: string, car: CarId, place: number, steady: number, dry: number, storm: number, fog: number, dusk: number, open: number): Rival => ({ name, short: name.split(' ').at(-1)!, nation, car, place, steady, dry, storm, fog, dusk, open });
export const RIVALS: readonly Rival[] = [
  rival('Tuomas Kallio', 'FIN', 'car2', 0, .8, .1, .2, 0, .4, .6),
  rival('Aksel Brenna', 'NOR', 'varg', .08, .6, -.6, .7, .5, 0, -.8),
  rival('Katrin Saar', 'EST', 'car2', .16, .9, 0, 0, .3, .2, 0),
  rival('Renaud Castel', 'FRA', 'car5', .12, .3, .9, -.9, -.4, .3, .3),
  rival('Isla Macrae', 'SCO', 'varg', .38, .7, -.8, .8, .9, .7, .9),
  rival('Jonas Lindvall', 'SWE', 'car4', .52, .5, 0, 0, .2, 0, -.6),
  rival('Ines Falcato', 'POR', 'car2', .64, .4, .9, -.6, -.5, .6, .2),
  rival('Owen Prydderch', 'WAL', 'car3', .74, .8, -.7, .9, .4, 0, -.2),
  rival('Marta Zelenko', 'POL', 'varg', 1, .2, .2, .3, -.3, -.4, 0),
];

export type LevelId = 'club' | 'national' | 'world';
/** best, last: their usual time as a multiple of that of the computer at its usual pace. Measured with people at a keyboard: a good one needs about 1.0, a careful one 1.2. */
export interface Level { id: LevelId; name: string; about: string; best: number; last: number }
export const LEVELS: Record<LevelId, Level> = {
  club: { id: 'club', name: 'Clubman', about: 'For a first season', best: 1.13, last: 1.42 },
  national: { id: 'national', name: 'National', about: 'Clean and quick stages are needed', best: 1.02, last: 1.2 },
  world: { id: 'world', name: 'World', about: 'Nobody lifts off early', best: .945, last: 1.06 },
};
export const isLevel = (v: unknown): v is LevelId => typeof v === 'string' && Object.hasOwn(LEVELS, v);

/** A number 0 … 1 that depends on nothing but these. */
export function chance(...of: number[]): number {
  let h = 0x811C9DC5; for (const x of of) { h = Math.imul(h ^ x, 0x9E3779B1); h ^= h >>> 15; h = Math.imul(h, 0x85EBCA6B); h ^= h >>> 13; } h = Math.imul(h ^ h >>> 16, 0xC2B2AE35); h ^= h >>> 16; return (h >>> 0) / 4294967296;
}
/** The same, −1 … 1, small numbers more often than large ones. */
const bell = (...of: number[]) => (chance(...of, 1) + chance(...of, 2) + chance(...of, 3)) * 2 / 3 - 1;

/** Times at which the computer has driven a stage: to the finish, then to the splits. The slowest first, and only those that are faster than the one before: at the very highest paces it sometimes goes off. */
const driven = (stage: StageId, car: CarId, dry: boolean) => (dry ? DRY : TIMES)[stage][car].reduce<number[][]>((all, t) => (!all.length || t[0] < all.at(-1)![0] ? [...all, t] : all), []);
/** Time of the computer at its usual pace, s. A dry road has a pace of its own, and a table of its own. */
export function par(stage: StageId, car: CarId, dry = false): number { const T = (dry ? DRY : TIMES)[stage][car], k = PACES.findIndex(p => p >= 1), w = (1 - PACES[k - 1]) / (PACES[k] - PACES[k - 1]); return T[k - 1][0] + (T[k][0] - T[k - 1][0]) * w; }
/** The drive that takes so many seconds: finish, splits. */
export function driveOf(stage: StageId, car: CarId, seconds: number, dry = false): number[] {
  const T = driven(stage, car, dry), k = T.findIndex(t => t[0] <= seconds); if (k <= 0) { const t = k ? T.at(-1)! : T[0], m = seconds / t[0]; return t.map(x => x * m); }
  const w = (T[k - 1][0] - seconds) / (T[k - 1][0] - T[k][0]); return T[k].map((x, i) => T[k - 1][i] + (x - T[k - 1][i]) * w);
}

export interface Driven { time: number; splits: number[]; /** seconds lost by a mistake */ lost: number }
const cut = (x: number) => Math.round(x * 100) / 100;
/** What rival number `who` drives on stage k of the rally: the time and those at the splits, hundredths of a second. */
export function rivalTime(seed: number, level: LevelId, rally: number, k: number, q: RallyStage, who: number): Driven {
  const R = RIVALS[who], L = LEVELS[level], loose = 1.3 - R.steady, place = R.place + .16 * bell(seed, who, 11);
  // the year, the weekend, the conditions, the stage
  const suits = (q.look === 'own' ? 0 : R[q.look]) * .012 + (isOpen(q) ? 1 : -1) * R.open * .007, share = (L.best + (L.last - L.best) * place) * (1 + .03 * loose * bell(seed, who, rally, 23)) * (1 - suits) * (1 + .025 * loose * bell(seed, who, rally, k, 37));
  const [time, ...splits] = driveOf(q.stage, R.car, par(q.stage, R.car, isDry(q.look, roadOf(q))) * share, isDry(q.look, roadOf(q)));
  // one stage in twenty or so: a slide into the ditch, seldom a wheel to change
  const r = chance(seed, who, rally, k, 53), often = .035 * loose + .015, lost = r > often ? 0 : r < often * .12 ? 35 + 25 * chance(seed, who, rally, k, 59) : 3 + 11 * chance(seed, who, rally, k, 61) ** 2, at = Math.floor(chance(seed, who, rally, k, 67) * 4);
  return { time: cut(time + lost), splits: splits.map((t, i) => cut(t + (i >= at ? lost : 0))), lost: cut(lost) };
}
/** Time that wins at this level on a stage, about. */
export const toBeat = (level: LevelId, stage: StageId, dry = false) => par(stage, 'car2', dry) * LEVELS[level].best;
