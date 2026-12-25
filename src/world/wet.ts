import { surfacePoint, type Track } from './track.ts';

/** metres of the road per entry; places along the road and to both sides of the camera where the wet sand is looked for */
const STEP = 4, AHEAD = [-8, 0, 12, 25, 40], SIDES = [-10, 10];

/**
 * Where a dry day leaves something that mirrors: puddles deeper than what dries up (`drain` in road.wgsl and gravel.wgsl) and the strip of sand that the waves keep wet (`film` in sand.wgsl). Everywhere else the mirrored picture
 * would be drawn for nothing, but for ditches and pools (still() in render/ground.ts). It comes on early enough that the change is far away and small, and goes off a bit later than it came on.
 */
export class WetPlaces {
  private deep: Uint8Array | null = null; private on = false; private track: Track;
  constructor(track: Track) { this.track = track; }
  /** STEP metres of the road each: 1 = a puddle that stays */
  private puddles(): Uint8Array {
    const T = this.track, n = Math.ceil(T.length / STEP), a = new Uint8Array(n), g = T.meta.surf, least = T.meta.gravel ? .056 : .042, p = surfacePoint();
    for (let i = 0; i < n * STEP; i++) { const k = Math.floor(i / STEP); if (!a[k]) for (let d = g.d0; d < g.d0 + g.dd * (g.nd - 1); d += .5) if (T.surface(i, d, p).water > least) { a[k] = 1; break; } } return a;
  }
  /** s, d = place of the camera, all = it may look anywhere */
  near(s: number, d: number, all = false): boolean {
    const T = this.track, a = this.deep ??= this.puddles(), sea = T.meta.sea, far = this.on ? 1.3 : 1; if (all) return this.on = sea !== undefined || a.includes(1);
    for (let k = Math.max(0, Math.floor((s - 15 * far) / STEP)), e = Math.min(a.length - 1, Math.floor((s + 80 * far) / STEP)); k <= e; k++) if (a[k]) return this.on = true;
    if (sea !== undefined) for (const q of AHEAD) for (const side of SIDES) if (T.height(s + q, d + side * far) < sea + .5) return this.on = true;
    return this.on = false;
  }
}
