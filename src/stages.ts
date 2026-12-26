/** The stages that can be driven, and the roads and places that they belong to. No DOM: tests read this too.
 *
 * A stage is a road, a direction, and sometimes only a part of the road (world/course.ts). Driven from its end, the road is another stage for everything that counts: s begins at 0 where the data ends, d is to the right of the driver (Track.on() in world/track.ts).
 * The picture knows nothing of it and goes on in the coordinates of the data.
 *
 * Another road has its own data files (pipeline/skye) in the place of those of Trollvei. What the game must know about it besides is asked for by the name in the head of its track.pack (Track.roadId): weather, cameras, sound. */
import { stretchOf, wayOf } from './world/course.ts';

export type RoadId = 'trollvei' | 'skye' | 'quiraing' | 'kuusijarvi' | 'pitkaharju' | 'worbarrow' | 'hive' | 'winspit' | 'ravneskar' | 'vinterskar';
export type PlaceId = 'norway' | 'skye' | 'finland' | 'dorset';
export type StageId = 'trollvei' | 'back' | 'skye' | 'skyeback' | 'quiraing' | 'quiraingback' | 'staffin' | 'staffinback' | 'flodigarry' | 'flodigarryback' | 'kuusijarvi' | 'kuusijarviback' | 'pitkaharju' | 'pitkaharjuback' | 'koivuranta' | 'koivurantaback' | 'karhunmaki' | 'karhunmakiback' | 'worbarrow' | 'worbarrowback' | 'hive' | 'hiveback' | 'winspit' | 'winspitback' | 'ravneskar' | 'ravneskarback' | 'langvik' | 'langvikback' | 'femsvingen' | 'femsvingenback' | 'vinterskar' | 'vinterskarback' | 'rimvik' | 'rimvikback' | 'kvitsvingen' | 'kvitsvingenback';

/** Where a rally is held. */
export interface PlaceSpec { id: PlaceId; name: string; /** one line for the menu */ about: string }
export const PLACES: Record<PlaceId, PlaceSpec> = {
  norway: { id: 'norway', name: 'Norway', about: 'Dark forest, a fjord, hairpins over the mountain' },
  skye: { id: 'skye', name: 'Isle of Skye', about: 'Open moor under the mountains, hardly a tree' },
  finland: { id: 'finland', name: 'Finland', about: 'Fast gravel through a summer forest' },
  dorset: { id: 'dorset', name: 'Dorset', about: 'White cliffs, golden sand, a quarry by the sea' },
};

export interface RoadSpec { id: RoadId; place: PlaceId; /** metres, as in its track.pack */ length: number; /** goes into the fingerprints of its stages (game/record.ts): only for a road on which two of them came out the same */ salt?: number; /** open land: hills in the distance, another air */ moor: boolean; /** for the ear: how open the land is, 1 = no wood that answers; or that at some s of its data, in between a straight line; missing = Trollvei, of which the sound knows every metre */ open?: number | readonly (readonly [s: number, open: number])[]; /** rock over the road from s to s: no rain, the lamps are on */ tunnel?: readonly [number, number]; /** gravel in a green summer wood instead of tarmac in autumn: another surface, dust */ gravel?: boolean; /** a track over the beach: loose like gravel, but sand, and the sea beside it is deep */ sand?: boolean; /** through a quarry: white gravel */ quarry?: boolean; /** along a fjord and over the fell, in autumn: the wood ends on the way */ fell?: boolean; /** in winter: packed snow under the wheels, banks that a car can lean on, nothing ever wet */ snow?: boolean; /** a clear day is the usual one there, and the road is dry as long as it does not rain */ summer?: boolean; /** its own data files, by the name of the file of Trollvei that they take the place of */ files: Record<string, string> }
/** The land of a road on the moor. Sky, plants, the shapes of the litter and the materials of the roadside things are those of Trollvei. */
const moor = (dir: string): Record<string, string> => ({
  ...Object.fromEntries(['track.pack', 'run.pack', 'road.pack', 'land.pack', 'scatter.pack', 'light.pack', 'ground_light.avif', 'props.pack', 'hills.pack', 'hills_color.avif', 'hills_shape.avif', 'hills_light.avif'].map(f => ['stage/' + f, dir + f])),
  'sky/evening.pack': dir + 'evening.pack', 'sun/sun.pack': dir + 'sun.pack', 'sun/volume.avif': dir + 'sun_volume.avif', 'sun/ground.avif': dir + 'sun_ground.avif',
});
/** The same without hills: a wood hides what lies behind it. */
const wood = (dir: string): Record<string, string> => Object.fromEntries(Object.entries(moor(dir)).filter(([f]) => !f.startsWith('stage/hills')));
/** The same mountains stand around the road in winter; the snow on them is a matter of the shader. */
const FELL_HILLS = Object.fromEntries(['hills.pack', 'hills_color.avif', 'hills_shape.avif', 'hills_light.avif'].map(f => ['stage/' + f, 'ravneskar/' + f]));
export const ROADS: Record<RoadId, RoadSpec> = {
  trollvei: { id: 'trollvei', place: 'norway', length: 1604, moor: false, files: {} },
  skye: { id: 'skye', place: 'skye', length: 1604, moor: true, open: 1, files: moor('skye/') },
  quiraing: { id: 'quiraing', place: 'skye', length: 3208, moor: true, open: 1, files: moor('quiraing/') },
  kuusijarvi: { id: 'kuusijarvi', place: 'finland', length: 1604, moor: false, open: .35, gravel: true, summer: true, files: wood('kuusijarvi/') },
  pitkaharju: { id: 'pitkaharju', place: 'finland', length: 3208, moor: false, open: .35, gravel: true, summer: true, files: wood('pitkaharju/') },
  worbarrow: { id: 'worbarrow', place: 'dorset', length: 1604, moor: true, open: 1, summer: true, files: moor('worbarrow/') },
  hive: { id: 'hive', place: 'dorset', length: 1604, moor: true, open: 1, gravel: true, sand: true, summer: true, files: moor('hive/') },
  winspit: { id: 'winspit', place: 'dorset', length: 1604, moor: true, open: 1, gravel: true, quarry: true, summer: true, files: moor('winspit/') },
  ravneskar: { id: 'ravneskar', place: 'norway', length: 3208, moor: true, open: [[0, .6], [690, .55], [712, .05], [772, .05], [794, .55], [1000, .5], [1150, .3], [1600, .3], [2050, .7], [2400, 1], [3208, 1]], tunnel: [717, 767], fell: true, salt: 2, summer: true, files: moor('ravneskar/') },
  vinterskar: { id: 'vinterskar', place: 'norway', length: 3208, moor: true, open: [[0, .6], [690, .55], [712, .05], [772, .05], [794, .55], [1000, .5], [1150, .3], [1600, .3], [2050, .7], [2400, 1], [3208, 1]], tunnel: [717, 767], fell: true, snow: true, salt: 1, summer: true, gravel: true, files: { ...moor('vinterskar/'), ...FELL_HILLS } },
};

