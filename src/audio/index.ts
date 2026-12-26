/** The sound of the game. Everything is synthesised live in the audio thread (synth.ts); this class loads the data, starts the audio thread and tells it once per picture what the car does.
 *
 *   const audio = new GameAudio(); await audio.load('assets/');            before the first click: the audio thread prepares itself; the recordings of crashes follow by themselves
 *   button: audio.start();                                                 browsers allow sound only after a click or a key
 *   once: audio.setSolids(track.solids);                                   what the car can run into: wood, stone, metal
 *   every picture: audio.update(car, events, weather, view, dt, damage);   no call for a third of a second = silence
 *
 * A replay needs nothing more: the clock of the car (car.t) tells when it is held, when it winds (both silent) and when it runs in slow motion (everything gets slower and deeper together). */
import type { EngineBeat } from '../cars.ts';
import type { CarEvent, CarState, Weather } from '../types.ts';
import type { DamageNow } from '../damage/types.ts';
import { loadPack, parsePack } from '../core/pack.ts';
import { curve } from '../game/mat.ts';
import { type Clips, unpackClips } from './clips.ts';
import { BEEPS, Controls, type AudioView } from './controls.ts';
import { SR } from './dsp.ts';
import type { SoundArrays, SoundData, SoundMeta } from './kit.ts';
import type { ToWorklet } from './worklet.ts';
import workletUrl from './worklet.ts?worker&url';

export { Ears, type AudioView } from './controls.ts';
export type BeepKind = keyof typeof BEEPS;

/** Reads audio.pack into plain arrays. */
export async function loadSound(url: string, onProgress?: (part: number) => void, bytes?: Uint8Array): Promise<SoundData> {
  const p = bytes ? parsePack<SoundMeta>(bytes, url) : await loadPack<SoundMeta>(url, onProgress ? (n, all) => onProgress(all ? n / all : 0) : undefined), arrays: SoundArrays = {}; await Promise.all(Object.keys(p.entries).map(async k => { arrays[k] = { shape: p.shape(k), data: await p.get(k) as Float32Array }; })); return { meta: p.meta, arrays };
}
/** Reads crash.pack. The browser decodes Opus without a click, too. */
export const loadClips = (bytes: Uint8Array): Promise<Clips> => unpackClips(bytes, async ogg => (await new OfflineAudioContext(1, 1, SR).decodeAudioData(ogg.slice().buffer as ArrayBuffer)).getChannelData(0));
/** Adds the synthesiser to an audio context (also to an OfflineAudioContext). Resolves when it is ready to play. */
export async function addSynth(ctx: BaseAudioContext, data: SoundData): Promise<{ node: AudioWorkletNode; ready: Promise<void> }> {
  await ctx.audioWorklet.addModule(workletUrl); const node = new AudioWorkletNode(ctx, 'rally-synth', { numberOfInputs: 0, numberOfOutputs: 1, outputChannelCount: [2] }), ready = new Promise<void>((ok, bad) => { node.port.onmessage = e => { if (e.data.ready) ok(); else if (e.data.error) bad(new Error(e.data.error)); }; }); node.port.postMessage({ data } satisfies ToWorklet); return { node, ready };
}

/** How open the land is along the road: one number, a curve over the metres of its data, or null = Trollvei, of which the sound knows every metre. */
export type Openness = number | readonly (readonly [s: number, open: number])[] | null;
export class GameAudio {
  /** null until load(); state of the browser's audio */ context: AudioContext | null = null;
  /** the synthesiser in it (to connect a meter) */ get output(): AudioNode | null { return this.node; }
  private data: SoundData | null = null; private clips: Promise<Clips | null> | null = null; private node: AudioWorkletNode | null = null; private making: Promise<void> | null = null; private controls = new Controls(); private time = 0; private paused = false; private sleep = 0; private wanted = false; private held = false;

