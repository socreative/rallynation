/** Car and stage, as far as files go: which ones a choice needs, and which it takes in the place of others. No DOM. */
import { CARS, type CarSpec } from '../cars.ts';
import { STAGES, type StageSpec } from '../stages.ts';

export interface Choice { car: CarSpec; stage: StageSpec }

/** Files that only some cars or stages need. */
const SPECIAL = new Set([...Object.values(CARS), ...Object.values(STAGES)].flatMap(q => Object.values(q.files)));

/** The files of its own, by the name of the file that they take the place of (View in core/loader.ts). */
export const ownFiles = (c: Choice): Record<string, string> => ({ ...c.car.files, ...c.stage.files });
/** Does this choice need the file? */
export function needs(c: Choice): (file: string) => boolean { const own = ownFiles(c), mine = new Set(Object.values(own)); return f => !(f in own) && (mine.has(f) || !SPECIAL.has(f)); }
/** The files that `next` needs and `now` does not have. */
export function missing(now: Choice, next: Choice): (file: string) => boolean { const a = needs(now), b = needs(next); return f => b(f) && !a(f); }
