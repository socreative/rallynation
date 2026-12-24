/** Cars that have to be won in the championship. What was won stays in the browser, also when the season is given up. Works in Node. */
import { isCar, type CarId } from '../cars.ts';
import { RALLIES } from './season.ts';
import { PLAYER, rallyTable, type Season } from './state.ts';

/** What has to be done for a car; one that is not here can be driven from the start. */
export const PRIZES: Partial<Record<CarId, string>> = { car3: 'To be won: a podium in any rally of the championship' };
const KEY = 'trollvei84.won', here = new Set<CarId>();
const kept = (): CarId[] => { try { const l = JSON.parse(localStorage.getItem(KEY) ?? '[]'); return Array.isArray(l) ? l.filter(isCar) : []; } catch { return []; } };
export const isFree = (id: CarId) => !PRIZES[id] || here.has(id) || kept().includes(id);

/** The player stood on the podium of a rally of this season. */
export const podium = (S: Season) => S.results.some((R, i) => R.length === RALLIES[i].stages.length && rallyTable(S, i).find(r => r.who === PLAYER)!.place <= 3);
/** Hands out what the season has earned; the car that is new, or null. */
export function prize(S: Season): CarId | null {
  if (isFree('car3') || !podium(S)) return null; here.add('car3'); try { localStorage.setItem(KEY, JSON.stringify([...new Set([...kept(), ...here])])); } catch { /* it is there until the page closes */ } return 'car3';
}
