/** The stages that can be driven: one road, two directions. No DOM: tests read this too.
 *
 * Driven from its end, the road is another stage for everything that counts: s begins at 0 where the film's stage ends, d is to the right of the driver, start, splits and finish have the same numbers (Track.turned() in world/track.ts).
 * The picture knows nothing of it and goes on in the coordinates of the film. */
export type StageId = 'trollvei' | 'back';
export interface StageSpec { id: StageId; name: string; /** one line for the menu */ about: string; /** number in the rally */ number: number; /** from the end to the beginning */ back: boolean }

export const STAGES: Record<StageId, StageSpec> = {
  trollvei: { id: 'trollvei', name: 'Trollvei', about: 'Out of the rain into the evening sun', number: 7, back: false },
  back: { id: 'back', name: 'Trollvei reversed', about: 'Out of the sun into the rain', number: 8, back: true },
};

const KEY = 'trollvei84.stage';
export const isStage = (v: unknown): v is StageId => typeof v === 'string' && Object.hasOwn(STAGES, v);
/** The stage of the last visit. */
export function loadStageId(): StageId { try { const v = localStorage.getItem(KEY); return isStage(v) ? v : 'trollvei'; } catch { return 'trollvei'; } }
/** false = this browser keeps nothing */
export function saveStageId(id: StageId): boolean { try { localStorage.setItem(KEY, id); return true; } catch { return false; } }
