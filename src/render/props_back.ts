/** Puts the boards and the tape of the race to the start and the finish of the stage (src/world/back.ts), before the props go to the graphics card. Their triangles leave the stretches that they were in and become stretches of their own, so culling, light, tape and flying boards need to know nothing. */
import type { Track } from '../world/track.ts';
import { movedTo, ofRace, shiftOf, type Moved } from '../world/back.ts';
import type { Stretch } from '../world/course.ts';

interface Draw { kind: any; lod: number; first: number; count: number; node: number }
interface Node { name: string; lo: number[]; size: number[]; draws: Draw[] }

const unit = (a: number) => Math.max(-1, Math.min(1, a)), side = (a: number) => (a < 0 ? -1 : 1);
/** Turns a direction that is written as an octahedron (oct_decode in the shaders) about the vertical. */
export function turnOct(x: number, y: number, m: { sin: number; cos: number }): [number, number] {
  const z = 1 - Math.abs(x) - Math.abs(y), t = Math.max(-z, 0), a = x - side(x) * t, b = y - side(y) * t, u = a * m.cos + b * m.sin, v = b * m.cos - a * m.sin, l = Math.abs(u) + Math.abs(v) + Math.abs(z) || 1, p = u / l, q = v / l;
  return z >= 0 ? [p, q] : [(1 - Math.abs(q)) * side(p), (1 - Math.abs(p)) * side(q)];
}

/** Changes everything in place. vb: 20 bytes, wh: 8 bytes per vertex; pieces: `row` numbers each (docs/ASSETS.md). Returns the number of triangles that were moved. */
export function turnRace(T: Track, to: Stretch, nodes: Node[], vb: Uint8Array, wh: Uint8Array, ib: Uint32Array, pieces: Float32Array, row: number): number {
  const V = new DataView(vb.buffer, vb.byteOffset, vb.byteLength), W = new DataView(wh.buffer, wh.byteOffset, wh.byteLength), way = new Map<number, Moved & { x0: number; y0: number }>(); let moved = 0;
  for (let i = 0; i < pieces.length / row; i++) {
    const o = i * row; if (!ofRace(T, Math.round(pieces[o + 3]))) continue; const x0 = pieces[o], y0 = pieces[o + 1], m = { ...movedTo(T, x0, y0, to), x0, y0 }; way.set(i, m); pieces[o] = m.x; pieces[o + 1] = m.y; pieces[o + 2] += m.z;
    for (const k of [6, 9]) { const a = pieces[o + k], b = pieces[o + k + 1]; pieces[o + k] = a * m.cos + b * m.sin; pieces[o + k + 1] = b * m.cos - a * m.sin; }
  }
  const pieceOf = (v: number) => (V.getUint16(v * 20 + 6, true) >> 6) - 1;
  for (const n of nodes.slice()) {
    const own: Draw[] = [], places = new Map<number, [number, number, number]>(), lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
    for (const d of n.draws) {
      const all = ib.slice(d.first, d.first + d.count), stay: number[] = [], go: number[] = []; for (let k = 0; k < all.length; k += 3) (way.has(pieceOf(all[k])) ? go : stay).push(all[k], all[k + 1], all[k + 2]); if (!go.length) continue;
      ib.set(stay, d.first); ib.set(go, d.first + stay.length); own.push({ ...d, first: d.first + stay.length, count: go.length }); d.count = stay.length; moved += go.length / 3;
      for (const v of go) {
        if (places.has(v)) continue; const o = v * 20, code = V.getUint16(o + 6, true), at = (code >> 6) - 1, q = (code & 63) / 63, A = way.get(at)!, B = way.get(at + 1) ?? A, p = [0, 1, 2].map(k => n.lo[k] + V.getUint16(o + 2 * k, true) / 65535 * n.size[k]);
        // tape hangs between two stakes and follows both
        const put = (m: typeof A) => { const x = p[0] - m.x0, y = p[1] - m.y0; return [m.x + x * m.cos + y * m.sin, m.y + y * m.cos - x * m.sin, p[2] + m.z]; }, a = put(A), b = put(B), w = [0, 1, 2].map(k => a[k] * (1 - q) + b[k] * q) as [number, number, number]; places.set(v, w); for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], w[k]); hi[k] = Math.max(hi[k], w[k]); }
        const m = q > .5 ? B : A, [nx, ny] = turnOct(unit(V.getInt16(o + 8, true) / 32767), unit(V.getInt16(o + 10, true) / 32767), m), [tx, ty] = turnOct(unit(V.getInt8(o + 12) / 127), unit(V.getInt8(o + 13) / 127), m); V.setInt16(o + 8, Math.round(nx * 32767), true); V.setInt16(o + 10, Math.round(ny * 32767), true); V.setInt8(o + 12, Math.round(tx * 127)); V.setInt8(o + 13, Math.round(ty * 127));
        const s = W.getUint16(v * 8, true) / 20, g = s + shiftOf(T, s, to); W.setUint16(v * 8, Math.min(Math.max(Math.round((to.back ? T.length - g : g) * 20), 0), 65535), true); if (to.back) W.setInt16(v * 8 + 2, -W.getInt16(v * 8 + 2, true), true);
      }
    }
    n.draws = n.draws.filter(d => d.count); if (!own.length) continue; const size = lo.map((a, k) => Math.max(hi[k] - a, .01)); for (const [v, w] of places) for (let k = 0; k < 3; k++) V.setUint16(v * 20 + 2 * k, Math.round((w[k] - lo[k]) / size[k] * 65535), true); nodes.push({ name: n.name + ' race', lo, size, draws: own });
  }
  return moved;
}
