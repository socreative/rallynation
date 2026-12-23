// The other way round: a pack as the game reads it (mesh codecs, gzip) -> a plain pack that pack.py can read.   node unsqueeze.mjs in.pack out.pack
import fs from 'fs'; import zlib from 'zlib'; import { MeshoptDecoder as D } from 'meshoptimizer/decoder';
await D.ready; const [, , from, to] = process.argv, d = fs.readFileSync(from), n = d.readUInt32LE(4), h = JSON.parse(d.toString('utf8', 8, 8 + n)), t = {}, blobs = []; let off = 0;
const SIZE = { u8: 1, i8: 1, u16: 2, i16: 2, f16: 2, u32: 4, i32: 4, f32: 4 };
for (const [k, e] of Object.entries(h.arrays)) {
  let b = d.subarray(8 + n + e.offset, 8 + n + e.offset + e.bytes); if (/gz$/.test(e.codec)) b = zlib.gunzipSync(b); const count = e.shape[0], size = SIZE[e.dtype] * e.shape.slice(1).reduce((x, y) => x * y, 1);
  if (/^mv/.test(e.codec)) { const o = new Uint8Array(count * size); D.decodeVertexBuffer(o, count, size, b); b = Buffer.from(o.buffer); } else if (/^mi/.test(e.codec)) { const o = new Uint8Array(count * size); D.decodeIndexBuffer(o, count, size, b); b = Buffer.from(o.buffer); }
  if (b.length !== e.rawBytes) throw new Error(`${k}: ${b.length} bytes, not ${e.rawBytes}`); const pad = Buffer.alloc((8 - b.length % 8) % 8); t[k] = { dtype: e.dtype, shape: e.shape, offset: off, rawBytes: b.length, codec: 'raw', bytes: b.length }; blobs.push(b, pad); off += b.length + pad.length;
}
let j = Buffer.from(JSON.stringify({ meta: h.meta, arrays: t })); j = Buffer.concat([j, Buffer.alloc((8 - (8 + j.length) % 8) % 8, 32)]); const head = Buffer.alloc(8); head.write('VPK1', 'latin1'); head.writeUInt32LE(j.length, 4); fs.writeFileSync(to, Buffer.concat([head, j, ...blobs]));
