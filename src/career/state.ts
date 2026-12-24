/** A season as it stands: everything that has to be known to go on tomorrow. The rules are here too, as functions that change it one step at a time; whoever calls them saves it afterwards (docs/career.md). No DOM.
 *
 *   newSeason → [ service → ] begin → finish … → podium → next → …
 *
 * The times of the others are drawn when the player has finished a stage, and then written down: a season that is running does not change when a new version of the game brings other numbers. */
import type { CarId } from '../cars.ts';
import { isCar } from '../cars.ts';
import { metres, STAGES } from '../stages.ts';
import type { Damage } from '../damage/model.ts';
import { looksOf, type Look } from '../game/stage.ts';
import { calendar, forecast, GIVEN_UP, POINTS, POWER, RALLIES, RESTARTS, roadOf, type Rally, type RallyStage } from './season.ts';
import { chance, isLevel, rivalTime, RIVALS, type Driven, type LevelId } from './rivals.ts';
import { GROUPS, healthy, late, mend, read, repaired, wearAfter, type Jobs, type Kept, type Wear } from './wear.ts';

/** Times of one stage: the player first, then the rivals in their order, seconds; `out` = the player gave up. */
export interface Result { times: number[]; out?: true }
export interface Season {
  v: 1; seed: number; car: CarId; level: LevelId;
  /** the rallies of this season by their ids, missing = the first four that there were */ cal?: string[];
  /** which rally is on (0 …); as many as there are = the season is over */ rally: number;
  /** per rally, per stage that is over */ results: Result[][];
  /** seconds of penalty at the services, per rally */ late: number[];
  /** the service in front of the next stage is over */ served: boolean;
  /** the result of the rally has been looked at, or not yet */ podium: boolean;
  restarts: number; /** the clock of a stage runs: whoever closes the page now has left it */ running: boolean;
  wear: Wear; kept: Kept | null;
  /** the weather, per rally and stage. Missing = the season began before there was a dry road, it keeps the weather of the calendar */ sky?: Look[][];
}

export const PLAYER = 0, FIELD = RIVALS.length + 1;
const cut = (x: number) => Math.round(x * 100) / 100;

export function newSeason(car: CarId, level: LevelId, seed = Math.floor(Math.random() * 2 ** 31)): Season {
  return { v: 1, seed, car, level, cal: RALLIES.map(r => r.id), rally: 0, results: [[]], late: [0], served: false, podium: false, restarts: RESTARTS, running: false, wear: healthy(), kept: null, sky: forecast(i => chance(seed, i, 71)) };
}

// ---------------------------------------------------------------- where the season stands
export const ralliesOf = (S: Season): Rally[] => calendar(S.cal);
export const isOver = (S: Season) => S.rally >= ralliesOf(S).length;
export const rallyOf = (S: Season): Rally => { const all = ralliesOf(S); return all[Math.min(S.rally, all.length - 1)]; };
/** The stages of a rally with the weather that this season has. */
export const stagesOf = (S: Season, rally = Math.min(S.rally, ralliesOf(S).length - 1)): RallyStage[] => ralliesOf(S)[rally].stages.map((q, k) => ({ ...q, look: S.sky?.[rally][k] ?? q.look }));
/** Number of the next stage in the rally, from 0; as many as there are stages = the rally is over. */
export const stageAt = (S: Season) => S.results[S.rally]?.length ?? 0;
export function nextStage(S: Season): RallyStage | null { return isOver(S) ? null : stagesOf(S)[stageAt(S)] ?? null; }
/** The mechanics wait for a decision. */
export const inService = (S: Season) => !!nextStage(S)?.service && !S.served;

/** The times of the others on the next stage. */
export const rivalsNow = (S: Season): Driven[] => RIVALS.map((_, who) => rivalTime(S.seed, S.level, S.rally, stageAt(S), nextStage(S)!, who));
/** The one who is to be beaten there. */
export function leaderNow(S: Season): { who: number; time: number; splits: number[] } { const all = rivalsNow(S), who = all.reduce((b, t, i) => (t.time < all[b].time ? i : b), 0); return { who: who + 1, time: all[who].time, splits: all[who].splits }; }

