/** The stretch of a road that a stage drives: the whole road or a part of it, in one of the two directions. No DOM, nothing of the game.
 *
 * All numbers are metres as the driver counts them: from the end of the road where he begins, also when the stage begins in the middle. Every stage has the same lead and the same room to stop, so boards and tape stand where the driver knows them. */
export interface Stretch { back: boolean; from: number; to: number }
export interface Course extends Stretch { /** place of the car (its middle) at the start */ start: number; /** where the clock stops */ finish: number; /** times are taken here on the way */ splits: number[] }

/** From the beginning of the stretch to the start line, and from the finish to its end: that much is left to brake. */
export const LEAD = 10, ROOM = 104;
/** Split times are taken at these fractions of the stretch (401, 802 and 1203 m on the first two roads). */
export const SPLITS = [.25, .5, .75];

export const courseOf = (from: number, to: number, back = false): Course => ({ back, from, to, start: from + LEAD, finish: to - ROOM, splits: SPLITS.map(q => from + q * (to - from)) });
/** `part` = from … to in the metres of the road, as its data has them; missing = all of it. */
export const stretchOf = (length: number, back: boolean, part?: readonly [number, number]): Course => part ? back ? courseOf(length - part[1], length - part[0], true) : courseOf(part[0], part[1]) : courseOf(0, length, back);
/** Metres between start and finish. */
export const wayOf = (c: Stretch) => c.to - c.from - LEAD - ROOM;
