/** The calendar of a championship: which stages make up a rally, how the weather can go, and where the car may be repaired. No DOM: the tests read this too. Another country is another entry here (docs/career.md). */
import { ROADS, STAGES, type PlaceId, type StageId } from '../stages.ts';
import type { Look } from '../game/stage.ts';

export interface RallyStage { stage: StageId; /** the kind of day: in the calendar the one that seasons from before the forecast have, in a season its own (stagesOf in state.ts) */ look: Look; /** the mechanics wait before this stage */ service?: true }
export interface Rally { id: string; name: string; place: PlaceId; /** one line for the pages */ about: string; /** the last one is the Power Stage */ stages: readonly RallyStage[]; /** ways the weather can go, one look per stage: a season draws one of them when it begins */ days: readonly (readonly Look[])[] }

const on = (stage: StageId, look: Look = 'own'): RallyStage => ({ stage, look }), service = (stage: StageId, look: Look = 'own'): RallyStage => ({ stage, look, service: true });
/** A new road takes some seconds to load, so a rally changes its road only at a service. */
export const RALLIES: readonly Rally[] = [
  { id: 'trollvei', name: 'Rally Trollvei', place: 'norway', about: 'Four short stages between the trees', stages: [on('back'), on('trollvei', 'storm'), service('back', 'fog'), on('trollvei')],
    days: [['dry', 'dry', 'own', 'storm'], ['storm', 'own', 'dry', 'dry'], ['fog', 'dry', 'own', 'own'], ['own', 'storm', 'fog', 'own']] },
  { id: 'isles', name: 'Rally of the Isles', place: 'skye', about: 'Five stages over the open moor', stages: [on('skye'), on('skyeback'), service('staffin'), on('flodigarry', 'storm'), on('quiraing')],
    days: [['dry', 'dry', 'own', 'storm', 'own'], ['storm', 'own', 'dry', 'dry', 'dry'], ['fog', 'dry', 'dry', 'own', 'dry'], ['dry', 'dry', 'dry', 'dry', 'own']] },
  { id: 'midsummer', name: 'Midsummer Rally', place: 'finland', about: 'Six stages of fast gravel and big jumps', stages: [on('kuusijarvi'), on('kuusijarviback'), service('koivuranta'), on('karhunmaki', 'storm'), service('karhunmakiback', 'fog'), on('pitkaharju')],
    days: [['own', 'own', 'own', 'storm', 'fog', 'own'], ['storm', 'fog', 'own', 'own', 'own', 'own'], ['fog', 'own', 'own', 'own', 'storm', 'own'], ['own', 'own', 'storm', 'fog', 'own', 'own']] },
  { id: 'smugglers', name: 'Smugglers Rally', place: 'dorset', about: 'Six stages on tarmac, sand and white stone', stages: [on('worbarrow'), on('worbarrowback'), service('hive'), on('hiveback', 'storm'), service('winspitback', 'fog'), on('winspit')],
    days: [['own', 'own', 'own', 'storm', 'fog', 'own'], ['fog', 'own', 'own', 'own', 'own', 'storm'], ['storm', 'storm', 'fog', 'own', 'own', 'own'], ['own', 'fog', 'storm', 'own', 'own', 'own']] },
  { id: 'mountain', name: 'Autumn Rally', place: 'norway', about: 'Six stages between the fjord and the first snow', stages: [on('langvik'), on('femsvingen'), service('femsvingenback', 'fog'), on('langvikback', 'storm'), service('ravneskarback'), on('ravneskar')],
    days: [['own', 'own', 'fog', 'storm', 'own', 'own'], ['storm', 'fog', 'own', 'own', 'own', 'own'], ['fog', 'own', 'storm', 'storm', 'own', 'own'], ['own', 'storm', 'own', 'own', 'fog', 'own']] },
  { id: 'winter', name: 'Winter Rally', place: 'norway', about: 'Six stages on snow, and at the end down to the frozen fjord', stages: [on('vinterskar'), on('kvitsvingenback', 'storm'), service('rimvik'), on('rimvikback', 'fog'), service('kvitsvingen', 'storm'), on('vinterskarback')],
    days: [['own', 'own', 'storm', 'storm', 'fog', 'own'], ['storm', 'storm', 'own', 'own', 'own', 'own'], ['fog', 'own', 'own', 'storm', 'own', 'own'], ['own', 'storm', 'fog', 'own', 'own', 'storm']] },
  { id: 'quiraing', name: 'Quiraing Rally', place: 'skye', about: 'Six stages, and the title is decided at dusk', stages: [on('skyeback', 'storm'), on('skye', 'fog'), service('staffinback'), on('flodigarryback', 'fog'), service('flodigarry', 'dusk'), on('quiraingback', 'dusk')],
    days: [['storm', 'fog', 'own', 'fog', 'dusk', 'dusk'], ['dry', 'dry', 'own', 'storm', 'dusk', 'dusk'], ['fog', 'own', 'dry', 'dry', 'dusk', 'dusk']] },
];

/** Rallies that new seasons do not have any more: those that were begun with them drive them to the end. */
export const PAST: readonly Rally[] = [
  { id: 'autumn', name: 'Autumn Rally', place: 'norway', about: 'The forest again, in the worst week of the year', stages: [on('trollvei', 'fog'), on('back', 'storm'), service('trollvei', 'storm'), on('back', 'fog')],
    days: [['fog', 'storm', 'storm', 'fog'], ['storm', 'storm', 'fog', 'own'], ['own', 'fog', 'storm', 'storm']] },
];
/** Every rally that a season can have. */
export const rallyNamed = (id: string): Rally | undefined => RALLIES.find(r => r.id === id) ?? PAST.find(r => r.id === id);

/** A season keeps the calendar that it was begun with: `ids` = its rallies in their order, missing = begun when there were only the first four. */
export const calendar = (ids: readonly string[] = ['trollvei', 'isles', 'autumn', 'quiraing']): Rally[] => ids.map(id => rallyNamed(id)!);

/** The weather of a whole season; dice(rally) = 0 … 1. */
export const forecast = (dice: (rally: number) => number): Look[][] => RALLIES.map((r, i) => [...r.days[Math.min(Math.floor(dice(i) * r.days.length), r.days.length - 1)]]);

export const roadOf = (q: RallyStage) => STAGES[q.stage].road;
/** Is this the last stage, the one with points of its own? */
export const isPower = (rally: Rally, k: number) => k === rally.stages.length - 1;

/** Points for the places of a rally, and for those of the Power Stage. */
export const POINTS = [25, 17, 15, 12, 10, 8, 6, 4, 2, 1], POWER = [5, 4, 3, 2, 1];
/** Stages that may be begun again in one rally. */
export const RESTARTS = 3;
/** A stage that was given up counts as the slowest time of the others and so many seconds more. */
export const GIVEN_UP = 30;
/** Is a stage of this rally on a moor? Some drivers like the open country. */
export const isOpen = (q: RallyStage) => ROADS[roadOf(q)].moor;