// ---------------------------------------------------------------- the steps
export function begin(S: Season) { S.running = true; }
/** The slowest time that a stage can count with. */
const limit = (all: Driven[]) => cut(Math.max(...all.map(t => t.time)) + GIVEN_UP);
function close(S: Season, time: number | null) {
  const all = rivalsNow(S), most = limit(all); S.results[S.rally].push({ times: [time === null ? most : Math.min(cut(time), most), ...all.map(t => t.time)], ...(time === null ? { out: true as const } : {}) }); S.running = S.served = false; if (!nextStage(S)) S.podium = true;
}
/** The player has crossed the line in so many seconds, penalties included. */
export function finish(S: Season, time: number, D: Pick<Damage, 'dents' | 'fate' | 'bent' | 'leak' | 'jerks' | 'keep'>, before: Wear) {
  const km = metres(STAGES[nextStage(S)!.stage]) / 1000; S.wear = wearAfter(S.wear, before, read(D), D.jerks, km); S.kept = D.keep(); close(S, time);
}
/** The stage is begun again, or left. true = the player may go to the start once more; false = no restart is left, the stage counts as given up. The car is as it was before. */
export function leave(S: Season): boolean { if (!S.running) return true; S.running = false; if (S.restarts > 0) { S.restarts--; return true; } close(S, null); return false; }
/** The mechanics have done their work. */
export function serve(S: Season, jobs: Jobs) { S.late[S.rally] += late(S.wear, jobs); S.kept = mend(S.kept, jobs); S.wear = repaired(S.wear, jobs); S.served = true; }
/** On to the next rally, with a car that is like new. */
export function next(S: Season) { if (!S.podium) return; S.podium = S.served = S.running = false; S.rally++; S.restarts = RESTARTS; S.wear = healthy(); S.kept = null; if (!isOver(S)) { S.results.push([]); S.late.push(0); } }

// ---------------------------------------------------------------- tables
export interface Row { /** 0 = the player, then the rivals */ who: number; place: number; time: number; /** seconds behind the first */ gap: number; points: number }
/** Hundredths can be equal: then the one who was faster on the first stage where they differ stands in front. */
const byTime = (R: readonly Result[]) => (a: Row, b: Row) => a.time - b.time || R.reduce((d, r) => d || r.times[a.who] - r.times[b.who], 0) || a.who - b.who;
const ranked = (rows: Row[], order: (a: Row, b: Row) => number) => { rows.sort(order).forEach((r, i) => { r.place = i + 1; r.gap = cut(r.time - rows[0].time); }); return rows; };
const everyone = (time: (who: number) => number): Row[] => Array.from({ length: FIELD }, (_, who) => ({ who, place: 0, time: cut(time(who)), gap: 0, points: 0 }));
export const stageTable = (r: Result): Row[] => ranked(everyone(who => r.times[who]), byTime([r]));
/** The rally after so many stages, missing = after all that are over; with points as soon as it is over. */
export function rallyTable(S: Season, rally = S.rally, stages = S.results[rally].length): Row[] {
  const R = S.results[rally].slice(0, stages), rows = ranked(everyone(who => R.reduce((sum, r) => sum + r.times[who], who === PLAYER ? S.late[rally] : 0)), byTime(R));
  if (stages === ralliesOf(S)[rally].stages.length) { for (const r of rows) r.points = POINTS[r.place - 1] ?? 0; for (const p of stageTable(R[stages - 1])) rows.find(r => r.who === p.who)!.points += powerPoints(p, R[stages - 1]); } return rows;
}
/** Whoever has given up the Power Stage gets nothing for it. */
const powerPoints = (r: Row, of: Result) => r.who === PLAYER && of.out ? 0 : POWER[r.place - 1] ?? 0;
export const bonus = (S: Season, rally: number, who: number) => { const r = S.results[rally][ralliesOf(S)[rally].stages.length - 1]; return r ? powerPoints(stageTable(r).find(q => q.who === who)!, r) : 0; };

