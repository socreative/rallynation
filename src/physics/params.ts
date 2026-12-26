/** Numbers of the car "VARG R4". Mass, springs, dampers, bars, tyre and gear speeds come from the simulation of the film (drive.py, hardpoints.py); what the film did not need (tyre curves, engine, differentials) is chosen to fit them. */

export const G = 9.81;
/** Physics steps per second. */
export const HZ = 480;
export const DT = 1 / HZ;

export interface GripSet {
  /** friction at the design load */
  mu: number;
  /** slip at the peak: along (ratio) and across (tangent of the slip angle) */
  peakX: number; peakY: number;
  /** shape: the higher, the more grip is lost beyond the peak (1.0 none, 1.5 a third) */
  shape: number;
  /** rolling resistance as a share of the load */
  roll: number;
}

export const CAR = {
  // ---- masses. The body swings on the springs, a corner = wheel, hub, brake and half of the links
  bodyMass: 1090, cornerMass: 32,
  /** moments of inertia of the whole car about its centre of mass, kg m²: pitch (about X), roll (about Y), yaw (about Z) */
  Ipitch: 1700, Iroll: 500, Iyaw: 1950,
  /** centre of mass in car space: a little in front of the middle, height above the ground */
  cgY: .05, cgZ: .48,
  wheelbase: 2.46, trackHalf: .78, yFront: 1.23, yRear: -1.23,
  tyreR: .325, tyreW: .205,

  // ---- suspension, per wheel: front, rear
  spring: [34e3, 33e3], damperBump: [1500, 1450], damperRebound: [2900, 2800],
  /** deep in the travel the dampers get harder, by this share, and rubber stops and tyres give back only a part of the push: a car that lands from a jump stays down */
  bumpDeep: 6.5, reboundDeep: 1, stopReturn: .15, tyreReturn: .2,
  /** anti-roll bars, N per metre of difference between left and right */
  bar: [500, 0],
  /** free travel up and down before the rubber stops work, and their stiffness */
  bumpStop: .09, droopStop: .095, bumpRate: 420e3, bumpDamp: 6000, droopRate: 90e3,
  /** tyre as a vertical spring; close to the rim it gets hard */
  tyreRate: 205e3, tyreDamp: 550, rimGap: .085, rimRate: 700e3,
  /** nothing below a wheel pushes harder than this, N */
  loadMax: 34e3,

  // ---- tyres
  /** friction falls with the load: mu · (1 − loadFade · (load / loadRef − 1)) */
  loadRef: 3000, loadFade: .075,
  /** metres that a tyre has to roll until its force follows */
  relaxX: .12, relaxY: .32,
  wheelInertia: 1.15,
  /** grass, moss and mud against a wheel beside the road, N per m/s */
  brush: 48,
  tarmac: { mu: .95, peakX: .105, peakY: .170, shape: 1.37, roll: .014 } as GripSet,
  dirt: { mu: .74, peakX: .20, peakY: .26, shape: 1.18, roll: .040 } as GripSet,
  soft: { mu: .60, peakX: .28, peakY: .32, shape: 1.10, roll: .120 } as GripSet,

  /** grip of the rear tyres against the front ones */
  rearGrip: .94,
  /** 0 = the road is wet, which is what all numbers here are for; 1 = it has dried, see dried() */
  dry: 0,

  // ---- engine: five cylinders, 2.1 litres, turbo
  idle: 1050, limiter: 8180, engineInertia: .17,
  /** full load at full boost, N m, every 1000 rpm from 0 */
  torque: [0, 110, 175, 270, 372, 408, 400, 368, 318, 210],
  /** share of the torque without boost */
  noBoost: .50,
  frictionA: 14, frictionB: .0062,

  // ---- drive
  /** speed at 8200 rpm in the gears 1 … 6, m/s; reverse */
  top: [11.5, 16.5, 21.6, 27.0, 33.0, 40.0], topReverse: 10.5,
  /** losses between crankshaft and wheels */
  efficiency: .88,
  clutchTorque: 760,
  /** share of the torque that goes to the front axle */
  frontShare: .28,
  /** differentials: locking torque without load, share of the axle torque added to it, and what a difference of speed adds (N m per rad/s) */
  centre: { preload: 30, ramp: .10, viscous: 9 }, front: { preload: 15, ramp: .15, viscous: 4 }, rear: { preload: 30, ramp: .30, viscous: 8 },

  // ---- brakes, N m per wheel at full pedal
  brakeFront: 2200, brakeRear: 1750, handbrakeRear: 2800,

  // ---- air: 0.5 · density · area · coefficient
  drag: .56, liftFront: .10, liftRear: .24, airY: .1, airZ: .62,

  // ---- steering
  /** largest angle of the front wheels, rad, and how the steering wheel follows: 9 : 1 around the middle, quicker towards the lock (the hands never leave the rim) */
  steerMax: .60, steerRatio: 9, steerWheelMax: 108,
  /** inner wheel turns further (share of the ideal) */
  ackermann: .35,

  /** body for collisions: half width, nose, tail (car space) */
  halfW: .89, nose: 2.0, tail: -1.83,
};
export type CarParams = typeof CAR;

