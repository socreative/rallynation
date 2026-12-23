/** The music of the loading page and the menu (src/audio/music.ts) with a pretended browser: when it is heard, where it goes on, what it leaves behind.   node test/music.test.ts */
// @ts-nocheck – runs in Node, and the project does without the types of Node
import fs from 'node:fs'; import path from 'node:path';
import { LOOP, Music, placeAt } from '../src/audio/music.ts';

let bad = 0; const ok = (what, good, more = '') => { if (!good) bad++; console.log(good ? 'ok   ' : 'WRONG', what, more); }, near = (a, b, e = 1e-6) => Math.abs(a - b) < e;
// ------------------------------------------------------------------ a browser whose clock and permission are set by hand
let allowed = false, now = 0, decoded = 0; const wait = async (ms = 0) => { await new Promise(r => setTimeout(r, ms)); }, all = [];
class Ctx {
  state = 'suspended'; t0 = 0; sum = 0; starts = []; goal = 0; destination = {}; onstatechange = null; constructor() { all.push(this); }
  get currentTime() { return this.sum + (this.state === 'running' ? now - this.t0 : 0); }
  set(s) { if (s === this.state) return; if (s === 'running') this.t0 = now; else this.sum = this.currentTime; this.state = s; queueMicrotask(() => this.onstatechange?.()); }
  resume() { if (allowed) this.set('running'); return Promise.resolve(); } suspend() { this.set('suspended'); return Promise.resolve(); } close() { this.set('closed'); return Promise.resolve(); }
  createGain() { const c = this; return { connect() {}, gain: { value: 0, cancelScheduledValues() {}, setTargetAtTime(v) { c.goal = v; } } }; }
  createBufferSource() { const c = this, q = { connect() {}, disconnect() {}, start(_, at) { c.starts.push(at); c.live = q; }, stop() { c.live = null; } }; return q; }
  async decodeAudioData() { decoded++; await wait(5); return { duration: 143.5 }; }
}
globalThis.AudioContext = Ctx;

ok('the introduction once, then the round', placeAt(3) === 3 && near(placeAt(LOOP.to - .01), LOOP.to - .01) && near(placeAt(LOOP.to), LOOP.from) && near(placeAt(LOOP.to + 1 + 3 * (LOOP.to - LOOP.from)), LOOP.from + 1));
{ const f = path.join(import.meta.dirname, '../public/assets/music/menu.ogg'), b = fs.readFileSync(f), last = b.lastIndexOf('OggS'), s = Number(b.readBigInt64LE(last + 6)) / 48000; ok('the recording goes on behind the end of the round', b.subarray(0, 4).toString() === 'OggS' && s > LOOP.to + .3 && s < LOOP.to + 1.5, s.toFixed(3) + ' s'); ok('no names in the file', !/ba55|artist|title/i.test(b.subarray(0, 4096).toString('latin1'))); }

const M = new Music(), said = []; M.volume(.56); M.want(true); M.open(s => said.push(s)); const C = all[0]; M.give(new Uint8Array(4)); await wait(420); ok('it waits for a key and says so', said.at(-1) === true && !!C.live && decoded === 1 && M.on && !M.playing && M.at === 0);
allowed = true; M.unlock(); await wait(20); ok('a key, and it begins with the introduction', said.at(-1) === false && M.playing && C.starts.join() === '0' && near(C.goal, .616));
now += 20; ok('it knows where it is', near(M.at, 20)); M.want(false); ok('the drive begins: it fades out', C.goal === 0 && !!C.live); M.want(true); ok('back at once: the same one goes on', C.goal > .6 && C.starts.length === 1); M.want(false); await wait(1600); ok('then the context sleeps', !C.live && C.state === 'suspended' && !M.playing);
now += 90; M.want(true); await wait(20); ok('the next time it goes on where it was', C.starts.length === 2 && near(C.starts[1], 20) && decoded === 2);
now += 200; ok('round after round', near(M.at, placeAt(220))); const at = M.at; M.hide(true); now += 50; ok('a hidden page is silent and loses nothing', C.state === 'suspended' && near(M.at, at)); M.hide(false); await wait(5); ok('and it goes on', M.playing && near(M.at, at) && C.starts.length === 2);
M.volume(0); await wait(1600); ok('switched off in the settings', !C.live && C.state === 'suspended' && said.at(-1) === false); M.volume(.4); await wait(20); ok('and on again', M.playing && near(C.goal, .44)); 
M.want(false); await wait(1600); M.want(true); M.want(false); await wait(20); ok('changed its mind while the sound was being decoded', !C.live); M.dispose();
{ all.length = 0; globalThis.AudioContext = class { constructor() { throw new Error('no'); } }; const Q = new Music(); Q.want(true); Q.open(); Q.give(new Uint8Array(4)); Q.unlock(); Q.hide(true); Q.want(false); ok('a browser without sound does not mind', !Q.playing); }
console.log(bad ? `${bad} wrong` : 'all fine'); process.exit(bad ? 1 : 0);
