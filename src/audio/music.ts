/** Music of the loading page and the menu: one recording, an introduction and then a round without an audible seam (pipeline/audio/music.py cuts it).
 *
 *   const music = new Music(); music.open(silent => …);        as early as possible; silent = the browser waits for a key or a click
 *   music.give(bytes);                                         public/assets/music/menu.ogg
 *   music.want(true);                                          heard from now on; false = fades out. The next time it goes on where it was
 *   every key and click: music.unlock();
 *
 * It has an audio context of its own, which the busy page of the start cannot disturb. While somebody drives the context sleeps and the decoded sound (55 MB) is thrown away; the file (2.4 MB) stays. */

/** The round, seconds in the recording. From the beginning to `from` is the introduction. */
export const LOOP = { from: 14.071, to: 142.905 };
/** Where the recording is after t seconds. */
export const placeAt = (t: number) => t < LOOP.to ? Math.max(0, t) : LOOP.from + (t - LOOP.from) % (LOOP.to - LOOP.from);
/** Loudness: 1 = as recorded, -14.7 LUFS. With volume .8 and music .7 that leaves -19. */
const LOUD = 1.1;
/** Time constants of the fades, s; after five of them nothing is left. */
const IN = .45, OUT = .3, TURN = .04;

export class Music {
  private context: AudioContext | null = null; private gain: GainNode | null = null; private node: AudioBufferSourceNode | null = null; private bytes: Uint8Array | null = null; private sound: AudioBuffer | null = null;
  private wanted = false; private hidden = false; private level = .7; private place = 0; private began = 0; private decoding = false; private timer: ReturnType<typeof setTimeout> | undefined; private tell: (silent: boolean) => void = () => {};

  /** Somebody could hear it now, if the browser allows sound. */
  get on() { return this.wanted && this.level > 0 && !!this.context; }
  /** It is heard. */
  get playing() { return this.on && !!this.node && this.context!.state === 'running'; }
  /** Seconds in the recording. */
  get at() { return this.node ? placeAt(this.context!.currentTime - this.began) : this.place; }

  open(tell: (silent: boolean) => void = () => {}) {
    if (this.context) return; this.tell = tell; let c: AudioContext; try { c = this.context = new AudioContext({ latencyHint: 'playback' }); } catch { return; }
    this.gain = c.createGain(); this.gain.gain.value = 0; this.gain.connect(c.destination); c.onstatechange = () => { this.say(); this.sync(); }; this.wake(); setTimeout(() => this.say(), 400);
  }
  give(bytes: Uint8Array) { this.bytes = bytes; this.sync(); }
  want(on: boolean) { if (on === this.wanted) return; this.wanted = on; if (on) this.wake(); this.say(); this.sync(); }
  /** 0 … 1; 0 = off. */
  volume(v: number) { if (v === this.level) return; const was = this.on; this.level = v; if (this.on && !was) this.wake(); this.say(); this.sync(TURN); }
  /** From a key or a click: browsers allow sound only after one. */
  unlock() { if (this.on && this.context!.state !== 'running') this.wake(); }
  /** The page cannot be seen: silent at once, and later it goes on at the same place. */
  hide(hidden: boolean) { if (hidden === this.hidden) return; this.hidden = hidden; if (hidden) this.context?.suspend().catch(() => {}); else if (this.on) this.wake(); }
  dispose() { clearTimeout(this.timer); this.wanted = false; this.context?.close().catch(() => {}); this.context = this.gain = this.node = this.sound = null; }

  private wake() { if (!this.hidden) this.context?.resume().catch(() => {}); }
  private say() { if (this.context) this.tell(this.on && !this.hidden && this.context.state !== 'running'); }
  private fade(to: number, time: number) { const g = this.gain!.gain, t = this.context!.currentTime; g.cancelScheduledValues(t); g.setTargetAtTime(to, t, time); }
  private sync(time?: number) {
    const c = this.context; if (!c) return; clearTimeout(this.timer);
    if (this.on) { if (this.node) this.fade(LOUD * this.level, time ?? IN); else if (this.bytes && !this.decoding) void this.begin(); return; }
    if (this.node) { this.fade(0, OUT); this.timer = setTimeout(() => this.end(), OUT * 5e3); } else if (c.state === 'running') c.suspend().catch(() => {});
  }
  /** Also before the browser allows it: then everything is ready, and the clock of the context stands still until the key comes. */
  private async begin() {
    const c = this.context!; this.decoding = true; try { this.sound = await c.decodeAudioData(this.bytes!.slice().buffer as ArrayBuffer); } catch (e) { console.warn('no music:', String(e)); this.bytes = null; return; } finally { this.decoding = false; }
    // the player may have gone on meanwhile
    if (!this.on || this.context !== c) { this.sound = null; return; } const q = this.node = c.createBufferSource(); q.buffer = this.sound; q.loop = true; q.loopStart = LOOP.from; q.loopEnd = LOOP.to; q.connect(this.gain!); q.start(0, this.place); this.began = c.currentTime - this.place; this.fade(LOUD * this.level, this.place ? IN : TURN);
  }
  private end() { if (!this.node) return; this.place = this.at; this.node.stop(); this.node.disconnect(); this.node = this.sound = null; this.context!.suspend().catch(() => {}); }
}
