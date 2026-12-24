// Changes single values in the head of a pack, the arrays stay as they are.
//   node pipeline/lib/meta.mjs file.pack ownCabin.sink=.14 …          a value is JSON, or a number like .14
import fs from 'fs';
const [, , file, ...sets] = process.argv, d = fs.readFileSync(file); if (d.toString('latin1', 0, 4) !== 'VPK1') throw new Error('not a pack: ' + file);
const n = d.readUInt32LE(4), h = JSON.parse(d.toString('utf8', 8, 8 + n));
for (const s of sets) { const k = s.indexOf('='), path = s.slice(0, k).split('.'), last = path.pop(), v = s.slice(k + 1); let o = h.meta; for (const p of path) o = o[p] ??= {}; o[last] = /^-?\.\d+$/.test(v) ? Number(v) : JSON.parse(v); }
let t = Buffer.from(JSON.stringify(h)); t = Buffer.concat([t, Buffer.alloc((8 - (8 + t.length) % 8) % 8, 32)]); const l = Buffer.alloc(4); l.writeUInt32LE(t.length); fs.writeFileSync(file, Buffer.concat([d.subarray(0, 4), l, t, d.subarray(8 + n)]));
