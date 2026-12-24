/**
 * Another car or another stage while the page stays (docs/app.md).
 *
 * A car is loaded as soon as it is chosen; the old one stands there until the new one is complete. A stage is only marked: the menu shows its name, map and times. It is loaded when the player starts, unless it is the road that is
 * there already, driven the other way round: that takes a moment and is done at once. Another weather only needs a new game; "random" is drawn at every start from the menu. Everything happens one after another. When something goes wrong in the middle, the page starts again with the choice.
 */
import { CARS, onDry, saveCarId, type CarId, type CarSpec } from '../cars';
import { saveStageId, STAGES, type RoadId, type StageId, type StageSpec } from '../stages';
import { View } from '../core/loader';
import { draw, loadSky, lookOn, saveSky, type Day, type Sky } from '../game/day';
import { fingerprint } from '../game/record';
import { isDry, type Look } from '../game/stage';
import { loadBest } from '../game/tape';
import { Track } from '../world/track';
import type { App } from './app';
import type { Choice } from './choice';
import { Loading, type Plan } from './loading';

/** Work before the start and the time that it takes in comparison. */
const CAR: Plan = [['Car', 5]], ROAD: Plan = [['Light', 2], ['Road', 1], ['Land', 1], ['Sun', 1], ['Pictures', 1.5]];

/** A file did not come: nothing has been changed yet. */
export class Absent extends Error {}

export class Changes {
  /** what the player has chosen. What is loaded: app.spec, app.stage */
  readonly want: Choice; /** the weather that the player has chosen for single stages */ private weather: Sky; /** the last draw, null = nothing has been drawn yet */ private drawn: Look | null = null;
  private work: Promise<void> | null = null; private loading: Loading | null = null; private asked = 0;
  /** another road that somebody looks at in the menu: only its line and its numbers */
  private near: { road: RoadId; track: Promise<Track> } | null = null;

  constructor(private app: App) { const p = app.p; this.want = { car: app.spec, stage: app.stage }; this.weather = p.film !== null ? 'own' : p.look ?? (p.ui && !p.test ? loadSky() : 'own'); }

  /** A season (career.ts) brings a car and a stage of its own. They are not what the player has chosen for single stages: that comes back with home(). */
  visit(car: CarSpec, stage: StageSpec) { this.own ??= { ...this.want }; this.want.car = car; this.want.stage = stage; this.chosen(); }
  home() { if (!this.own) return; Object.assign(this.want, this.own); this.own = null; this.chosen(); }
  private own: Choice | null = null;
  /** Something is on its way. */
  get busy() { return !!this.work; }
  car(id: CarId) { this.address('drive', id, saveCarId(id)); this.want.car = CARS[id]; this.chosen(); }
  stage(id: StageId) { this.address('stage', id, saveStageId(id)); this.want.stage = STAGES[id]; this.chosen(); }
  sky(v: Sky) { this.address('look', v, saveSky(v)); this.weather = v; this.fresh(); this.tell(); }
  /** The weather of a single stage: what is chosen, or what was drawn, as far as the road knows it. */
  lookOn(stage: StageSpec): Look { return lookOn(stage.road, this.weather === 'random' ? this.app.day : this.weather); }
  /** The same for the interface; in a rally the timetable decides. */
  day(stage: StageSpec): Day { const q = this.app.career?.look ?? null, look = q ?? this.lookOn(stage); return { sky: q ? look : this.weather, look }; }
  /** The game has the weather that belongs to it. */
  private fresh() { const A = this.app; if (A.game && !this.work && !A.career.active && A.game.look !== this.lookOn(A.stage)) A.deal(); }
  /** Everything that is chosen is loaded. */
  get ready() { return !this.work && this.want.car === this.app.spec && this.want.stage === this.app.stage; }

  /** Loads what is missing behind the loading page, then the car goes to the start line. */
  async start(go: () => void) {
    if (this.weather === 'random' && !this.app.career.active && !this.loading) { this.app.day = this.drawn = draw(this.want.stage.road, this.drawn); this.tell(); }
    if (this.ready) { this.fresh(); return go(); } if (this.loading) return; const A = this.app, ui = A.ui!, near = this.settled, loading = this.loading = new Loading((x, step, detail) => ui.loading(x, step, detail), () => A.files.note, () => A.files.online, [...near ? [] : CAR, ...this.want.stage.road === A.stage.road ? [] : ROAD]);
    ui.again(); try {
      const { car } = this.want; if (!near) await loading.run('Car', 5, () => this.follow()); const { stage } = this.want; if (this.own && A.spec !== car) { this.want.car = car; throw new Absent('the car of the season'); }
      if (stage !== A.stage) { const track = await this.track(stage).catch(e => { throw new Absent(String(e)); }); this.near = null; A.files.onProgress = loading.arrived; await A.takeRoad(stage, track, loading); }
      this.fresh(); this.tell(); ui.ready(); go();
    } catch (e) { if (e instanceof Absent) ui.back('The stage did not arrive. Check the connection.'); else this.again(e); } finally { this.loading = null; }
  }

