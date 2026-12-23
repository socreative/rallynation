/** The stages that can be driven: Trollvei and a road on the moor of Skye, both in both directions. No DOM: tests read this too.
 *
 * Driven from its end, the road is another stage for everything that counts: s begins at 0 where the film's stage ends, d is to the right of the driver, start, splits and finish have the same numbers (Track.turned() in world/track.ts).
 * The picture knows nothing of it and goes on in the coordinates of the film.
 *
 * Another road has its own data files (pipeline/skye) in the place of those of Trollvei. What the game must know about it besides is asked for by the name in the head of its track.pack (Track.roadId): weather, cameras, sound. */
export type StageId = 'trollvei' | 'back' | 'skye' | 'skyeback';
export type RoadId = 'trollvei' | 'skye';
export interface StageSpec { id: StageId; name: string; /** one line for the menu */ about: string; /** number in the rally */ number: number; /** the road that it lies on, and whether it is driven from the end to the beginning */ road: RoadId; back: boolean; /** its own data files, by the name of the file of Trollvei that they take the place of */ files: Record<string, string> }

/** The land of the second road. Sky, plants, the shapes of the litter and the materials of the roadside things are those of Trollvei. */
const SKYE: Record<string, string> = {
  ...Object.fromEntries(['track.pack', 'run.pack', 'road.pack', 'land.pack', 'scatter.pack', 'light.pack', 'ground_light.avif', 'props.pack', 'hills.pack', 'hills_color.avif', 'hills_shape.avif', 'hills_light.avif'].map(f => ['stage/' + f, 'skye/' + f])),
  'sky/evening.pack': 'skye/evening.pack', 'sun/sun.pack': 'skye/sun.pack', 'sun/volume.avif': 'skye/sun_volume.avif', 'sun/ground.avif': 'skye/sun_ground.avif',
};

export const STAGES: Record<StageId, StageSpec> = {
  trollvei: { id: 'trollvei', name: 'Trollvei', about: 'Out of the rain into the evening sun', number: 7, road: 'trollvei', back: false, files: {} },
  back: { id: 'back', name: 'Trollvei reversed', about: 'Out of the sun into the rain', number: 8, road: 'trollvei', back: true, files: {} },
  skye: { id: 'skye', name: 'Skye', about: 'Open moor under the mountains, hardly a tree', number: 9, road: 'skye', back: false, files: SKYE },
  skyeback: { id: 'skyeback', name: 'Skye reversed', about: 'The evening sun behind you, the mountains ahead', number: 10, road: 'skye', back: true, files: SKYE },
};

/** The stage of a road that is driven this way. */
export const stageOf = (road: RoadId, back: boolean): StageId => Object.values(STAGES).find(q => q.road === road && q.back === back)!.id;

const KEY = 'trollvei84.stage';
export const isStage = (v: unknown): v is StageId => typeof v === 'string' && Object.hasOwn(STAGES, v);
/** The stage of the last visit. */
export function loadStageId(): StageId { try { const v = localStorage.getItem(KEY); return isStage(v) ? v : 'trollvei'; } catch { return 'trollvei'; } }
/** false = this browser keeps nothing */
export function saveStageId(id: StageId): boolean { try { localStorage.setItem(KEY, id); return true; } catch { return false; } }