/** The second car: a modern four-cylinder rally hatchback. Mass with two people, power of an engine behind a 36 mm restrictor, large wings. It still wears the body of the first car, so everything that can be seen
 * (axles, track, tyres, outline) is the same; see src/cars.ts. */
export const CAR2: CarParams = {
  ...CAR,
  bodyMass: 1222, Ipitch: 1880, Iroll: 540, Iyaw: 2120, cgY: .07, cgZ: .45,
  spring: [39e3, 37e3], damperBump: [1750, 1650], damperRebound: [3300, 3150], bar: [900, 500],
  loadRef: 3300,
  tarmac: { mu: 1.0, peakX: .10, peakY: .160, shape: 1.36, roll: .014 }, dirt: { mu: .78, peakX: .20, peakY: .26, shape: 1.18, roll: .040 },
  // 1.6 litres, turbo: 450 N m in the middle, 280 kW from 6000 to 7000 rpm, then the restrictor closes in. The turbo is kept awake off the throttle
  engineInertia: .14, torque: [0, 90, 190, 350, 450, 450, 442, 378, 300, 200], noBoost: .58,
  top: [12.2, 17.2, 22.4, 27.8, 34.0, 41.0],
  frontShare: .46, centre: { preload: 50, ramp: .14, viscous: 11 }, front: { preload: 20, ramp: .18, viscous: 5 }, rear: { preload: 30, ramp: .26, viscous: 8 },
  brakeFront: 2550, brakeRear: 1950, handbrakeRear: 3100,
  // positive = pressed onto the road
  drag: .60, liftFront: .32, liftRear: .50,
};

const NONE = { preload: 0, ramp: 0, viscous: 0 };
/** The third car: a turbo coupé of the eighties with all of its drive on the rear wheels. Heavy nose, a turbo that wakes up late, a tail that is steered with the throttle. In the bends as fast as the others, out of them slower. */
export const CAR3: CarParams = {
  ...CAR,
  bodyMass: 1130, Ipitch: 1780, Iyaw: 1980, cgY: .06, cgZ: .46,
  spring: [33e3, 31e3], damperBump: [1500, 1400], damperRebound: [2900, 2700], bar: [900, 0],
  loadRef: 3100, rearGrip: 1.08,
  tarmac: { mu: .99, peakX: .115, peakY: .185, shape: 1.30, roll: .014 }, dirt: { mu: .76, peakX: .22, peakY: .28, shape: 1.15, roll: .040 }, soft: { mu: .66, peakX: .28, peakY: .32, shape: 1.10, roll: .110 },
  engineInertia: .15, torque: [0, 100, 165, 260, 380, 420, 410, 375, 320, 210], noBoost: .46,
  top: [13.0, 18.4, 23.8, 29.4, 35.4, 42.0],
  frontShare: 0, centre: NONE, front: NONE, rear: { preload: 60, ramp: .42, viscous: 10 },
  brakeFront: 2350, brakeRear: 1550, handbrakeRear: 2700,
  drag: .54, liftFront: .12, liftRear: .34,
};

