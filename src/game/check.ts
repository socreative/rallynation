/** Drives a recorded run again and tells what it was worth. Runs in the browser and on a server; needs the two files of the stage (track.pack, run.pack), no graphics. */
import type { RunResult } from '../types.ts';
import { DEFAULT_SETTINGS } from '../types.ts';
import type { CarSpec } from '../cars.ts';
import { STAGES } from '../stages.ts';
import type { Track } from '../world/track.ts';
import { DT } from '../physics/params.ts';
import { Game } from './game.ts';
import { carOf, read, type Recorded } from './record.ts';

export type Checked = { ok: true; result: RunResult; /** the game in front of its time card: game.replay() shows the run, game.tape has the car 60 times a second */ game: Game } | { ok: false; why: 'unreadable' | 'other physics' | 'countdown' | 'no finish' };

/** Two countdowns exist, in steps. */
const COUNTDOWNS = [5, 3].map(s => Math.round(s / DT));

/** `road` = the road as its data has it; which of its stages was driven is found out by the number of the run. `text` = RunResult.record. The time in the answer is the one that counts, whatever the sender says. */
export function checkRun(road: Track, text: string): Checked {
  let track = road, car: CarSpec | null = null; const r: Recorded | null = read(text); if (!r) return { ok: false, why: 'unreadable' }; for (const q of Object.values(STAGES)) if (!car && q.road === road.roadId) car = carOf(track = road.on(q), r.physics); if (!car) return { ok: false, why: 'other physics' }; if (!COUNTDOWNS.includes(r.countdown)) return { ok: false, why: 'countdown' };
  const g = new Game(track, null, { ...DEFAULT_SETTINGS, steeringHelp: r.mode.help, gearbox: r.mode.gearbox }, car); g.counts = false; g.again(r); const q = g.hud.result; return g.phase === 'finish' && q ? { ok: true, result: { ...q, driver: 'player', record: text }, game: g } : { ok: false, why: 'no finish' };
}
