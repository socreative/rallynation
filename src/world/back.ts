/** The road driven from its end to its beginning: what was put up for the race has to change ends. Start boards, yellow warning, finish with its tape and the stop board go to the same s and d as before, counted from the other end. */
import type { Track } from './track.ts';

/** These solids of track.pack belong to the race and not to the road (pipeline/stage/race.py). */
export const RACE = { from: 10104, to: 10121 };
export const ofRace = (solid: number) => solid >= RACE.from && solid < RACE.to;

/** Where something of the race that stands at x, y goes. x, y = its new place; z = how much higher the ground is there; sin, cos of its turn, clockwise; s, d = the new place in the coordinates of the film. */
export interface Moved { x: number; y: number; z: number; sin: number; cos: number; s: number; d: number }
/** `T` = the track as the film has it. */
export function movedTo(T: Track, x: number, y: number): Moved {
  const p = T.project(x, y), s = T.length - p.s, d = -p.d, w = T.toWorld(s, d), a = T.sample(s).heading + Math.PI - T.sample(p.s).heading; return { x: w.x, y: w.y, z: w.z - T.height(p.s, p.d), sin: Math.sin(a), cos: Math.cos(a), s, d };
}