export interface Standing { who: number; place: number; points: number; /** how often first, second … */ places: number[]; /** points of every rally that is over */ each: number[] }
/** The championship: all rallies that are over. With equal points the one with more wins stands in front, then the one with more second places, and so on. */
export function championship(S: Season): Standing[] {
  const all: Standing[] = Array.from({ length: FIELD }, (_, who) => ({ who, place: 0, points: 0, places: Array(FIELD).fill(0), each: [] })), cal = ralliesOf(S);
  S.results.forEach((R, i) => { if (R.length === cal[i].stages.length) for (const r of rallyTable(S, i)) { const q = all[r.who]; q.points += r.points; q.each.push(r.points); q.places[r.place - 1]++; } });
  all.sort((a, b) => b.points - a.points || a.places.reduce((d, n, i) => d || b.places[i] - n, 0) || a.who - b.who).forEach((q, i) => { q.place = i + 1; }); return all;
}
/** Stages won by the player so far. */
export const stageWins = (S: Season) => S.results.flat().filter(r => !r.out && stageTable(r)[0].who === PLAYER).length;

// ---------------------------------------------------------------- the store of the browser
const KEY = 'trollvei84.career';
const num = (x: unknown, a = -1e9, b = 1e9): x is number => typeof x === 'number' && Number.isFinite(x) && x >= a && x <= b, list = (x: unknown, ok: (y: any) => boolean): x is any[] => Array.isArray(x) && x.every(ok), rows = (x: unknown, n: number) => list(x, r => list(r, q => num(q)) && r.length === n);
/** What was written, or null when it is damaged or comes from a calendar that is not known any more. */
export function parse(text: string | null): Season | null {
  try {
    const S = JSON.parse(text ?? 'null') as Season | null; if (!S || S.v !== 1 || !num(S.seed, 0, 2 ** 31) || !isCar(S.car) || !isLevel(S.level) || S.cal !== undefined && !(list(S.cal, id => RALLIES.some(r => r.id === id)) && S.cal.length && new Set(S.cal).size === S.cal.length)) return null;
    const cal = ralliesOf(S); if (!num(S.rally, 0, cal.length) || !Number.isInteger(S.rally) || !num(S.restarts, 0, RESTARTS)) return null;
    const n = Math.min(S.rally + 1, cal.length); if (!Array.isArray(S.results) || S.results.length !== n || !list(S.late, x => num(x, 0)) || S.late.length !== n) return null;
    for (let i = 0; i < n; i++) { const most = cal[i].stages.length; if (!list(S.results[i], r => list(r?.times, t => num(t, 1)) && r.times.length === FIELD) || S.results[i].length > most || i < S.rally && S.results[i].length !== most) return null; }
    if (!S.wear || !GROUPS.every(g => num(S.wear[g], 0, 1))) return null; const k = S.kept; if (k && !(rows(k.dents, 16) && rows(k.stars, 5) && rows(k.parts, 8) && k.parts.every(p => Number.isInteger(p[0]) && p[0] > 0 && p[0] < 32) && rows(k.bent, 3) && [0, 4].includes(k.bent.length) && num(k.leak, 0, 1))) return null;
    if (S.sky !== undefined && !(Array.isArray(S.sky) && S.sky.length === cal.length && cal.every((r, i) => Array.isArray(S.sky![i]) && S.sky![i].length === r.stages.length && r.stages.every((q, j) => looksOf(roadOf(q)).includes(S.sky![i][j]))))) return null;
    return { v: 1, seed: S.seed, car: S.car, level: S.level, ...(S.cal ? { cal: [...S.cal] } : {}), rally: S.rally, results: S.results.map(R => R.map(r => ({ times: [...r.times], ...(r.out ? { out: true as const } : {}) }))), late: [...S.late], served: !!S.served, podium: S.rally < cal.length && S.results[S.rally].length === cal[S.rally].stages.length, restarts: S.restarts, running: !!S.running, wear: { ...S.wear }, kept: k ? { dents: k.dents, stars: k.stars, parts: k.parts, bent: k.bent, leak: k.leak } : null, ...(S.sky ? { sky: S.sky.map(r => [...r]) } : {}) };
  } catch { return null; }
}
export function loadSeason(): Season | null { try { return parse(localStorage.getItem(KEY)); } catch { return null; } }
/** false = this browser keeps nothing, or its store is full */
export function saveSeason(S: Season | null): boolean { try { if (S) localStorage.setItem(KEY, JSON.stringify(S)); else localStorage.removeItem(KEY); return true; } catch { return false; } }
