// Takes a pack of the game apart: every array as a raw file, the header as JSON. build.py works on these.
//   node pipeline/car2/unpack.mjs in.pack out_folder
import fs from 'fs'; import { parsePack } from '../../src/core/pack.ts';
const [, , src, dir] = process.argv, p = parsePack(new Uint8Array(fs.readFileSync(src)), src); fs.mkdirSync(dir, { recursive: true });
for (const k in p.entries) fs.writeFileSync(`${dir}/${k}.bin`, await p.bytes(k)); fs.writeFileSync(`${dir}/head.json`, JSON.stringify({ meta: p.meta, arrays: p.entries }));