export interface StageSpec {
  id: StageId; name: string; /** one line for the menu */ about: string; /** number in the rally */ number: number;
  /** the road that it lies on, whether it is driven from the end to the beginning, and which part of it: from … to in the metres of its data, missing = all of it */ road: RoadId; back: boolean; part?: readonly [number, number];
  /** those of its road */ files: Record<string, string>;
}
const stage = (id: StageId, name: string, about: string, number: number, road: RoadId, back: boolean, part?: readonly [number, number]): StageSpec => ({ id, name, about, number, road, back, ...(part ? { part } : {}), files: ROADS[road].files });
/** The two halves of a long road. They overlap in the middle: the end of the one is the room to brake of the other. */
const NEAR = [0, 1640] as const, FAR = [1568, 3208] as const;
export const STAGES: Record<StageId, StageSpec> = {
  trollvei: stage('trollvei', 'Trollvei', 'Out of the rain into the evening sun', 7, 'trollvei', false),
  back: stage('back', 'Trollvei reversed', 'Out of the sun into the rain', 8, 'trollvei', true),
  skye: stage('skye', 'Skye', 'The old moor road, with a jump over the brow', 9, 'skye', false),
  skyeback: stage('skyeback', 'Skye reversed', 'The evening sun behind you, the mountains ahead', 10, 'skye', true),
  quiraing: stage('quiraing', 'Quiraing', 'The long one: along the loch and over the pass', 11, 'quiraing', false),
  quiraingback: stage('quiraingback', 'Quiraing reversed', 'Over the pass first, then flat out for the loch', 12, 'quiraing', true),
  staffin: stage('staffin', 'Staffin', 'Fast and wide along the loch', 13, 'quiraing', false, NEAR),
  staffinback: stage('staffinback', 'Staffin reversed', 'Down from the hill to the loch', 14, 'quiraing', true, NEAR),
  flodigarry: stage('flodigarry', 'Flodigarry', 'Hairpins up to the pass and down again', 15, 'quiraing', false, FAR),
  flodigarryback: stage('flodigarryback', 'Flodigarry reversed', 'The pass from its other side, into the light', 16, 'quiraing', true, FAR),
  kuusijarvi: stage('kuusijarvi', 'Kuusijärvi', 'Flat out on gravel, two jumps', 17, 'kuusijarvi', false),
  kuusijarviback: stage('kuusijarviback', 'Kuusijärvi reversed', 'The same jumps from their other side', 18, 'kuusijarvi', true),
  pitkaharju: stage('pitkaharju', 'Pitkäharju', 'The long one: birch meadows, then the ridge, four jumps', 19, 'pitkaharju', false),
  pitkaharjuback: stage('pitkaharjuback', 'Pitkäharju reversed', 'The ridge first, then flat out through the meadow', 20, 'pitkaharju', true),
  koivuranta: stage('koivuranta', 'Koivuranta', 'Fast bends through a birch meadow', 21, 'pitkaharju', false, NEAR),
  koivurantaback: stage('koivurantaback', 'Koivuranta reversed', 'Off the big jump and down to the meadow', 22, 'pitkaharju', true, NEAR),
  karhunmaki: stage('karhunmaki', 'Karhunmäki', 'Tighter, up and down, with the highest crest', 23, 'pitkaharju', false, FAR),
  karhunmakiback: stage('karhunmakiback', 'Karhunmäki reversed', 'Two jumps early, then the dark wood', 24, 'pitkaharju', true, FAR),
  worbarrow: stage('worbarrow', 'Worbarrow', 'Along the edge of the chalk, the sea on your right', 25, 'worbarrow', false),
  worbarrowback: stage('worbarrowback', 'Worbarrow reversed', 'Down into the bays, the sea on your left', 26, 'worbarrow', true),
  hive: stage('hive', 'Hive Beach', 'Flat out over wet sand, the waves on your left', 27, 'hive', false),
  hiveback: stage('hiveback', 'Hive Beach reversed', 'Over the dunes first, then along the golden cliffs', 28, 'hive', true),
  winspit: stage('winspit', 'Winspit', 'Down into the white quarry, past the pool, out to the cliffs', 29, 'winspit', false),
  winspitback: stage('winspitback', 'Winspit reversed', 'From the cliffs into the quarry, then the long climb out', 30, 'winspit', true),
  ravneskar: stage('ravneskar', 'Ravneskar', 'The long one: along the fjord, then five hairpins to the pass', 31, 'ravneskar', false),
  ravneskarback: stage('ravneskarback', 'Ravneskar reversed', 'Down the mountain, then flat out beside the water', 32, 'ravneskar', true),
  langvik: stage('langvik', 'Langvik', 'Along the fjord and through the rock', 33, 'ravneskar', false, NEAR),
  langvikback: stage('langvikback', 'Langvik reversed', 'Out of the wood and down to the water', 34, 'ravneskar', true, NEAR),
  femsvingen: stage('femsvingen', 'Femsvingen', 'Five hairpins from the last trees to the pass', 35, 'ravneskar', false, FAR),
  femsvingenback: stage('femsvingenback', 'Femsvingen reversed', 'Off the pass and down, braking all the way', 36, 'ravneskar', true, FAR),
  vinterskar: stage('vinterskar', 'Vinterskar', 'The mountain road in winter: packed snow between high banks', 37, 'vinterskar', false),
  vinterskarback: stage('vinterskarback', 'Vinterskar reversed', 'Down through the snow to the frozen fjord', 38, 'vinterskar', true),
  rimvik: stage('rimvik', 'Rimvik', 'White trees, the frozen fjord and ice in the tunnel', 39, 'vinterskar', false, NEAR),
  rimvikback: stage('rimvikback', 'Rimvik reversed', 'Out of the white wood and along the ice', 40, 'vinterskar', true, NEAR),
  kvitsvingen: stage('kvitsvingen', 'Kvitsvingen', 'Five hairpins between banks as high as the bonnet', 41, 'vinterskar', false, FAR),
  kvitsvingenback: stage('kvitsvingenback', 'Kvitsvingen reversed', 'Down from the pass, sliding from bank to bank', 42, 'vinterskar', true, FAR),
};

