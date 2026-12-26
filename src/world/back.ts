/** What was put up for the race stands where the stage begins and ends, and not where the data of the road has it: start boards, yellow warning, finish with its tape and the stop board go to the same places as the driver counts them, on the same side of his road.
 *  That is so when the road is driven from its end to its beginning, and when a stage is only a part of it. */
import type { RoadId } from '../stages.ts';
import type { Stretch } from './course.ts';
import type { Track } from './track.ts';

/** These solids of track.pack belong to the race and not to the road (pipeline/stage/race.py). On all roads they are the same things in the same order; test/back.test.ts compares them. */
export const RACE: Record<RoadId, { from: number; to: number }> = { trollvei: { from: 10104, to: 10121 }, skye: { from: 1106, to: 1123 }, quiraing: { from: 2189, to: 2206 }, kuusijarvi: { from: 10648, to: 10665 }, pitkaharju: { from: 21658, to: 21675 }, worbarrow: { from: 1585, to: 1602 }, hive: { from: 793, to: 810 }, winspit: { from: 1838, to: 1855 }, ravneskar: { from: 13122, to: 13139 }, vinterskar: { from: 10705, to: 10722 } };
export const ofRace = (T: Track, solid: number) => solid >= RACE[T.roadId].from && solid < RACE[T.roadId].to;

/** Where something of the race that stands at x, y goes. x, y = its new place; z = how much higher the ground is there; sin, cos of its turn, clockwise; s, d = the new place in the coordinates of the data. */
export interface Moved { x: number; y: number; z: number; sin: number; cos: number; s: number; d: number }
/** How far the things at the place s of the data move along the road, as the driver counts: those of the start with the beginning of the stretch, those of the finish with its end. */
export const shiftOf = (T: Track, s: number, w: Stretch) => (s > T.length / 2 ? w.to - T.length : w.from);
/** `T` = the track as the data has it. */
export function movedTo(T: Track, x: number, y: number, w: Stretch): Moved {
  const p = T.project(x, y), q = p.s + shiftOf(T, p.s, w), s = w.back ? T.length - q : q, d = w.back ? -p.d : p.d, to = T.toWorld(s, d), a = T.sample(s).heading + (w.back ? Math.PI : 0) - T.sample(p.s).heading; return { x: to.x, y: to.y, z: to.z - T.height(p.s, p.d), sin: Math.sin(a), cos: Math.cos(a), s, d };
}