/** The fourth car: a saloon of the nineties with a flat four, low and even on its wheels, drive on all of them. The easiest one to be fast with. */
export const CAR4: CarParams = {
  ...CAR,
  bodyMass: 1195, Ipitch: 1840, Iyaw: 2060, cgY: .08, cgZ: .43,
  spring: [36e3, 35e3], damperBump: [1650, 1550], damperRebound: [3150, 3000], bar: [700, 350],
  loadRef: 3200,
  tarmac: { mu: .98, peakX: .102, peakY: .165, shape: 1.36, roll: .014 }, dirt: { mu: .78, peakX: .20, peakY: .26, shape: 1.18, roll: .040 },
  engineInertia: .16, torque: [0, 110, 210, 340, 440, 455, 425, 365, 290, 190], noBoost: .52,
  top: [11.8, 16.8, 22.0, 27.4, 33.4, 40.0],
  frontShare: .40, centre: { preload: 45, ramp: .16, viscous: 11 }, front: { preload: 15, ramp: .15, viscous: 4 }, rear: { preload: 30, ramp: .28, viscous: 8 },
  brakeFront: 2400, brakeRear: 1850, handbrakeRear: 3000,
  drag: .57, liftFront: .16, liftRear: .32,
};

/** The fifth car: a small hatchback, 900 kg with two people, two litres without a turbo, front-wheel drive. The slowest out of a bend, but it forgives nearly everything. */
export const CAR5: CarParams = {
  ...CAR,
  bodyMass: 905, cornerMass: 27, Ipitch: 1330, Iroll: 400, Iyaw: 1480, cgY: .20, cgZ: .43,
  spring: [31e3, 27e3], damperBump: [1350, 1150], damperRebound: [2600, 2250], bar: [200, 2600],
  loadRef: 2500, rearGrip: .90,
  tarmac: { mu: 1.07, peakX: .100, peakY: .155, shape: 1.36, roll: .014 }, dirt: { mu: .80, peakX: .19, peakY: .25, shape: 1.18, roll: .040 }, soft: { mu: .74, peakX: .28, peakY: .32, shape: 1.10, roll: .095 },
  engineInertia: .11, torque: [0, 100, 158, 206, 238, 260, 278, 278, 254, 190], noBoost: 1,
  top: [11.4, 16.0, 20.8, 25.8, 31.2, 37.4],
  frontShare: 1, centre: NONE, front: { preload: 40, ramp: .24, viscous: 7 }, rear: NONE,
  brakeFront: 1950, brakeRear: 1150, handbrakeRear: 2300,
  drag: .50, liftFront: .16, liftRear: .20,
};

/** What a dry road does to the tyres, as factors of the wet numbers above: more grip, found at a smaller slip and lost a little faster beyond it. Loose stones and soft ground gain much less. The puddles have run away down to `drain` metres of water, so only ditches still carry some. */
export const DRY = { tarmac: { mu: 1.16, peakX: .92, peakY: .90, shape: 1.02, roll: .95 }, dirt: { mu: 1.05, peakX: 1, peakY: 1, shape: 1, roll: .92 }, soft: { mu: 1.10, peakX: .95, peakY: .95, shape: 1, roll: .80 }, drain: .045 };
const other = new WeakMap<CarParams, CarParams>();
/** The same car on a dry road; for the same numbers always the same object. A worn car has numbers of its own and can be dried as well. */
export function dried(p: CarParams): CarParams {
  let q = other.get(p); if (q) return q; const set = (g: GripSet, k: GripSet): GripSet => ({ mu: g.mu * k.mu, peakX: g.peakX * k.peakX, peakY: g.peakY * k.peakY, shape: g.shape * k.shape, roll: g.roll * k.roll });
  q = { ...p, dry: 1, tarmac: set(p.tarmac, DRY.tarmac), dirt: set(p.dirt, DRY.dirt), soft: set(p.soft, DRY.soft) }; other.set(p, q); return q;
}

