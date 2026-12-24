/** The calendar of a championship: which stages make up a rally, on which kind of day each is driven, and where the car may be repaired. No DOM: the tests read this too. Another country is another entry here (docs/career.md). */
import { ROADS, STAGES, type PlaceId, type StageId } from '../stages.ts';
import type { Look } from '../game/stage.ts';

export interface RallyStage { stage: StageId; look: Look; /** the mechanics wait before this stage */ service?: true }
export interface Rally { id: string; name: string; place: PlaceId; /** one line for the pages */ about: string; /** the last one is the Power Stage */ stages: readonly RallyStage[] }

const on = (stage: StageId, look: Look = 'own'): RallyStage => ({ stage, look }), service = (stage: StageId, look: Look = 'own'): RallyStage => ({ stage, look, service: true });
/** A new road takes some seconds to load, so a rally changes its road at most once, and only at a service. */
export const RALLIES: readonly Rally[] = [
  { id: 'trollvei', name: 'Rally Trollvei', place: 'norway', about: 'Four short stages between the trees', stages: [on('back'), on('trollvei', 'storm'), service('back', 'fog'), on('trollvei')] },
  { id: 'isles', name: 'Rally of the Isles', place: 'skye', about: 'Five stages over the open moor', stages: [on('skye'), on('skyeback'), service('staffin'), on('flodigarry', 'storm'), on('quiraing')] },
  { id: 'autumn', name: 'Autumn Rally', place: 'norway', about: 'The forest again, in the worst week of the year', stages: [on('trollvei', 'fog'), on('back', 'storm'), service('trollvei', 'storm'), on('back', 'fog')] },
  { id: 'quiraing', name: 'Quiraing Rally', place: 'skye', about: 'Six stages, and the title is decided at dusk', stages: [on('skyeback', 'storm'), on('skye', 'fog'), service('staffinback'), on('flodigarryback', 'fog'), service('flodigarry', 'dusk'), on('quiraingback', 'dusk')] },
];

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
