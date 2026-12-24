/** The cars that can be driven: numbers for the physics, name for the player, beat of the engine for the sound. No DOM: the server and the tests read this too.
 *
 * The leaderboard knows a car by the fingerprint of its physics (game/record.ts). Every number changed in a car that is already on the web begins a new, empty table for it. */
import type { StageId } from './stages.ts';
import { CAR, CAR2, CAR3, CAR4, CAR5, dried, type CarParams } from './physics/params.ts';

export type CarId = 'varg' | 'car2' | 'car3' | 'car4' | 'car5';
/** How the cylinders follow each other. */
export interface EngineBeat {
  /** number of the cylinder (from 0) at each place of the firing order; its length is the number of cylinders */ order: number[];
  /** how well each cylinder fills, by number */ trim: number[];
  /** shaking of the block: strength and phase at so many times the speed of the crankshaft */ shake: [times: number, strength: number, phase: number][];
  /** how readily unburnt mixture goes off in the pipe while the foot is off, 0 … 1 */ overrun: number;
}
export interface CarSpec { id: CarId; name: string; /** one line for the menu */ about: string; p: CarParams; beat: EngineBeat; /** its own data files, by the name of the file of the first car that they take the place of */ files: Record<string, string> }

/** A body of its own: everything that is seen from outside, what breaks, and the suit of the driver. */
const body = (dir: string) => Object.fromEntries(['exterior.pack', 'hurt.pack', 'driver_base.avif', ...['base', 'nrm', 'orm', 'emit', ...[0, 1, 2, 3, 4, 5, 6, 7].map(k => 'prt' + k)].map(x => `exterior_${x}.avif`)].map(f => ['car/' + f, `${dir}/${f}`]));

export const CARS: Record<CarId, CarSpec> = {
  varg: { id: 'varg', name: 'VARG R4', about: 'Five cylinders, pushes from the rear', p: CAR, beat: { order: [0, 1, 3, 4, 2], trim: [1.00, .94, 1.06, .96, 1.04], shake: [[1, .9, .4], [2, .8, 1.9], [.5, .35, 0], [1.5, .25, 2]], overrun: .13 }, files: {} },
  // body: "Ozutsu Ronin Rallyecar" by Swiss_Fox (CC BY 4.0), see CREDITS.md and docs/car2.md
  car2: { id: 'car2', name: 'RONIN RS', about: 'Four cylinders, more grip and downforce', p: CAR2, beat: { order: [0, 2, 3, 1], trim: [1.00, .97, 1.03, .99], shake: [[2, 1.3, 1.9], [4, .3, .7], [1, .25, .4], [.5, .12, 0]], overrun: .24 }, files: body('car2') },
  // body: "Subaru Impreza WRX 1996" by Mac CGI, seats and dashboard by TheTallOne (both CC BY 4.0), see CREDITS.md and docs/cars.md. A flat four whose pipes are not equally long: two beats strong, two weak
  car4: { id: 'car4', name: 'KAZE GT', about: 'Flat four, all wheels driven: quick in any weather', p: CAR4, beat: { order: [0, 2, 1, 3], trim: [1.20, .84, 1.14, .82], shake: [[1, .8, .9], [2, .5, 1.4], [.5, .6, .2], [4, .2, .5]], overrun: .20 }, files: body('car4') },
  // body: "Peugeot 205 Gti" by la_freizz (CC BY 4.0), see CREDITS.md and docs/cars.md
  car5: { id: 'car5', name: 'LUTIN 16', about: 'Small and light, front wheels driven: hard to spin', p: CAR5, beat: { order: [0, 2, 3, 1], trim: [1.00, .98, 1.02, 1.01], shake: [[2, 1.6, 1.9], [4, .35, .7], [1, .15, .4]], overrun: .10 }, files: body('car5') },
  // body: "Ford Sierra Cosworth RS500" by TheTallOne (CC BY 4.0), see CREDITS.md and docs/cars.md
  car3: { id: 'car3', name: 'MERLIN RS', about: 'Big turbo, rear wheels only: it wants to go sideways', p: CAR3, beat: { order: [0, 2, 3, 1], trim: [1.07, .93, 1.02, .98], shake: [[2, 1.5, 1.2], [4, .25, .3], [1, .4, 2.1], [.5, .25, .6]], overrun: .34 }, files: body('car3') },
};
export const CAR_IDS = Object.keys(CARS) as CarId[];
const dry = new WeakMap<CarSpec, CarSpec>();
/** The same car on a road that has dried: other tyres' numbers, so another fingerprint and tables of its own. For the same car always the same object. */
export function onDry(c: CarSpec): CarSpec { let q = dry.get(c); if (!q) dry.set(c, q = c.p.dry ? c : { ...c, p: dried(c.p) }); return q; }

const KEY = 'trollvei84.car';
export const isCar = (v: unknown): v is CarId => typeof v === 'string' && Object.hasOwn(CARS, v);
/** The car of the last visit. */
export function loadCarId(): CarId { try { const v = localStorage.getItem(KEY); return isCar(v) ? v : 'varg'; } catch { return 'varg'; } }
/** false = this browser keeps nothing */
export function saveCarId(id: CarId): boolean { try { localStorage.setItem(KEY, id); return true; } catch { return false; } }
/** Name of an entry of the browser's store that every car has for itself on every stage, wet and dry apart. The first car on the first stage, in the wet, keeps the names from the time when nothing else was there. */
export const ownKey = (key: string, id: CarId, stage: StageId = 'trollvei', dry = false) => key + (id === 'varg' ? '' : '.' + id) + (stage === 'trollvei' ? '' : '.' + stage) + (dry ? '.dry' : '');
