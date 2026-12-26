/**
 * The interface of the game: loading screen, menu, instruments, time card. DOM and CSS on top of the canvas, no framework.
 *
 *   const ui = new UI(document.body, loadSettings(), { start, restart, resume, menu, replay, settings, fullscreen });
 *   ui.setTrack(x, y, z, length); ui.loading(.1, 'Road'); … ui.ready();
 *   every frame: game.input.enabled = !ui.modal; ui.update(game.hud, game.playRate);
 *
 * The pages follow hud.phase. While one is open (ui.modal) the interface reads keyboard and gamepad itself and keeps the keys away from the game.
 */
import { GAME } from '../name';
import './typeface.css';
import './ui.css';
import { isFree, PRIZES } from '../career/prize';
import { CARS, type CarId, type CarSpec } from '../cars';
import type { Day, Sky } from '../game/day';
import { isDry, lookText, looksOf } from '../game/stage';
import { loadBest } from '../game/tape';
import { metres, placeOf, PLACES, STAGES, stagesIn, type PlaceSpec, type StageId, type StageSpec } from '../stages';
import type { HudState, Phase, Settings } from '../types';
import { isHandheld } from './device';
import { h } from './dom';
import { loadDriver, saveDriver, type Driver } from './driver';
import { EntryForm } from './entry';
import { clock, distance } from './format';
import { CareerPages, careerNote, rallyCard, type Desk } from './career';
import { Hud } from './hud';
import { StageMap } from './map';
import { AUTHOR } from './author';
import { card, controlsPage, creditsPage, fatalPage, loadPage, roadOn, stageLine, madeBy, slowGpuNote, type LoadPage } from './pages';
import { addEntry, type Entry } from './results';
import { cut } from '../net/rules';
import { Scores, server, type Table } from '../net/scores';
import { saveSettings } from './settings';
import { TimesPage, standing } from './times';
import { List, SettingsRows, hint, type Nav } from './widgets';

export interface UIEvents { start(): void; restart(): void; resume(): void; menu(): void; replay(): void; settings(s: Settings): void; fullscreen(): void; /** another car is wanted; missing = there is no choice */ car?(id: CarId): void; /** another stage is wanted; missing = there is no choice */ stage?(id: StageId): void; /** other weather is wanted; missing = there is no choice */ sky?(v: Sky): void; /** the championship; missing = there is none */ career?: Desk }
/** test: nobody plays. The entry form stays away, no time is kept. Missing = the browser decides: one without a window or steered by a program belongs to a test. */
export interface UIOptions { test?: boolean; /** table of the world, only for tests of the interface */ table?: Table; /** the car that is driven */ car?: CarSpec; /** the stage that is driven */ stage?: StageSpec; /** and the weather */ day?: Day }
/** pad = the button of a gamepad, not a key */
interface Page { name: string; el: HTMLElement; nav(n: Nav, pad?: boolean): boolean; open(): void }

