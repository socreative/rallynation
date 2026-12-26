/** Plan of the stage: weather along the road, pace notes. Start, finish and splits: src/world/course.ts. */
import { ROADS, type RoadId } from '../stages.ts';
import type { Weather } from '../types.ts';
import { centrePoint, type Track } from '../world/track.ts';
import { curve } from './mat.ts';

// ---------------------------------------------------------------- weather
type Curve = readonly (readonly [s: number, v: number])[];
/** Weather along a road, over the metres of its data. Each road has two suns, one after the other: `late` = from here on the second one, which stands in the west and brings the evening sky. They change behind closed clouds.
 *  suns: azimuth and elevation in degrees. The azimuth of a second sun is smaller than -58, that of a first one is not (src/app/frame.ts); pipeline/skye has the same numbers for its hills and its light. */
interface Air { sun: Curve; rain: Curve; fog: Curve; late: number; suns: readonly [readonly [number, number], readonly [number, number]] }
const RAD = Math.PI / 180;
const AIR: Record<RoadId, Air> = {
  /** The film: closed clouds and rain; a first hole in the clouds behind the dark wood (hero shot), a second one, lower and warmer, over the open land at the end, where the rain has stopped. */
  trollvei: {
    sun: [[395, 0], [471, .75], [540, 1], [600, 1], [670, 0], [1085, 0], [1175, 1], [1604, 1]], fog: [[0, 1], [300, 1.1], [360, 1.35], [420, 1.25], [500, 1], [1604, 1]], late: 850, suns: [[-41, 9], [-76.5, 6.9]],
    rain: [[0, .80], [60, .92], [230, .86], [300, .62], [420, .70], [470, .60], [560, .34], [690, .45], [760, .85], [1040, .80], [1130, .42], [1200, .14], [1255, 0], [1604, 0]],
  },
  /** A shower that has just gone by, the first sun through the holes in the clouds, a second shower on the high moor, and then the evening over the sea.
   *  The first sun stands behind the driver, in the south-west, and lights the hills; the second one in the west, beside the end of the ridge. */
  skye: {
    sun: [[0, .25], [60, .85], [150, 1], [420, 1], [520, .55], [610, 1], [700, .8], [780, 0], [880, 0], [990, 1], [1604, 1]], fog: [[0, 1]], late: 850, suns: [[212, 13], [-100, 8]],
    rain: [[0, .12], [90, 0], [620, 0], [720, .22], [800, .42], [900, .3], [1000, .05], [1060, 0], [1604, 0]],
  },
  /** Bright along the loch with one cloud in between, rain where the road begins to climb, the evening on the pass and behind it. */
  quiraing: {
    sun: [[0, .9], [420, 1], [560, .45], [700, 1], [1240, 1], [1420, .5], [1560, 0], [1800, 0], [1960, 1], [2460, 1], [2580, .5], [2700, 1], [3208, 1]], fog: [[0, 1]], late: 1690, suns: [[212, 13], [-100, 8]],
    rain: [[0, 0], [1300, 0], [1440, .18], [1580, .45], [1760, .38], [1900, .1], [1980, 0], [3208, 0]],
  },
  /** A clear summer day, the sun ahead on the right: one sky and one sun from start to finish. */
  kuusijarvi: { sun: [[0, 1]], fog: [[0, .7]], late: 0, suns: [[28, 36], [28, 36]], rain: [[0, 0]] },
  pitkaharju: { sun: [[0, 1]], fog: [[0, .7]], late: 0, suns: [[28, 36], [28, 36]], rain: [[0, 0]] },
  /** The same over the sea, the sun behind the driver on his right: it lights the cliffs ahead. */
  worbarrow: { sun: [[0, 1]], fog: [[0, .75]], late: 0, suns: [[130, 42], [130, 42]], rain: [[0, 0]] },
  /** On the beach it is afternoon: the sun stands over the sea and lights the cliffs on the other side. */
  hive: { sun: [[0, 1]], fog: [[0, .75]], late: 0, suns: [[238, 31], [238, 31]], rain: [[0, 0]] },
  /** In the quarry the sun stands high over the sea: the walls behind the road are lit, those before the sea lie in their own shadow. */
  winspit: { sun: [[0, 1]], fog: [[0, .75]], late: 0, suns: [[214, 43], [214, 43]], rain: [[0, 0]] },
  /** A cold clear day in October: the sun stands low in the south-west and lights the walls ahead. */
  ravneskar: { sun: [[0, 1]], fog: [[0, .6]], late: 0, suns: [[214, 27], [214, 27]], rain: [[0, 0]] },
  /** The same in March: a cold clear day, everything white. */
  vinterskar: { sun: [[0, 1]], fog: [[0, .6]], late: 0, suns: [[214, 27], [214, 27]], rain: [[0, 0]] },
};
/** Another day on the same road: as the road has it, dry, a storm, fog, or the evening from the start. The player chooses one in the menu, a rally has one for each stage (src/career). On a dry day the car has other tyres' numbers (onDry() of src/cars.ts), between the others only picture and sound differ. */
export type Look = 'own' | 'dry' | 'storm' | 'fog' | 'dusk';
export const LOOKS: Record<Look, { name: string; about: string }> = {
  own: { name: 'Changing skies', about: 'Showers and holes in the clouds' }, dry: { name: 'Dry', about: 'The road has dried: more grip, later braking' }, storm: { name: 'Storm', about: 'Heavy rain, hardly any light' }, fog: { name: 'Fog', about: 'The road comes out of nothing' }, dusk: { name: 'Evening', about: 'Low sun from start to finish' },
};
/** What the same words mean on gravel in summer: there the road is dry as long as it does not rain. */
const ON_GRAVEL: Partial<typeof LOOKS> = { own: { name: 'Summer day', about: 'Dry gravel and dust in the sun' }, storm: { name: 'Rain', about: 'Wet gravel, water in the holes' }, fog: { name: 'Morning mist', about: 'Damp gravel, the wood fades away' } };
/** And on tarmac above the sea. */
const ON_DOWNS: Partial<typeof LOOKS> = { own: { name: 'Summer day', about: 'Dry road, blue sky over the sea' }, storm: { name: 'Rain', about: 'Rain from the sea on a wet road' }, fog: { name: 'Sea mist', about: 'Wet road, the cliffs are gone' } };
/** And on the beach. */
const ON_SAND: Partial<typeof LOOKS> = { own: { name: 'Summer day', about: 'Dry sand, firm near the water, deep in the dunes' }, storm: { name: 'Rain', about: 'Rain from the sea, dark wet sand' }, fog: { name: 'Sea mist', about: 'Damp sand, the cliffs are gone' } };
/** And in the quarry. */
const IN_QUARRY: Partial<typeof LOOKS> = { own: { name: 'Summer day', about: 'Dry white gravel, dust hangs in the pit' }, storm: { name: 'Rain', about: 'Wet stone, white mud, water in the holes' }, fog: { name: 'Sea mist', about: 'Damp gravel, the walls come out of nothing' } };
/** And in the mountains. */
const ON_FELL: Partial<typeof LOOKS> = { own: { name: 'Clear day', about: 'Cold air, dry road, snow on the peaks' }, storm: { name: 'Storm', about: 'Heavy rain on the mountain, a wet road' }, fog: { name: 'Fog', about: 'The clouds hang on the pass, a wet road' } };
/** And on the same mountains in winter. */
const ON_SNOW: Partial<typeof LOOKS> = { own: { name: 'Winter day', about: 'Cold and clear, hard snow, studs in the tyres' }, storm: { name: 'Snowfall', about: 'Thick flakes and fresh snow: less grip, longer slides' }, fog: { name: 'White fog', about: 'Fresh snow, and the road runs into the white' } };
export const lookText = (road: RoadId, look: Look) => (ROADS[road].summer && (ROADS[road].snow ? ON_SNOW : ROADS[road].fell ? ON_FELL : ROADS[road].quarry ? IN_QUARRY : ROADS[road].sand ? ON_SAND : ROADS[road].gravel ? ON_GRAVEL : ON_DOWNS)[look]) || LOOKS[look];
/** The evening is a matter of open land: in the wood its light is baked for the last part of the road alone. In summer the usual day is the dry one. */
export const looksOf = (road: RoadId): Look[] => ROADS[road].summer ? ['own', 'storm', 'fog'] : ROADS[road].moor ? ['own', 'dry', 'storm', 'fog', 'dusk'] : ['own', 'dry', 'storm', 'fog'];
export const isLook = (v: unknown): v is Look => typeof v === 'string' && Object.hasOwn(LOOKS, v);
/** Is the road dry on such a day? */
export const isDry = (look: Look, road: RoadId) => look === 'dry' || (look === 'own' && !!ROADS[road].summer);
/** Fog of a foggy day and of a storm. On the moor the eye reaches so much farther that the same picture needs other numbers. */
const THICK = { storm: [1.5, 14], fog: [8.5, 95] }, /** falling snow hides more than rain, and it does not get dark */ SNOWING = { thick: 34, fog: 80, sky: .86 };
export const newWeather = (): Weather => ({ rain: .8, sun: 0, sunAzimuth: -41 * RAD, sunElevation: 9 * RAD, fog: 1, sky: 1, wet: 1, dark: 0 });
/** s along the road as its data has it (Track.origin) */
export function weatherAt(s: number, o: Weather, road: RoadId = 'trollvei', look: Look = 'own') {
  const A = AIR[road], late = s > A.late || look === 'dusk', [azimuth, elevation] = A.suns[late ? 1 : 0], moor = ROADS[road].moor ? 1 : 0, slow = .5 + .5 * Math.sin(s / 97) * Math.sin(s / 41 + 1);
  o.wet = isDry(look, road) || ROADS[road].snow ? 0 : 1; o.sun = curve(A.sun, s); o.rain = curve(A.rain, s); o.fog = curve(A.fog, s); o.sky = 1; o.sunAzimuth = azimuth * RAD; o.sunElevation = elevation * RAD;
  if (look === 'storm') { o.sun = 0; o.rain = .78 + .22 * slow; o.fog *= THICK.storm[moor] * (.8 + .4 * slow); o.sky = .72; }
  else if (look === 'fog') { o.sun = 0; o.rain = .06; o.fog *= THICK.fog[moor] * (.75 + .5 * slow); o.sky = .94; }
  else if (look === 'dry') { o.rain = 0; o.fog = .6 * Math.min(o.fog, 1); }
  else if (look === 'dusk') { o.sun = .7 + .3 * slow; o.rain = 0; }
  if (ROADS[road].snow && o.sun === 0) { o.fog *= look === 'storm' ? SNOWING.thick / THICK.storm[1] : SNOWING.fog / THICK.fog[1]; if (look === 'storm') o.sky = SNOWING.sky; else o.rain = .16; }
  // under the rock it does not rain, and fog hangs only before the mouths
  const T = ROADS[road].tunnel; o.dark = 0; if (T) { const deep = Math.min(s - T[0], T[1] - s), k = Math.min(Math.max(deep / 6, 0), 1); o.rain *= 1 - k; o.fog *= 1 - .3 * k; o.dark = deep > -14 ? 1 : 0; }
}

