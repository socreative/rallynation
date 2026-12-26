/** Between the game and src/audio: where the listener is, when to beep, when to be quiet. */
import type { HudState, Phase, Settings } from '../types';
import { Ears, GameAudio, type Openness } from '../audio/index';
import { Music } from '../audio/music';
import type { EngineBeat } from '../cars';
import type { Loader } from '../core/loader';
import type { Moment } from './frame';

/** A moment of the game; its track knows what the car has run into. */
type Heard = Moment & { track?: { solids: ArrayLike<{ type: string }> } };

/** The drive behind the menu and behind the time card is heard from farther away. */
const BEHIND: Partial<Record<Phase, number>> = { menu: .4, finish: .6 };
/** The same behind the menu while there is music. */
const UNDER = .25;

export class Sound {
  private audio: GameAudio | null = null; private started = false; private ears = new Ears(); private stopped = false; private hidden = false; private count = 0; private splits = 0; private phase: Phase | '' = ''; private volumes = [.8, 1, 1]; private music = new Music();

  private beat: EngineBeat | undefined; private back = 0; private land: Openness = null; private snow = false;

  /** The engine of the car. Before load(), or when the player takes another car. */
  engine(beat: EngineBeat) { if (beat === this.beat) return; this.beat = beat; this.audio?.engine(beat); }
  /** The road. back = its length when it is driven from its end, else 0; open = how open the land beside it is, 1 = no wood at all; null = Trollvei, of which the sound knows every metre. Before load(), or when the player takes another stage. */
  road(back: number, open: Openness, snow = false) { this.back = back; this.land = open; this.snow = snow; this.audio?.road(back, open, snow); }

  async load(loader: Loader) { const a = new GameAudio(); const crash = loader.bytes('audio/crash.pack'); crash.catch(() => { }); await a.load(loader.base, undefined, await loader.bytes('audio/audio.pack'), crash, this.beat, this.back, this.land, this.snow); this.audio = a; this.volume(); }
  /** Music from now on, long before the rest is there. silent = it waits for a key or a click. */
  async open(loader: Loader, silent: (on: boolean) => void) { this.music.want(true); this.music.open(on => { silent(on); this.volume(); }); try { this.music.give(await loader.bytes('music/menu.ogg')); } catch (e) { silent(false); console.warn('no music:', String(e)); } }
  /** Browsers allow sound only after a key or a click. */
  unlock() { this.music.unlock(); if (!this.audio || this.started) return; this.started = true; this.audio.start().catch(e => { this.started = false; console.warn('sound:', String(e)); }); }
  settings(s: Settings) { this.volumes = [s.volume, s.engineVolume, s.effectsVolume]; this.music.volume(s.volume * s.musicVolume); this.volume(); }
  private volume() { const [a, b, c] = this.volumes; this.audio?.setVolumes(a * (this.phase === 'menu' && this.music.playing ? UNDER : this.phase && BEHIND[this.phase] || 1), b, c); }
  /** the page cannot be seen */
  hide(hidden: boolean) { this.hidden = hidden; this.music.hide(hidden); this.audio?.setPaused(this.stopped || hidden); }

  /** Once per picture, after the game. held = the replay stands still. */
  update(g: Heard, hud: HudState, dt: number, held: boolean, wiperPhase?: number) {
    const A = this.audio, old = this.phase, ph = hud.phase; if (ph !== old) { this.phase = ph; this.music.want(ph === 'menu'); this.volume(); } if (!A) return; const stop = ph === 'pause' || held; if (stop !== this.stopped) { this.stopped = stop; A.setPaused(stop || this.hidden); } if (stop) return;
    const v = g.view, mode = v.mode === 'trackside' && v.shot === 'cabin' ? 'cockpit' : v.mode; if (v.cut) this.ears.look(mode, v.matrix, g.car, 0); A.setSolids(g.track?.solids ?? null); A.update(g.car, g.events, g.weather, this.ears.look(mode, v.matrix, g.car, dt, wiperPhase), dt, g.damage);
    // ---- the clock: five seconds, go, splits, finish
    if (ph === 'countdown') { const n = Math.max(0, Math.ceil(hud.countdown)); if (old === 'countdown' && n !== this.count) A.beep(n ? 'count' : 'go'); else if (old !== 'countdown' && old !== 'pause') A.beep('count'); this.count = n; }
    else if (ph === 'drive') { if (old === 'countdown' && this.count > 0) A.beep('go'); this.count = 0; if (hud.splits.length > this.splits) A.beep('split'); } else if (ph === 'finish' && old === 'drive') A.beep('finish'); this.splits = hud.splits.length;
  }
  dispose() { this.music.dispose(); this.audio?.dispose(); this.audio = null; }
}