const KEYS: Record<string, Nav> = { ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', Enter: 'ok', NumpadEnter: 'ok', Space: 'ok', Escape: 'back', Backspace: 'back' };
/** On the entry form all other keys write. */
const FORM: Record<string, Nav> = { ArrowUp: 'up', ArrowDown: 'down', Enter: 'ok', NumpadEnter: 'ok', Escape: 'back' };
/** Milliseconds between the finish line and the time card: the instruments stand still, the game shows the car from inside for as long. */
const STAND = 1600;
const PAD: Record<number, Nav> = { 12: 'up', 13: 'down', 14: 'left', 15: 'right', 0: 'ok', 1: 'back', 2: 'del', 9: 'ok' };

const robot = () => navigator.webdriver || /Headless/.test(navigator.userAgent);
export class UI {
  readonly el = h('div', 'ui');
  /** Who made it, on every page (author.ts: badge). */
  private made: HTMLAnchorElement | null = AUTHOR.badge ? madeBy() : null;
  private hud = new Hud(); private load: LoadPage; private pages: Page[] = []; private s: Settings; private phase: Phase | '' = ''; private isReady = false; private dead = false; private quiet = false; private map: StageMap | null = null; private raf = 0;
  private gpu: string | null = null; private entry: Entry | null = null;                              // name of a slow graphics card; the last run, as it stands in the list of best times
  private mine = new Set<string>(); private held = new Set<Nav>(); private repeatAt = 0; private guard = 0; private moved = 0; private cursor = true; private due = 0; private driver: Driver = loadDriver(); private test: boolean; private car: CarSpec; private stage: StageSpec; private day: Day; private scores: Scores; private world: Promise<unknown> | null = null;
  /** Number of the physics and the stage, fingerprint() of src/game/record.ts: which table of the world belongs to this game. Asked for when the table is needed for the first time. */
  board: (() => number) | null = null;

  constructor(readonly root: HTMLElement, settings: Settings, private on: UIEvents, o: UIOptions = {}) {
    this.test = o.test ?? robot(); this.car = o.car ?? CARS.varg; this.stage = o.stage ?? STAGES.trollvei; this.day = o.day ?? { sky: 'own', look: 'own' }; this.load = loadPage(this.stage, this.foreseen); this.scores = new Scores(o.table ?? server); this.s = { ...settings }; if (isHandheld()) this.el.dataset.input = 'touch'; this.el.append(this.hud.el, this.load.el, ...this.made ? [this.made] : []); this.made?.addEventListener('mousedown', e => e.preventDefault()); root.append(this.el); this.apply(); this.show('loading');
    const desk = on.career; if (desk) this.season = new CareerPages({ desk, units: () => this.s.units, name: () => this.driver.name, car: () => this.car.id, open: p => this.open(p), close: () => this.close(), side: (name, title, list, back, extra) => this.side(name, title, list, back, extra), back: () => this.backHint(), named: go => { if (this.test || this.driver.entered) go(); else this.open(this.entryPage(true, go)); } });
    this.resize(); addEventListener('resize', this.resize); addEventListener('keydown', this.keydown, true); addEventListener('keyup', this.keyup, true); addEventListener('pointermove', this.pointer, true); addEventListener('gamepadconnected', this.plugged);
    this.tick();
  }
  private season: CareerPages | null = null;
  /** The stage that runs belongs to a season. */
  private get rally() { return this.on.career?.active ? this.on.career : null; }
  /** A worn car drives with other numbers: its times belong into no list. */
  private get listed() { return !this.rally || this.rally.counts; }
  /** The weather is drawn at every start; a road that knows only one kind of day has nothing to draw. */
  private get surprise() { return this.day.sky === 'random' && looksOf(this.stage.road).length > 1; }
  /** The weather as far as anybody can know it: what is drawn at the start is told at the start. */
  private get foreseen() { return this.surprise ? null : this.day.look; }
  private get dry() { return isDry(this.day.look, this.stage.road); }
  /** The loading page moves by itself. */
  private tick = () => { this.raf = this.isReady ? 0 : requestAnimationFrame(this.tick); this.load.tick(); };

  /** A page is open: the game must not react to keys, buttons and the mouse. */
  get modal() { return !this.isReady || this.pages.length > 0 || this.dead; }

  /** Centre line of the stage in world metres (any number of samples), for all maps. */
  setTrack(x: ArrayLike<number>, y: ArrayLike<number>, z: ArrayLike<number>, length: number) { this.map = new StageMap(x, y, z, length); this.load.setMap(this.map); this.hud.setMap(this.map); this.refresh?.(); }
  /** Settings that were changed somewhere else. */
  setSettings(s: Settings) { this.s = { ...s }; this.apply(); }
  /** The browser seems to draw with the built-in graphics chip: menu and pause say how to change that. May be called at any time, name = adapter.info.description. */
  slowGpu(name: string) { if (this.gpu !== null) return; this.gpu = name; const p = this.pages[0]; if (p && (p.name === 'menu' || p.name === 'pause')) p.el.append(slowGpuNote(name)); }
  /** progress 0…1, step = what is being loaded or built, for example "Trees"; detail = a second line, for example "48 of 190 MB" */
  loading(progress: number, step: string, detail?: string) { this.load.set(progress, step, detail); }
  /** The browser waits for a key or a click before it lets anything be heard: the loading page says so. */
  silent(on: boolean) { this.quiet = on; this.load.silent(on); }
  /** Another car, stage or weather is chosen; it need not be loaded yet. best = the best time with it, missing = that of the running game (hud.best). For another stage setTrack() and board have to follow. */
  choose(car: CarSpec, stage: StageSpec, best?: number | null, day: Day = this.day) {
    const other = car !== this.car || stage !== this.stage || isDry(day.look, stage.road) !== this.dry; this.day = day; if (stage !== this.stage) this.map = null; this.car = car; this.stage = stage; this.best = best; if (other) { this.scores.leave(); this.board = null; this.world = this.entry = null; } this.refresh?.();
  }
  /** What is being done with the car, behind its name in the menu; '' = nothing. */
  busy(text: string) { if (text === this.work) return; this.work = text; this.refresh?.(); }
  /** One line in the menu that something did not work. */
  say(text: string) { this.notice = text; this.refresh?.(); }
  /** Something has to be loaded before the start: the loading page comes back until ready() or back(). */
  again() { this.shut(); this.phase = ''; this.load.el.remove(); this.load = loadPage(this.stage, this.day.look); this.load.silent(this.quiet); if (this.map) this.load.setMap(this.map, true); this.hud.el.after(this.load.el); this.notice = ''; this.show('loading'); if (this.isReady) { this.isReady = false; this.tick(); } }
  /** It did not come: back to the menu, which says why. */
  back(why: string) { this.notice = why; this.isReady = true; }
  /** Everything is there: the loading screen goes away with the next update(). */
  ready() { this.load.set(1, ''); this.isReady = true; }

  /** Every frame. rate = speed of the replay (game.playRate), only to name it. */
  update(s: HudState, rate = 1) {
    if (this.dead || !this.isReady) return;
    if (s.phase !== this.phase) this.enter(s.phase, s); if (this.due && performance.now() > this.due) this.finish(s); if (this.pages.length) this.pad(); else this.hud.update(s, rate);
    const cursor = this.pages.length > 0 || performance.now() - this.moved < 1500; if (cursor !== this.cursor) { this.cursor = cursor; document.documentElement.style.cursor = cursor ? '' : 'none'; }
  }

  /** Something that cannot be repaired. */
  fatal(title: string, text: string) { this.stop(fatalPage(title, [text])); }
  /** The browser has no WebGPU or no usable graphics card. */
  unsupported(reason = '') { this.stop(fatalPage('', [], reason)); }
  deviceLost(reason = '') { this.stop(fatalPage('The graphics\u00a0card has stopped', ['The driver was restarted, or the browser took the card away.', 'Your best times are safe. If it happens again, lower Graphics in the settings.'], reason)); }
  private stop(el: HTMLElement) { this.dead = this.isReady = true; this.pages = []; this.el.replaceChildren(el, ...this.made ? [this.made] : []); this.show('fatal'); document.documentElement.style.cursor = ''; el.querySelector('button')?.focus(); }

  dispose() { cancelAnimationFrame(this.raf); this.isReady = true; removeEventListener('resize', this.resize); removeEventListener('keydown', this.keydown, true); removeEventListener('keyup', this.keyup, true); removeEventListener('pointermove', this.pointer, true); removeEventListener('gamepadconnected', this.plugged); this.el.remove(); document.documentElement.style.fontSize = document.documentElement.style.cursor = ''; }

  // ------------------------------------------------------------------ pages
  private show(name: string) { this.el.dataset.page = name; if (this.made) this.made.tabIndex = name === 'drive' ? -1 : 0; }
  private enter(p: Phase, s: HudState) {
    this.phase = p; this.due = 0; this.el.dataset.phase = p; const l = this.load.el; if (l.isConnected && !l.classList.contains('gone')) { l.classList.add('gone'); setTimeout(() => l.remove(), 900); }
    this.shut();
    if (p === 'countdown') this.hud.road = roadOn(this.day.look, this.stage.road).replace(/^./, c => c.toUpperCase()); this.hud.rally = !!this.rally; if (p === 'menu') { this.open(this.menuPage(s)); if (this.rally) this.open(this.season!.rally()); } else if (p === 'pause') this.open(this.pausePage(s)); else if (p === 'finish' && this.known(s)) this.finish(s); else { this.show('drive'); (document.activeElement as HTMLElement | null)?.blur?.(); this.hud.touch(); if (p === 'finish') { this.due = performance.now() + STAND; this.send(s); } }
  }
  private shut() { for (const q of this.pages) q.el.remove(); this.pages = []; this.refresh = null; }
  private open(p: Page) { this.pages.at(-1)?.el.classList.add('under'); this.pages.push(p); this.el.append(p.el); this.show(p.name); this.held = this.buttons(); p.open(); }
  private close() { if (this.pages.length < 2) return; this.pages.pop()!.el.remove(); const top = this.pages.at(-1)!; top.el.classList.remove('under'); this.show(top.name); top.open(); }
  private apply() { this.hud.units = this.s.units; this.hud.el.classList.toggle('off', !this.s.hud); this.el.classList.toggle('bare', !this.s.hud); }
  private change(s: Settings) { saveSettings(s, this.s); this.s = s; this.apply(); this.on.settings({ ...s }); }

  /** writes the names, times and notes of the menu again */ private refresh: (() => void) | null = null; private best: number | null | undefined; private work = ''; private notice = '';
  private menuPage(s: HudState): Page {
    const list: List = new List([...(this.season ? [{ label: 'Career', note: ' ', run: () => this.season!.enter() }] : []),
      { label: 'Start stage', note: ' ', run: () => { if (this.test || this.driver.entered) this.on.start(); else this.open(this.entryPage(true)); } },
      ...(this.on.stage ? [{ label: 'Stage', note: ' ', run: () => this.open(this.placePage()) }] : []),
      ...(this.on.sky ? [{ label: 'Weather', note: ' ', run: () => this.open(this.skyPage()) }] : []),
      ...(this.on.car ? [{ label: 'Car', note: ' ', run: () => this.open(this.carPage()) }] : []),
      { label: 'Best times', note: ' ', run: () => this.open(this.timesPage()) }, { label: 'Driver', note: ' ', run: () => this.open(this.entryPage(!this.test && !this.driver.entered)) },
      { label: 'Settings', run: () => this.open(this.settingsPage()) }, { label: 'Controls', run: () => this.open(this.plain('controls plate', controlsPage())) }, { label: 'Credits', run: () => this.open(this.plain('credits plate', creditsPage())) }, { label: 'Full screen', run: () => this.on.fullscreen() }], 480, 56);
    if (this.season && !this.on.career!.season) list.index = 1; const line = h('p'), warn = h('p', 'warn'), page = this.side('menu', h('header', '', h('h1', '', GAME), line, warn, h('p', 'touch', 'Driving needs a keyboard or a gamepad.')), list, () => {}, [this.gpu ? slowGpuNote(this.gpu) : null], this.made ?? undefined), open = page.open;
    const note = (label: string, text: string) => { const i = list.items.findIndex(q => q.label === label); if (i >= 0) list.note(i, text); };
    this.refresh = () => { const best = this.best === undefined ? s.best : this.best; line.textContent = stageLine(this.stage, this.foreseen); warn.textContent = this.notice; note('Career', careerNote(this.on.career?.season ?? null)); note('Start stage', this.way); note('Stage', this.stage.name); note('Weather', this.surprise ? 'Random' : lookText(this.stage.road, this.day.look).name); note('Car', this.car.name + (this.work && ', ' + this.work)); note('Best times', best ? clock(best, 2, true) : ''); note('Driver', this.driver.entered ? this.driver.name : ''); };
    const fresh = this.refresh; page.open = () => { fresh(); open(); }; return page;
  }
  /** First the country, then its stages. */
  private placePage(): Page {
    const all = Object.values(PLACES), list = new List(all.map(q => ({ label: q.name, note: stagesIn(q.id).length + ' stages', run: () => this.open(this.stagePage(q)) }))), about = h('p');
    list.moved = i => { about.textContent = all[i].about; }; list.index = all.indexOf(placeOf(this.stage)); return this.side('places', h('header', '', h('h1', '', 'Stage'), about), list, () => this.close());
  }
  /** One line per stage of a country, with its length and the best time in this car. Another one is only marked, it is loaded when somebody starts. */
  private stagePage(place: PlaceSpec): Page {
    const all = stagesIn(place.id), best = (c: StageSpec) => { const t = this.test ? null : loadBest(this.car.id, c.id, this.dry)?.time; return t ? clock(t, 2, true) : ''; };
    const list = new List(all.map(c => ({ label: c.name, note: [c === this.stage ? 'chosen' : best(c), distance(metres(c), this.s.units)].filter(Boolean).join('   '), run: () => { if (c !== this.stage) { this.notice = ''; this.on.stage?.(c.id); } this.close(); this.close(); } })), 640, all.length > 6 ? 62 : 72), about = h('p');
    list.moved = i => { about.textContent = all[i].about; }; list.index = Math.max(0, all.indexOf(this.stage)); return this.side('stages', h('header', '', h('h1', '', place.name), about), list, () => this.close());
  }
  /** One line per kind of day that the road of the stage knows, and one for a surprise. */
  private skyPage(): Page {
    const all: { sky: Sky; name: string; about: string }[] = [...looksOf(this.stage.road).map(q => ({ sky: q, ...lookText(this.stage.road, q) })), ...(looksOf(this.stage.road).length > 1 ? [{ sky: 'random' as Sky, name: 'Random', about: 'Another weather at every start from the menu' }] : [])], now = this.surprise ? 'random' : this.day.look, about = h('p');
    const list = new List(all.map(q => ({ label: q.name, note: q.sky === now ? 'chosen' : '', run: () => { if (q.sky !== now) { this.notice = ''; this.on.sky?.(q.sky); } this.close(); } })));
    list.moved = i => { about.textContent = all[i].about; }; list.index = Math.max(0, all.findIndex(q => q.sky === now)); return this.side('sky', h('header', '', h('h1', '', 'Weather'), about), list, () => this.close());
  }
  /** One line per car. Another one is loaded at once and has a table of its own; the menu says how far it is. */
  private carPage(): Page {
    const all = Object.values(CARS), about = h('p'), how = h('p'), list = new List(all.map(c => ({ label: c.name, note: c === this.car ? 'chosen' : isFree(c.id) ? '' : 'to be won', run: () => { if (c === this.car) this.close(); else if (isFree(c.id)) { this.notice = ''; this.on.car?.(c.id); this.close(); } } })));
    list.moved = i => { const c = all[i]; about.textContent = c.about; how.textContent = isFree(c.id) ? '\u00a0' : PRIZES[c.id]!; };
    list.index = Math.max(0, all.indexOf(this.car)); return this.side('cars', h('header', '', h('h1', '', 'Car'), about, how), list, () => this.close());
  }
  private timesPage(mark: Entry | null = null): Page { this.table(); return new TimesPage({ map: this.map, units: this.s.units, mark, car: this.car, stage: this.stage, dry: this.dry, driver: this.driver, scores: this.scores, back: this.backHint(), close: () => this.close() }); }
  private table() { if (this.scores.board < 0 && this.board) this.scores.board = this.board(); }
  private get way() { const m = this.map; return m ? distance(m.finish - m.start, this.s.units) : ''; }
  /** first = in front of the first start, else somebody only changes the name */
  private entryPage(first: boolean, start = () => this.on.start()): Page {
    if (first) this.guard = performance.now() + 500;                                                    // a second, impatient Enter must not open the page of the author
    return new EntryForm(this.driver, first, [['Car', this.car.name], ['Stage', this.way || 'SS' + this.stage.number], ['Road', this.foreseen ? roadOn(this.foreseen, this.stage.road).split(',')[0].replace(/^./, c => c.toUpperCase()) : 'Random weather']], this.stage.number, { save: name => { this.driver = { ...this.driver, name, entered: true }; if (!this.test) saveDriver(this.driver); }, go: () => { if (first) start(); else this.close(); }, back: () => this.close() }, this.el.dataset.input !== 'touch', this.scores.any ? () => this.scores.remove(this.driver.id) : undefined);
  }
  private pausePage(s: HudState): Page {
    const D = this.rally, left = D?.season?.restarts ?? 0, on = !!D?.season?.running, cost = !D ? '' : !on ? ' ' : left ? `${left} left` : 'none left';
    const list = new List([{ label: 'Continue', run: () => this.on.resume() }, { label: 'Restart stage', note: cost, run: () => { if (!D) this.on.restart(); else if (left || !on) D.restart(); } }, { label: 'Settings', run: () => this.open(this.settingsPage()) }, { label: 'Controls', run: () => this.open(this.plain('controls plate', controlsPage())) }, D && on && !left ? { label: 'Give up stage', note: 'costs 30 s', run: () => D.leave() } : { label: 'Leave stage', note: D && on ? 'costs a restart' : '', run: () => D ? D.leave() : this.on.menu() }]);
    return this.side('pause', h('header', '', h('h1', '', 'Paused'), h('p', '', `${clock(s.time, 1, true)}, ${distance(s.toGo, this.s.units)} to go`)), list, () => this.on.resume(), [this.gpu ? slowGpuNote(this.gpu) : null]);
  }
  /** The run goes to the table of the world while the instruments still stand, so that the place is there with the time card. Runs of the computer and of tests stay here. */
  private send(s: HudState) { const r = s.result; this.world = null; if (!r || r.driver === 'computer' || this.test || !this.listed) return; this.table(); this.world = this.scores.send(r, this.driver.id, this.driver.name, this.s.gearbox, this.s.steeringHelp); }
  /** The time card of this run was open before: somebody comes back from the replay. */
  private known(s: HudState) { const r = s.result, e = this.entry; return !!r && !!e && r.time === e.time && r.topSpeed === e.topSpeed; }
  private finish(s: HudState) {
    const r = s.result, again = this.known(s), D = this.rally; this.due = 0; if (r && !again) { this.entry = { time: r.time, splits: [...r.splits], penalties: r.penalties, topSpeed: r.topSpeed, gearbox: this.s.gearbox, date: Date.now(), name: this.driver.name, help: this.s.steeringHelp }; if (r.driver !== 'computer' && this.listed) addEntry(this.entry, this.car.id, this.stage.id, r.dry); }   // runs of the computer and of tests do not count
    const c = card(s, this.map, this.s.units, r?.driver === 'computer' ? 'Computer' : this.driver.name, !!this.world, this.car.name, this.stage, D?.season ? rallyCard(D.season) : null); void this.world?.then(() => { const b = this.scores.table, t = r ? cut(r.time) : 0, best = this.scores.best(this.driver.name), tag = this.scores.tag(this.driver.id, this.driver.name); if (!b) return c.world(null); const known = best !== null && best < t, w = standing(b, known ? best : t, tag); c.world(w, known); });
    const say = (t: string) => { list.label(2, t); setTimeout(() => list.label(2, 'Copy result'), 1600); };
    if (D) { const go = () => D.proceed(), list = new List([{ label: 'Continue', run: go }, { label: 'Watch replay', run: () => this.on.replay() }, { label: 'Results', run: () => this.open(this.season!.results()) }]), page = this.side('finish', null, list, go, [c.el]); page.el.classList.toggle('fresh', !again); if (!again) this.guard = performance.now() + 800; return this.open(page); }
    const list: List = new List([{ label: 'Drive again', run: () => this.on.restart() }, { label: 'Watch replay', run: () => this.on.replay() }, { label: 'Copy result', run: () => { (navigator.clipboard?.writeText(c.text) ?? Promise.reject()).then(() => say('Copied'), () => say('Not allowed here')); } }, { label: 'Best times', run: () => this.open(this.timesPage(this.entry)) }, { label: 'Main menu', run: () => this.on.menu() }]);
    const page = this.side('finish', null, list, () => this.on.menu(), [c.el]); page.el.classList.toggle('fresh', !again); if (!again) this.guard = performance.now() + 800; this.open(page);   // a hand still on the handbrake must not start the stage again
  }
  /** A list on the left. `link` = one more place to choose after the last entry, it stands somewhere else on the screen. */
  private side(name: string, title: Node | null, list: List, back: () => void, extra: (Node | null)[] = [], link?: HTMLElement): Page {
    if (link) { link.onfocus = () => list.el.classList.add('away'); link.onblur = () => list.el.classList.remove('away'); } const last = list.items.length - 1;
    const nav = (n: Nav) => { const on = !!link && document.activeElement === link; if (n === 'back') back(); else if (on && (n === 'up' || n === 'down')) list.select(n === 'up' ? last : 0); else if (on && n === 'ok') link.click(); else if (link && ((n === 'down' && list.index === last) || (n === 'up' && !list.index))) link.focus({ preventScroll: true }); else return list.nav(n); return true; };
    return { name, el: h('section', 'page side ' + name, title, list.el, h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('Enter', 'open', 'A')), ...extra), open: () => list.select(list.index), nav };
  }
  private settingsPage(): Page {
    const help = h('p', 'help'), rows = new SettingsRows(this.s, s => this.change(s), r => { help.textContent = r.help; });
    return { name: 'settings', el: h('section', 'page plate settings', h('div', 'body', h('header', '', h('h2', '', 'Settings'), help), rows.el), h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('← →', 'change', 'Stick'), this.backHint())), open: () => rows.select(rows.index), nav: n => n === 'back' ? (this.close(), true) : rows.nav(n) };
  }
  private plain(cls: string, body: HTMLElement): Page {
    const el = h('section', 'page ' + cls, body, h('footer', 'hints', this.backHint())); el.tabIndex = -1; return { name: cls.split(' ')[0], el, open: () => el.focus({ preventScroll: true }), nav: n => { if (n === 'back' || n === 'ok') this.close(); return true; } };
  }
  private backHint() { const e = h('button', 'back', hint('Esc', 'back', 'B')); e.type = 'button'; e.tabIndex = -1; e.addEventListener('click', () => this.close()); return e; }

  // ------------------------------------------------------------------ input
  /** The hints name keys or buttons, depending on what was used last. */
  private device(pad: boolean) { const n = pad ? 'pad' : 'keys'; if (this.el.dataset.input !== n) { this.el.dataset.input = n; this.hud.pad = pad; } }
  private plugged = () => this.device(true);
  private keydown = (e: KeyboardEvent) => {
    this.device(false); this.hud.touch(); const top = this.pages.at(-1); if (top instanceof EntryForm) return this.write(top, e); const n = KEYS[e.code], own = this.mine.has(e.code), stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    if (e.repeat && own && !top) return stop();                                                         // the key that closed a page is still down
    if (e.metaKey || e.altKey || (e.ctrlKey && top)) return;
    if (!e.repeat && this.isReady && !this.dead) { if (e.code === 'KeyF') { stop(); this.mine.add(e.code); this.on.fullscreen(); return; } if (e.code === 'KeyH' && this.pages.length < 2) { stop(); this.mine.add(e.code); this.change({ ...this.s, hud: !this.s.hud }); return; } }
    if (!top || !n) return; stop(); const link = document.activeElement; if (n === 'ok' && link instanceof HTMLAnchorElement) { if (!e.repeat) { this.mine.add(e.code); link.click(); } return; }
    if (e.repeat && (!own || n === 'ok' || n === 'back')) return;                                       // held down since the drive, or a key that must not repeat
    this.mine.add(e.code); if (performance.now() > this.guard) top.nav(n);
  };
  /** Keys on the entry form: a few choose, all others write the name. None of them reaches the game. */
  private write(form: EntryForm, e: KeyboardEvent) {
    e.stopImmediatePropagation(); const n = FORM[e.code] ?? (e.code === 'Space' && !form.writing ? 'ok' : undefined), command = e.metaKey || e.ctrlKey || e.altKey; if (e.isComposing || e.keyCode === 229) return;                                                  // the keyboard of another language is choosing a letter
    if (command || !n) { this.mine.add(e.code); if (!e.metaKey && !(e.ctrlKey && !e.altKey) && (e.key.length === 1 || e.code === 'Backspace')) form.write(); return; }
    e.preventDefault(); if (e.repeat && (!this.mine.has(e.code) || n === 'ok' || n === 'back')) return; this.mine.add(e.code); if (performance.now() > this.guard) form.nav(n);
  }
  private keyup = (e: KeyboardEvent) => { if (this.mine.delete(e.code)) { e.preventDefault(); e.stopImmediatePropagation(); } };
  private pointer = () => { this.moved = performance.now(); this.hud.touch(); };

  private buttons(): Set<Nav> {
    const down = new Set<Nav>(); for (const g of navigator.getGamepads?.() ?? []) { if (!g) continue; for (const i in PAD) if (g.buttons[+i]?.pressed) down.add(PAD[i]); const x = g.axes[0] ?? 0, y = g.axes[1] ?? 0; if (Math.abs(y) > .6 && Math.abs(y) > Math.abs(x)) down.add(y < 0 ? 'up' : 'down'); else if (Math.abs(x) > .6) down.add(x < 0 ? 'left' : 'right'); } return down;
  }
  /** Gamepad: buttons and left stick, directions repeat. */
  private pad() {
    const now = performance.now(), down = this.buttons(), before = this.held; this.held = down; if (down.size) this.device(true);
    for (const n of down) { const first = !before.has(n); if (first || (now > this.repeatAt && n !== 'ok' && n !== 'back')) { this.repeatAt = now + (first ? 400 : 110); if (now > this.guard) this.pages.at(-1)?.nav(n, true); return; } }
  }

  /** 1 rem = 100 px of the 1920 × 1080 layout, in steps of 1/24, so that lines and figures stay sharp in the usual windows. At least half the size, as long as the instruments fit beside each other. */
  private resize = () => { const w = innerWidth, narrow = w < 760 && innerHeight > w * .8, k = Math.min(w / 1920, innerHeight / 1080), u = narrow ? w / 760 : Math.max(Math.min(12, w / 1060 * 24), Math.round(k * 24)) / 24; document.documentElement.style.fontSize = 100 * u + 'px'; this.el.classList.toggle('narrow', narrow); this.el.classList.toggle('tight', w / u < 1420); this.el.classList.toggle('slim', w / u < 1915); this.el.classList.toggle('high', innerHeight / u > 1230); this.el.classList.toggle('short', !narrow && innerHeight / u < 940); };
}