/** Winter tyres with studs on snow, as factors of the numbers for loose stones (packed, loose) and for soft ground (deep): the two tracks that the studs have polished, what lies between them, the bank. Less grip than gravel, and it is found at a wide angle: long slides that can be held.
 *  bare = how much more there is on the rock in a tunnel. */
export const SNOW = { packed: { mu: .82, peakX: .85, peakY: .85, shape: 1.03, roll: .5 }, loose: { mu: .75, peakX: 1.25, peakY: 1.2, shape: .97, roll: 1.2 }, deep: { mu: .84, peakX: 1.05, peakY: 1.05, shape: 1, roll: 1.3 }, bare: .18 };
const winter = new WeakMap<CarParams, CarParams>();
/** The same car on its winter tyres; Car puts them on by itself where the road is snow. "tarmac" is then the packed snow. */
export function snowed(p: CarParams): CarParams {
  let q = winter.get(p); if (q) return q; const set = (g: GripSet, k: GripSet): GripSet => ({ mu: g.mu * k.mu, peakX: g.peakX * k.peakX, peakY: g.peakY * k.peakY, shape: g.shape * k.shape, roll: g.roll * k.roll });
  q = { ...p, tarmac: set(p.dirt, SNOW.packed), dirt: set(p.dirt, SNOW.loose), soft: set(p.soft, SNOW.deep) }; winter.set(p, q); return q;
}

/** Hands and feet of the driver, see driver.ts. "help" below is the steering help of the settings, 0 … 1. */
export const HANDS = {
  // ---- a key becomes a turn of the hands: seconds from nothing to full (slow and fast car), back to nothing, from one side to the other (per half)
  press: .19, pressFast: .15, release: .10, over: .10,
  /** full key: slip of the front tyres, as a share of their best slip */
  slip: 1.25,
  /** tail out: from this slip angle of the rear axle on (rad; less help allows more, a key into the slide too) the hands steer against it, rad per rad */
  catchFrom: .12, catchFree: .11, dare: .23, catch: .55, catchHelp: .3,
  /** a key against the slide, or none any more, brings the tail back within about so many seconds. Shares of the side force of the front tyres: against the push of the rear ones, per rad/s of wrong turning speed, and the most that helps the tail back while no key is pressed */
  back: .8, hold: .9, meet: 1.8, push: .75,
  /** without a key the hands calm the turning of the car, rad per rad/s, and what the help adds */
  calm: .12, calmHelp: 1.1,
  /** the car follows the road by itself a little while no key is pressed: share of the side force that the road needs; the hands turn the car back to the road at most as fast as with so many g */
  road: .95, lane: 2,
  /** fastest movement of the front wheels, rad/s, and how directly they follow, s */
  rate: 4.6, lag: .024,
  /** how much of the wheelspin the help takes away, and how much less while a steering key is pressed; how much more a rear wheel may lock then. A stab of the brake lets the tail come round; a foot that stays on the brake for longer than `stab` seconds does not: `sure` = how much of `dare` it takes away */
  spinHelp: .8, spinTurn: .85, lockTurn: .5, stab: .3, sure: 1,
  /** a car with two driven wheels has less grip for its power: `spinHelp`, `spinTurn` for it, and the slip that the foot allows, as a share of what it allows with four */
  spinHelpTwo: 1.3, spinTurnTwo: .2, spinTwo: .62,
  /** drive on the rear wheels alone: from this slip angle of the tail on (rad) the help lifts the right foot, per rad, at most by the third number. So a slide can be held with the throttle and does not become a spin */
  loose: .24, lift: 3.4, liftMost: .9,
  // ---- pedals: seconds from nothing to full and back
  gas: .12, gasOff: .06, brake: .12, brakeOff: .06,
};
export type HandParams = typeof HANDS;

/** Steering wheel in degrees for an angle of the front wheels, and back. */
export function wheelDegrees(steer: number, p: CarParams = CAR): number {
  const x = Math.min(1, Math.abs(steer) / p.steerMax), k = p.steerRatio * (p.steerMax * 180 / Math.PI) / p.steerWheelMax;
  return Math.sign(steer) * p.steerWheelMax * (1 - (1 - x) ** k);
}