/** The stage that is the whole road, driven this way. */
export const stageOf = (road: RoadId, back: boolean): StageId => Object.values(STAGES).find(q => q.road === road && q.back === back && !q.part)!.id;
export const placeOf = (s: StageSpec): PlaceSpec => PLACES[ROADS[s.road].place];
export const stagesIn = (place: PlaceId): StageSpec[] => Object.values(STAGES).filter(s => ROADS[s.road].place === place);
/** The menu's way to the stages: one entry per country, and one of its own for its roads under snow, or the list would not fit on the page. */
export interface Group { name: string; about: string; stages: StageSpec[] }
export const GROUPS: readonly Group[] = Object.values(PLACES).flatMap(q => { const all = stagesIn(q.id), snow = all.filter(s => ROADS[s.road].snow); return [{ name: q.name, about: q.about, stages: all.filter(s => !snow.includes(s)) }, ...(snow.length ? [{ name: q.name + ' in winter', about: 'The mountain road under snow, and studs in the tyres', stages: snow }] : [])]; });
/** Metres between start and finish. */
export const metres = (s: StageSpec) => wayOf(stretchOf(ROADS[s.road].length, s.back, s.part));

const KEY = 'trollvei84.stage';
export const isStage = (v: unknown): v is StageId => typeof v === 'string' && Object.hasOwn(STAGES, v);
/** The stage of the last visit. */
export function loadStageId(): StageId { try { const v = localStorage.getItem(KEY); return isStage(v) ? v : 'trollvei'; } catch { return 'trollvei'; } }
/** false = this browser keeps nothing */
export function saveStageId(id: StageId): boolean { try { localStorage.setItem(KEY, id); return true; } catch { return false; } }
