/** The weather that the player has chosen for single stages: one of the looks of stage.ts, or another one at every start. A rally has its own (src/career/season.ts). No DOM. */
import type { RoadId } from '../stages.ts';
import { isLook, looksOf, type Look } from './stage.ts';

export type Sky = Look | 'random';
/** What the interface shows: the choice, and the weather that the next stage has (or, when it is drawn, that the last one had). */
export interface Day { sky: Sky; look: Look }

const KEY = 'trollvei84.weather';
export const isSky = (v: unknown): v is Sky => v === 'random' || isLook(v);
/** The weather of the last visit. */
export function loadSky(): Sky { try { const v = localStorage.getItem(KEY); return isSky(v) ? v : 'own'; } catch { return 'own'; } }
/** false = this browser keeps nothing */
export function saveSky(v: Sky): boolean { try { localStorage.setItem(KEY, v); return true; } catch { return false; } }

/** The choice on a road that does not know every weather: the wood has no evening of its own. */
export const lookOn = (road: RoadId, look: Look): Look => looksOf(road).includes(look) ? look : 'own';
/** Draws the weather of the next start: any that the road knows, but not the last one again. `dice` = 0 … 1 */
export function draw(road: RoadId, last: Look | null, dice = Math.random()): Look { const every = looksOf(road), all = every.length > 1 ? every.filter(q => q !== last) : every; return all[Math.min(Math.floor(dice * all.length), all.length - 1)]; }
