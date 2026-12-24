/** Best times of this browser and the result as text. */
import { GAME } from '../name.ts';
import { ownKey, type CarId } from '../cars.ts';
import type { StageId, StageSpec } from '../stages.ts';
import type { RunResult } from '../types';
import { AUTHOR } from './author.ts';
import { clock, delta, speed, type Units } from './format.ts';

/** name, help: missing in lists of the first version */
export interface Entry { time: number; splits: number[]; penalties: number; topSpeed: number; gearbox: 'auto' | 'manual'; date: number; name?: string; help?: number }
const KEY = 'trollvei84.times', MAX = 10;

export function entries(car: CarId = 'varg', stage: StageId = 'trollvei', dry = false): Entry[] {
  try { const a = JSON.parse(localStorage.getItem(ownKey(KEY, car, stage, dry)) ?? '[]'); return Array.isArray(a) ? a.filter(e => Number.isFinite(e?.time) && Array.isArray(e.splits)).sort((x, y) => x.time - y.time).slice(0, MAX) : []; } catch { return []; }
}

export function addEntry(e: Entry, car: CarId = 'varg', stage: StageId = 'trollvei', dry = false) { try { localStorage.setItem(ownKey(KEY, car, stage, dry), JSON.stringify([...entries(car, stage, dry), e].sort((x, y) => x.time - y.time).slice(0, MAX))); } catch { /* private window */ } }

export const day = (t: number) => new Date(t).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });

/** The time card as plain text, for the clipboard. */
export function asText(r: RunResult, way: number, units: Units, name = '', car = '', stage?: StageSpec): string {
  const best = r.previousBest !== null ? ` (${r.best ? 'new best, ' : ''}${delta(r.time - r.previousBest)})` : '';
  return [`${GAME.toUpperCase()}, SS${stage?.number ?? 7}${stage?.back ? ' reversed' : ''}, ${(way / 1000).toFixed(2)} km, ${r.dry ? 'dry' : 'wet'}`, name && `Driver ${name}`, car && `Car ${car}`, `Time ${clock(r.time, 2, true)}${best}`, r.splits.length ? `Splits ${r.splits.map(t => clock(t, 2, true)).join('  ')}` : '', r.penalties ? `Penalties +${r.penalties.toFixed(0)} s` : '', `Top speed ${speed(r.topSpeed, units)} ${units}`, AUTHOR.badge ? `Made by ${AUTHOR.name}` : '', location.protocol === 'https:' ? location.origin + location.pathname : ''].filter(Boolean).join('\n');
}