  // ---------------------------------------------------------------- one after another
  /** The car is there, and the stage as far as it is loaded before the start. */
  private get settled() { const { car, stage } = this.want, A = this.app; return !this.work && car === A.spec && (stage === A.stage || stage.road !== A.stage.road); }
  private chosen() { this.tell(); void this.look(); if (!this.settled) void this.follow().catch(e => this.again(e)); }
  private follow(): Promise<void> { return this.work ??= this.run().finally(() => { this.work = null; this.app.files.onProgress = () => {}; this.app.ui?.busy(''); }); }
  private async run() {
    const A = this.app, W = this.want; for (;;) {
      if (W.car !== A.spec) {
        const car = W.car; A.files.onProgress = (part, file) => { this.loading?.arrived(part, file); A.ui?.busy(A.files.online && part < 1 ? `${Math.floor(part * 100)} %` : 'loading'); }; A.ui?.busy('loading');
        try { await A.takeCar(car, () => W.car === car); } catch (e) { if (!(e instanceof Absent)) throw e; if (W.car === car) { W.car = A.spec; if (!this.own) saveCarId(W.car.id); this.tell(); A.ui?.say(`The ${car.name} did not arrive. Check the connection.`); } } this.tell();
      } else if (W.stage !== A.stage && W.stage.road === A.stage.road) { await A.turn(W.stage); this.tell(); } else return;
    }
  }
  /** Something broke in the middle: the page starts again, the choice is kept. */
  private again(e: unknown) { console.error('the change did not work, the page starts again:', e); location.reload(); }

  // ---------------------------------------------------------------- what the menu shows
  private tell() { const { car, stage } = this.want, A = this.app; A.ui?.choose(car, A.career.shown(stage), car === A.spec && stage === A.stage ? undefined : A.p.test ? null : loadBest(car.id, stage.id, isDry(this.day(stage).look, stage.road))?.time ?? null, this.day(stage)); if (stage.road === A.track.roadId) this.show(A.track); }
  /** Map, length and table of the stage that is chosen, before anything else of it is there. */
  private async look() { const n = ++this.asked, { stage } = this.want; if (stage.road === this.app.track.roadId) return; try { const t = await this.track(stage); if (n === this.asked) this.show(t); } catch (e) { console.warn('no map:', String(e)); } }
  show(track: Track) {
    const { car, stage } = this.want, A = this.app, ui = A.ui, l = track.line, T = track.on(stage), { from, to } = T.course, n = l.x.length - 1, at = (s: number) => Math.round(s / track.length * n), way = (q: Float32Array) => stage.back ? q.slice(n - at(to), n - at(from) + 1).reverse() : q.subarray(at(from), at(to) + 1); if (!ui) return; ui.setTrack(way(l.x), way(l.y), way(l.z), to - from);
    ui.board = () => { track.use(); try { return fingerprint(T, (isDry(this.day(stage).look, stage.road) ? onDry(car) : car).p); } finally { A.track.use(); } };
  }
  private track(stage: StageSpec): Promise<Track> {
    const A = this.app; if (stage.road === A.track.roadId) return Promise.resolve(A.track); if (this.near?.road === stage.road) return this.near.track;
    const f = new View(A.files, stage.files), track = Promise.all([f.pack('stage/track.pack'), f.pack('stage/run.pack')]).then(([a, b]) => Track.from(a, b)).then(t => { A.track.use(); return t; }), near = this.near = { road: stage.road, track }; track.catch(() => { if (this.near === near) this.near = null; }); return track;
  }
  /** A browser that keeps nothing is told by the address, and what the address asked for is over. */
  private address(key: 'drive' | 'stage' | 'look', id: string, kept: boolean) { const u = new URL(location.href); if (kept) u.searchParams.delete(key); else u.searchParams.set(key, id); if (u.href !== location.href) history.replaceState(null, '', u); }
}