// ---------------------------------------------------------------- pace notes
export interface Note {
  /** where the corner begins and ends */
  s0: number; s1: number;
  /** 1 = hairpin … 6 = nearly flat; 0 = no corner (jump, water) */
  grade: number; side: number; radius: number; text: string;
}
/** Radius below which a corner gets a grade; the same table as the map of the interface (src/ui/map.ts). */
const GRADES = [[52, 1], [70, 2], [92, 3], [135, 4], [205, 5]] as const;
const gradeOf = (r: number) => { for (const [a, g] of GRADES) if (r < a) return g; return 6; };

/** Reads the road like a co-driver: every stretch with a clear bend becomes a corner, graded by its tightest radius. */
export function paceNotes(track: Track): Note[] {
  const P = centrePoint(), ds = 1, n = Math.floor(track.length / ds), k = new Float64Array(n), z = new Float64Array(n), out: Note[] = []; for (let i = 0; i < n; i++) { track.sample(i * ds, P); k[i] = P.curvature; z[i] = track.profile(i * ds); }
  for (let i = 0; i < n;) {
    const limit = 1 / 420; if (Math.abs(k[i]) < limit) { i++; continue; } const side = Math.sign(k[i]); let j = i, turn = 0, top = 0; while (j < n && k[j] * side > limit * .7) { turn += Math.abs(k[j]) * ds; top = Math.max(top, Math.abs(k[j])); j++; }
    if (turn > .10) {
      // begin and end where a third of the tightest curvature is reached
      let a = i, b = j - 1; while (a < b && Math.abs(k[a]) < top / 3) a++; while (b > a && Math.abs(k[b]) < top / 3) b--; const R = 1 / top, /* a tight bend that does not turn the car round is no hairpin */ grade = Math.max(gradeOf(R), turn < 1.5 ? 2 : 1), mean = (p: number, q: number) => { let m = 0, c = 0; for (let e = p; e < q; e++) { m += Math.abs(k[e]); c++; } return m / Math.max(c, 1); };
      let text = grade === 1 ? `hairpin ${side < 0 ? 'left' : 'right'}` : `${grade} ${side < 0 ? 'left' : 'right'}`; if (b - a > 82) text += ' long'; if (mean(a + (b - a) * .6 | 0, b) > 1.25 * mean(a, a + (b - a) * .4 | 0)) text += ' tightens'; else if (mean(a + (b - a) * .6 | 0, b) < .72 * mean(a, a + (b - a) * .4 | 0)) text += ' opens';
      out.push({ s0: a * ds, s1: b * ds, grade, side, radius: R, text });
    } i = j;
  }
  // what else a driver wants to hear
  const jumps: number[] = track.meta.jumps ?? (track.meta.jump ? [track.meta.jump] : []); for (const at of jumps) out.push({ s0: at - 6, s1: at + 6, grade: 0, side: 0, radius: 0, text: 'jump, stay straight' });
  const over = (s0: number, s1: number) => { let m = 0; for (let s = s0 - 12; s < Math.min(s1, s0 + 25); s += 2) m = Math.max(m, 2 * track.profile(s) - track.profile(s - 14) - track.profile(s + 14)); return m; };
  out.sort((a, b) => a.s0 - b.s0); for (let i = 0; i < out.length; i++) { const c = out[i]; if (!c.grade) continue; if (over(c.s0, c.s1) > .75) c.text += ' over crest'; const q = out[i + 1]; if (q && q.grade && q.s0 - c.s1 < 32) c.text += ` into ${q.grade === 1 ? 'hairpin' : q.grade} ${q.side < 0 ? 'left' : 'right'}`; }
  // a stage that is only a part of the road: what lies before it and behind it is not read
  const { from, to } = track.course; return to - from < track.length ? out.filter(q => q.s1 > from + 12 && q.s0 < to - 30) : out;
}
