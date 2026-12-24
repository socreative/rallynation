/** The stage has two ends, the world has none: behind the start and behind the finish it goes on as its own mirror image. The mirrors are upright planes across the road, at s = 0 and at s = LENGTH, the length of the road that is in use.
 *
 *  A reflection keeps every height, every distance and the side of the road: the place (s, d) with s < 0 is the image of (-s, d), the place with s > LENGTH the image of (2 LENGTH - s, d).
 *  So everything that is known about the stage (ground, water, light, sun, fog) is known behind its ends too: look it up at the folded place. The same functions for shaders: src/render/wgsl/ends.wgsl; they get the finish of the road as numbers.
 *  Nothing of the stage reaches over the planes. At both of them the road is level and straight, so there is no edge to be seen. */
export let LENGTH = 1604;
/** metres of world behind each end */
export const REACH = 300;
export type End = 0 | 1 | 2;
interface Plane { x: number; y: number; /** unit vector that points away from the stage */ tx: number; ty: number }
/** [1] behind the start, [2] behind the finish */
const FINISH: Plane = { x: -777.021627, y: 907.321729, tx: -.9495666026, ty: -.3135654114 };
export const PLANES: readonly [null, Plane, Plane] = [null, { x: 0, y: 0, tx: 0, ty: -1 }, { ...FINISH }];
/** The end of another road: x, y, the direction in which the road leaves it (track.pack), and its length. Without numbers those of Trollvei. All roads begin at 0, 0 towards +Y. */
export function setFinish(p?: readonly number[], length = 1604) { LENGTH = length; Object.assign(PLANES[2], p ? { x: p[0], y: p[1], tx: p[2], ty: p[3] } : FINISH); }
/** The same numbers for the shaders (AmbientParams.finish in ambient.wgsl; the length is d.w there). */
export const finishRow = (): number[] => { const q = PLANES[2]; return [q.x, q.y, q.tx, q.ty]; };

/** Distance along the stage of the original of s. */
export const foldS = (s: number) => (s < 0 ? -s : s > LENGTH ? 2 * LENGTH - s : s);
/** On which side of the stage a place of the world lies: 0 = beside the stage itself, 1 = behind the start, 2 = behind the finish. */
export const endAt = (x: number, y: number): End => (y < 0 ? 1 : (x - PLANES[2].x) * PLANES[2].tx + (y - PLANES[2].y) * PLANES[2].ty > 0 ? 2 : 0);
/** Image of a place, or original of an image (that is the same). */
export function reflect<T extends { x: number; y: number }>(end: End, p: T): T {
  const q = PLANES[end]; if (q) { const e = 2 * ((p.x - q.x) * q.tx + (p.y - q.y) * q.ty); p.x -= e * q.tx; p.y -= e * q.ty; } return p;
}
/** The same for directions and normals. */
export function reflectDir<T extends { x: number; y: number }>(end: End, n: T): T { const q = PLANES[end]; if (q) { const e = 2 * (n.x * q.tx + n.y * q.ty); n.x -= e * q.tx; n.y -= e * q.ty; } return n; }
/** The same for a heading (0 = +Y, clockwise): the image of a road that is driven on in the same sense. */
export const reflectHeading = (end: End, h: number, headingAtEnd: number) => (end ? 2 * headingAtEnd - h : h);