  /** base = folder of the assets ("assets/"). `bytes`, `crash` = content of audio/audio.pack and audio/crash.pack when somebody else loads them; `beat` = the engine, missing = that of the first car. */
  async load(base: string, onProgress?: (part: number) => void, bytes?: Uint8Array, crash?: Promise<Uint8Array>, beat?: EngineBeat, /** length of the stage when it is driven from its end */ back = 0, /** another road than that of the film, without its repair patches: how open the land beside it is, 1 = nothing answers from a wood */ open: Openness = null, snow = false): Promise<void> {
    this.clips = (crash ?? fetch(base + 'audio/crash.pack').then(async r => new Uint8Array(await r.arrayBuffer()))).then(loadClips).catch(e => { console.warn('crashes stay silent:', String(e)); return null; });
    const d = this.data = await loadSound(base + 'audio/audio.pack', onProgress, bytes); d.beat = beat; this.road(back, open, snow);
    // an audio context may exist before the first click, it only has to wait; the synthesiser is built meanwhile (half a second in the audio thread)
    try { await this.make(); } catch { this.context = null; this.making = null; /* start() tries again */ }
  }
  /** Another road under the same car: back and open as in load(); snow = it is covered with it. */
  road(back: number, open: Openness, snow = false) { const d = this.data, C = this.controls; if (!d) return; C.back = back; C.snow = snow; C.open = open !== null ? typeof open === 'number' ? new Float32Array(2).fill(open) : Float32Array.from({ length: Math.ceil(open[open.length - 1][0] / d.meta.openStep) + 1 }, (_, i) => curve(open, i * d.meta.openStep)) : d.arrays.open.data as Float32Array; C.openStep = d.meta.openStep; C.patch = open !== null ? null : d.arrays.patch.data as Uint8Array; C.reset(); C.events.length = 0; }
  /** Another engine. The audio thread builds it in half a second and is silent for that long. */
  engine(beat: EngineBeat) { if (!this.data) return; this.data.beat = beat; this.send({ beat }); }
  private make() {
    return this.making ??= (async () => { const c = this.context = new AudioContext({ sampleRate: SR, latencyHint: 'interactive' }), { node, ready } = await addSynth(c, this.data!); this.node = node; ready.catch(e => console.warn('sound:', e.message)); node.connect(c.destination); if (this.paused) this.send({ pause: true }); this.clips?.then(clips => { if (clips) { this.send({ clips }); this.clips = null; } }); })();
  }
  private send(m: ToWorklet) { this.node?.port.postMessage(m); }

  /** Call it from a click or a key. */
  async start(): Promise<void> { if (!this.data) return; this.wanted = true; const resume = this.context?.resume(); await this.make(); await (resume ?? this.context!.resume()); if (this.paused) this.setPaused(true); }

  /** The things beside the road (Track.solids): a tree sounds different from a stone. */
  setSolids(solids: ArrayLike<{ type: string }> | null) { this.controls.solids = solids; }
  /** Once per picture. dt = seconds since the last picture, on the clock of the game. */
  update(car: CarState, events: readonly CarEvent[], weather: Weather, view: AudioView, dt: number, damage: DamageNow | null = null) {
    const C = this.controls; if (!this.wanted || this.paused || dt <= 0 || this.context?.state !== 'running') { C.reset(); C.events.length = 0; return; }
    C.update(car, events, weather, view, dt, damage); this.time += Math.min(dt, .25) * C.rate;
    // a replay that is held or winds is silent: no engine that hums the same note for ever
    if (C.still !== this.held) { this.held = C.still; this.send({ pause: this.held }); } if (this.held) { C.events.length = 0; return; }
    this.send({ row: C.row.slice(), events: C.events.length ? Float32Array.from(C.events) : null, time: this.time }); C.events.length = 0;
  }

  /** 0 … 1 each. master .8 = loudness of the film; 0 = silent. */
  setVolumes(master: number, engine: number, effects: number) { this.controls.volumes = [master, engine, effects]; }
  /** Fades out in 30 ms and lets the audio thread sleep. */
  setPaused(paused: boolean) {
    this.paused = paused; clearTimeout(this.sleep); this.send({ pause: paused || this.held }); const c = this.context; if (!c || !this.wanted) return; if (paused) this.sleep = setTimeout(() => { if (this.paused) c.suspend().catch(() => {}); }, 250) as unknown as number; else c.resume().catch(() => {});
  }
  /** Signals of the time keeper. */
  beep(kind: BeepKind) { if (this.wanted) this.send({ beep: BEEPS[kind] }); }
  dispose() { clearTimeout(this.sleep); this.wanted = false; this.send({ end: true }); this.node?.disconnect(); this.context?.close().catch(() => {}); this.node = null; this.context = null; this.making = null; }
}
