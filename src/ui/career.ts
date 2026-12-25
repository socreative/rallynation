/** The pages of the championship: new season, the rally with its timetable, service, results, the end. What they show comes from src/career, what happens is done by a Desk (src/app/career.ts); the rules are in docs/career.md. */
import { GAME } from '../name';
import { isFree } from '../career/prize';
import { CARS, type CarId, type CarSpec } from '../cars';
import { LEVELS, RIVALS, toBeat, type LevelId } from '../career/rivals';
import { isPower, RALLIES, RESTARTS, type Rally } from '../career/season';
import { bonus, championship, inService, isOver, nextStage, PLAYER, ralliesOf, rallyOf, rallyTable, stageAt, stagesOf, stageTable, stageWins, type Season } from '../career/state';
import { allMinutes, FELT, GROUP_NAMES, GROUPS, LATE, late, minutes, MINUTES, repaired, suggested, type Job, type Jobs } from '../career/wear';
import { lookText } from '../game/stage';
import { metres, PLACES, STAGES, type StageId } from '../stages';
import { h, markup } from './dom';
import { clock, delta, distance, type Units } from './format';
import { paper } from './paper';
import { hint, List, type Nav } from './widgets';

/** Does what the pages ask for. */
export interface Desk {
  /** null = none has been begun */ readonly season: Season | null;
  /** the game in the background is a stage of the season */ readonly active: boolean;
  /** the run that is driven, or was the last one, counts for the best times: the car was healthy */ readonly counts: boolean;
  /** one line that has to be told, for example that a restart is gone */ readonly news: string;
  /** the pages of the season are opened, and left again for the main menu */ open(): void; close(): void;
  create(car: CarId, level: LevelId): void; abandon(): void;
  /** to the start line of the next stage */ go(): void;
  serve(jobs: Jobs): void; /** on from the time card */ proceed(): void; nextRally(): void;
  /** out of the pause: the stage once more, or away from it. Both cost a restart */ restart(): void; leave(): void;
}
export interface Page { name: string; el: HTMLElement; nav(n: Nav, pad?: boolean): boolean; open(): void }
/** What the pages need of the interface (ui.ts). */
export interface Host {
  desk: Desk; units(): Units; /** name of the player */ name(): string; /** the car that is chosen outside of the season */ car(): CarId;
  open(p: Page): void; close(): void; side(name: string, title: Node | null, list: List, back: () => void, extra?: (Node | null)[]): Page; back(): Node;
  /** the entry form comes first when nobody has given a name yet */ named(go: () => void): void;
}

export const nth = (n: number) => n + (n % 100 > 10 && n % 100 < 14 ? 'th' : ['th', 'st', 'nd', 'rd'][n % 10] ?? 'th');
const percent = (w: number) => Math.round((1 - w) * 100) + ' %', stageName = (id: StageId) => STAGES[id].name;
/** What the main menu says behind "Career". */
export function careerNote(S: Season | null): string { if (!S) return 'new season'; if (isOver(S)) return 'season over'; return `rally ${S.rally + 1} of ${ralliesOf(S).length}${S.podium ? '' : ', SS' + (stageAt(S) + 1)}`; }

/** A line of a table; mark = the player. */
interface Line { cells: (string | Node)[]; mark?: boolean; /** still to come */ todo?: boolean }
interface Tab { name: string; title: string; about: string; box: string; /** widths of the columns, as CSS */ grid: string; columns: string[]; lines: Line[]; /** from which column on they are figures */ right: number }
const ink = (text: string, n: number) => { const b = h('b', 'inked', text); b.style.setProperty('--n', String(n % 17)); return b; };
const rowOf = (l: Line, grid: string, cls = '') => { const e = h('div', `line ${cls}${l.mark ? ' mark' : ''}${l.todo ? ' todo' : ''}`, ...l.cells.map(c => h('span', '', c))); e.style.gridTemplateColumns = grid; return e; };

/** Printed tables with tabs, like the best times. Left and right turn the page. */
class SheetPage implements Page {
  readonly name = 'standings'; readonly el: HTMLElement; private tabs: HTMLButtonElement[]; private sheet = h('div', 'paper sheet'); private at = 0;
  constructor(private all: Tab[], first: number, private close: () => void, back: Node) {
    paper(document.documentElement); this.tabs = all.map((t, i) => { const b = h('button', 'tab', t.name); b.type = 'button'; b.tabIndex = -1; b.addEventListener('click', () => this.show(i)); return b; });
    this.el = h('section', 'page besttimes standings', h('div', 'tabs', ...this.tabs), this.sheet, h('footer', 'hints', all.length > 1 ? hint('← →', 'turn the page', 'Stick') : null, back)); this.el.tabIndex = -1; this.show(first);
  }
  open() { this.el.focus({ preventScroll: true }); }
  nav(n: Nav) { if (n === 'left' || n === 'right') this.show(this.at + (n === 'left' ? -1 : 1)); else if (n === 'ok' || n === 'back') this.close(); return true; }
  private show(i: number) {
    if (i < 0 || i >= this.all.length) return; this.at = i; this.tabs.forEach((b, k) => b.classList.toggle('on', k === i)); const t = this.all[i];
    this.sheet.replaceChildren(h('header', '', h('div', '', h('h2', '', t.title), h('p', '', t.about)), h('span', 'box', t.box)), h('div', 'table from' + t.right, rowOf({ cells: t.columns }, t.grid, 'th'), h('div', 'lines', ...t.lines.map(l => rowOf(l, t.grid)))));
  }
}

/** Rows with a value between arrows, and one more at the end that goes on. */
interface Row { label: string; options: string[]; at: number; help(k: number): string; /** stands behind the value */ note?(k: number): string; /** stands in front of it */ before?: Node }
class Rows {
  readonly el = h('div', 'rows'); index = 0; private paint: (() => void)[] = []; private all: HTMLElement[] = [];
  constructor(readonly rows: Row[], private done: { label: string; run(): void }, private changed: () => void, private help: (t: string) => void) {
    rows.forEach((r, i) => {
      const val = h('span', 'value'), note = h('span', 'much'), arrow = (d: number) => { const b = h('button', 'nudge ' + (d < 0 ? 'less' : 'more')); b.type = 'button'; b.tabIndex = -1; b.setAttribute('aria-label', d < 0 ? 'less' : 'more'); b.append(markup('<svg viewBox="0 0 10 16"><path d="M1 1L9 8L1 15Z"/></svg>')); b.addEventListener('click', () => { this.select(i); this.step(d); }); return b; }, less = arrow(-1), more = arrow(1);
      const el = h('div', 'row', h('span', 'name', r.label), r.before ?? null, h('div', 'control', less, val, more, note)); el.tabIndex = -1; el.setAttribute('role', 'listbox'); el.setAttribute('aria-label', r.label); this.paint.push(() => { val.textContent = r.options[r.at]; note.textContent = r.note?.(r.at) ?? ''; less.classList.toggle('end', r.at <= 0); more.classList.toggle('end', r.at >= r.options.length - 1); }); this.add(el, i);
    });
    const go = h('button', 'row on', h('span', 'name', done.label)); go.type = 'button'; go.tabIndex = -1; go.addEventListener('click', () => done.run()); this.add(go, rows.length); this.all.forEach((_, i) => this.paint[i]?.()); this.select(0, false);
  }
  private add(el: HTMLElement, i: number) { el.addEventListener('pointermove', () => { if (this.index !== i) this.select(i); }); this.all.push(el); this.el.append(el); }
  select(i: number, focus = true) { this.index = i; this.all.forEach((e, k) => e.classList.toggle('sel', k === i)); if (focus) this.all[i].focus({ preventScroll: true }); const r = this.rows[i]; this.help(r ? r.help(r.at) : ''); }
  private step(d: number, round = false) { const r = this.rows[this.index]; if (!r) return; const n = r.options.length, k = round ? (r.at + 1) % n : Math.max(0, Math.min(n - 1, r.at + d)); if (k === r.at) return; r.at = k; this.paint[this.index](); this.help(r.help(k)); this.changed(); }
  nav(n: Nav): boolean { const k = this.all.length; if (n === 'up') this.select((this.index + k - 1) % k); else if (n === 'down') this.select((this.index + 1) % k); else if (n === 'left') this.step(-1); else if (n === 'right') this.step(1); else if (n === 'ok') { if (this.rows[this.index]) this.step(1, true); else this.done.run(); } else return false; return true; }
}

export class CareerPages {
  constructor(private host: Host) {}
  private get S(): Season { return this.host.desk.season!; }
  private who(k: number) { return k === PLAYER ? this.host.name() : RIVALS[k - 1].name; }
  private carOf(k: number): CarSpec { return CARS[k === PLAYER ? this.S.car : RIVALS[k - 1].car]; }

  /** What "Career" opens: the season as it stands, or the page for a new one. */
  enter() { if (!this.host.desk.season) return this.host.open(this.newSeason()); this.host.desk.open(); this.host.open(this.rally()); }
  /** The page of the season again, after something has been decided. */
  private again() { this.host.close(); this.host.open(this.rally()); }

  // ---------------------------------------------------------------- a new season
  newSeason(): Page {
    const cars = Object.values(CARS).filter(c => isFree(c.id)), levels = Object.values(LEVELS), help = h('p', 'help'), H = this.host;
    const rows: Rows = new Rows([
      { label: 'Car', options: cars.map(c => c.name), at: Math.max(0, cars.findIndex(c => c.id === H.car())), help: k => cars[k].about + '. You keep it for the whole season.' },
      { label: 'Level', options: levels.map(l => l.name), at: 0, help: k => `${levels[k].about}. Trollvei is won in about ${clock(toBeat(levels[k].id, 'trollvei'), 0, true)}, on a dry road in ${clock(toBeat(levels[k].id, 'trollvei', true), 0, true)}.` },
    ], { label: 'Start season', run: () => { H.desk.create(cars[rows.rows[0].at].id, levels[rows.rows[1].at].id); H.close(); this.enter(); } }, () => {}, t => { help.textContent = t; });
    const list = RALLIES.map((r, i) => h('div', 'date', h('b', '', String(i + 1)), h('span', '', r.name), h('small', '', `${PLACES[r.place].name}, ${r.stages.length} stages, ${distance(this.length(r), H.units())}`)));
    const body = h('div', 'body', h('header', '', h('h2', '', 'New season'), help), rows.el, h('div', 'group', h('h3', '', 'Calendar'), ...list), h('div', 'group rules', h('h3', '', 'Rules'), h('p', '', `Points for the first ten of a rally, and extra ones for the first five of its last stage. Damage stays on the car until the next service. You have ${RESTARTS} restarts in every rally; leaving a stage costs one.`)));
    return { name: 'newseason', el: h('section', 'page plate newseason', body, h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('← →', 'change', 'Stick'), H.back())), open: () => rows.select(rows.index), nav: n => n === 'back' ? (H.close(), true) : rows.nav(n) };
  }
  private length(r: Rally) { return r.stages.reduce((sum, q) => sum + metres(STAGES[q.stage]), 0); }

  // ---------------------------------------------------------------- the season as it stands
  rally(): Page {
    const H = this.host, D = H.desk, S = this.S, cal = ralliesOf(S), over = isOver(S), R = rallyOf(S), k = stageAt(S), q = nextStage(S), T = championship(S), me = T.find(r => r.who === PLAYER)!, leave = () => { D.close(); H.close(); };
    const first = over ? { label: 'New season', run: () => { D.abandon(); H.close(); H.open(this.newSeason()); } } : S.podium ? { label: S.rally < cal.length - 1 ? 'Next rally' : 'End of the season', note: cal[S.rally + 1]?.name, run: () => { D.nextRally(); this.again(); } }
      : inService(S) ? { label: 'Service', note: `${MINUTES} minutes`, run: () => H.open(this.service()) } : { label: 'Start stage', note: 'SS' + (k + 1), run: () => H.named(() => D.go()) };
    const list = new List([first, ...(S.results[Math.min(S.rally, cal.length - 1)].length ? [{ label: 'Results', note: over || S.podium ? '' : 'SS' + k, run: () => H.open(this.results()) }] : []), ...(T[0].each.length ? [{ label: 'Championship', note: `${nth(me.place)}, ${me.points} points`, run: () => H.open(this.table()) }] : []),
      ...(over ? [] : [{ label: 'Give up season', run: () => H.open(this.abandon()) }]), { label: 'Main menu', run: leave }], 560);
    const won = over ? stageWins(S) : 0, place = S.podium ? rallyTable(S).find(r => r.who === PLAYER)!.place : 0, title = over ? me.place === 1 ? 'Champion' : `Finished ${nth(me.place)}` : R.name;
    const about = over ? `${LEVELS[S.level].name}, ${me.points} points, ${won || 'no'} ${won > 1 ? 'stages' : 'stage'} won` : S.podium ? place === 1 ? 'The rally is won' : `Finished ${nth(place)}, ${rallyTable(S).find(r => r.who === PLAYER)!.points} points` : `Rally ${S.rally + 1} of ${cal.length}, ${PLACES[R.place].name}`;
    return H.side('rally', h('header', '', h('h1', '', title), h('p', '', about), q ? h('p', 'state', `${this.condition()}. ${S.restarts ? `${S.restarts} ${S.restarts === 1 ? 'restart' : 'restarts'} left` : 'No restart left'}`) : null, h('p', 'warn', D.news)), list, leave, [over ? this.final() : this.sheet()]);
  }
  /** The groups of the car that can be felt. */
  private condition() { const w = this.S.wear, bad = GROUPS.filter(g => w[g] > FELT); return bad.length ? bad.map(g => `${GROUP_NAMES[g].name} ${percent(w[g])}`).join(', ') : this.S.kept ? 'The car is sound, with some marks' : 'The car is sound'; }
  /** Timetable and standings of the rally. */
  private sheet(): HTMLElement {
    paper(document.documentElement); const S = this.S, R = rallyOf(S), done = S.results[S.rally], now = done.length, grid = '.8rem 1fr 2.05rem 1.15rem .75rem', el = h('div', 'paper card event', h('header', '', h('div', '', h('h2', '', now ? S.podium ? 'Final standings' : 'Standings' : 'Timetable'), h('p', '', now ? `${R.name}, after ${now} of ${R.stages.length} stages` : R.about)), h('span', 'box', LEVELS[S.level].name)));
    const lines = stagesOf(S).flatMap((q, k): HTMLElement[] => { const r = done[k], mine = r && stageTable(r).find(t => t.who === PLAYER)!; return [...(q.service ? [rowOf({ cells: ['', 'Service'] }, grid, 'break')] : []), rowOf({ cells: ['SS' + (k + 1), stageName(q.stage) + (isPower(R, k) ? ' *' : ''), lookText(STAGES[q.stage].road, q.look).name, r ? clock(r.times[PLAYER], 1, true) : distance(metres(STAGES[q.stage]), this.host.units()), mine ? ink(nth(mine.place), k) : ''], todo: k !== now && !r }, grid, k === now ? 'next' : '')]; });
    el.append(h('div', 'lines', ...lines), h('p', 'star', '* Power Stage: points for the first five')); if (now) { const g2 = '.6rem 1fr 1.6rem 1.5rem 1.2rem'; el.append(h('div', 'lines all', ...rallyTable(S).map((r, i) => rowOf({ mark: r.who === PLAYER, cells: [String(r.place), this.who(r.who), this.carOf(r.who).name, ink(clock(r.time, 1, true), i), S.podium ? `${r.points} ${r.points === 1 ? 'point' : 'points'}` : i ? delta(r.gap, 1) : ''] }, g2)))); }
    return el;
  }
  private final(): HTMLElement { paper(document.documentElement); const t = this.tableTab(true); return h('div', 'paper card event', h('header', '', h('div', '', h('h2', '', t.title), h('p', '', t.about)), h('span', 'box', t.box)), rowOf({ cells: t.columns }, t.grid, 'th from3'), h('div', 'lines all from3', ...t.lines.map(l => rowOf(l, t.grid)))); }

  private abandon(): Page {
    const H = this.host, list = new List([{ label: 'Go on driving', run: () => H.close() }, { label: 'Give it up', run: () => { H.desk.close(); H.desk.abandon(); H.close(); H.close(); } }]); return H.side('rally', h('header', '', h('h1', '', 'Give up the season?'), h('p', '', 'Its results are gone afterwards. Your best times stay.')), list, () => H.close());
  }

  // ---------------------------------------------------------------- service
  service(): Page {
    const H = this.host, S = this.S, w = S.wear, best = suggested(w), help = h('p', 'help'), used = h('b'), cost = h('b'), jobs = (): Jobs => Object.fromEntries(GROUPS.map((g, i) => [g, rows.rows[i].at])) as unknown as Jobs;
    const bars = GROUPS.map(g => { const now = h('i', 'now'), then = h('i', 'then'), e = h('span', 'bar', then, now, h('small', '', '')); now.style.width = percent(w[g]).replace(' ', ''); return { e, set: (x: number) => { then.style.width = percent(x).replace(' ', ''); e.lastElementChild!.textContent = percent(x); } }; });
    const paint = () => { const j = jobs(), m = allMinutes(w, j), l = late(w, j), then = repaired(w, j); used.textContent = `${m} of ${MINUTES} min`; cost.textContent = l ? `+${l} s` : 'none'; cost.className = l ? 'red' : ''; GROUPS.forEach((g, i) => bars[i].set(then[g])); };
    const rows: Rows = new Rows(GROUPS.map((g, i) => ({ label: GROUP_NAMES[g].name, options: ['Leave it', 'Patch up', 'Make new'], at: best[g], before: bars[i].e, help: () => GROUP_NAMES[g].about, note: (k: number) => k ? minutes(w[g], g, k as Job) + ' min' : '' })), { label: 'Drive on', run: () => { H.desk.serve(jobs()); H.close(); this.again(); } }, paint, t => { help.textContent = t || `Every minute over ${MINUTES} costs ${LATE} seconds.`; });
    paint(); const el = h('section', 'page plate service', h('div', 'body', h('header', '', h('h2', '', 'Service'), help), rows.el, h('div', 'sum', h('span', '', 'Time', used), h('span', '', 'Penalty', cost))), h('footer', 'hints', hint('↑ ↓', 'choose', 'Stick'), hint('← →', 'change', 'Stick'), H.back()));
    return { name: 'service', el, open: () => rows.select(rows.index), nav: n => n === 'back' ? (H.close(), true) : rows.nav(n) };
  }

  // ---------------------------------------------------------------- tables
  /** All stages of the rally that are over, and the rally itself. */
  results(): Page {
    const S = this.S, i = Math.min(S.rally, ralliesOf(S).length - 1), R = ralliesOf(S)[i], done = S.results[i], grid = '.84rem 1fr 1.7rem 1.5rem 1.3rem 1.2rem 1.4rem';
    const tabs: Tab[] = done.map((r, k) => { const after = rallyTable(S, i, k + 1), q = stagesOf(S, i)[k]; return { name: 'SS' + (k + 1), title: stageName(q.stage), about: `${R.name}, ${lookText(STAGES[q.stage].road, q.look).name.toLowerCase()}, ${distance(metres(STAGES[q.stage]), this.host.units())}${isPower(R, k) ? ', Power Stage' : ''}`, box: 'SS' + (k + 1), right: 4, grid, columns: ['', 'Driver', 'Car', 'Time', 'Behind', 'Rally', 'Behind'], lines: stageTable(r).map((t, n) => { const a = after.find(x => x.who === t.who)!; return { mark: t.who === PLAYER, cells: [String(t.place), this.who(t.who), this.carOf(t.who).name, t.who === PLAYER && r.out ? 'given up' : ink(clock(t.time, 2, true), n), n ? delta(t.gap) : '', nth(a.place), a.place > 1 ? delta(a.gap) : ''] }; }) }; });
    if (done.length === R.stages.length) tabs.push({ name: 'Rally', title: R.name, about: `Final standings${S.late[i] ? `, ${S.late[i]} s of penalties at the service are in your time` : ''}`, box: String(i + 1), right: 4, grid: '.84rem 1fr 1.7rem 1.7rem 1.4rem 1.7rem 1rem', columns: ['', 'Driver', 'Car', 'Time', 'Behind', 'Power Stage', 'Points'], lines: rallyTable(S, i).map((t, n) => { const b = bonus(S, i, t.who); return { mark: t.who === PLAYER, cells: [String(t.place), this.who(t.who), this.carOf(t.who).name, ink(clock(t.time, 2, true), n), n ? delta(t.gap) : '', b ? '+' + b : '', String(t.points)] }; }) });
    return new SheetPage(tabs, tabs.length - 1, () => this.host.close(), this.host.back());
  }
  /** The points of every rally; `narrow` = on the small card, where the names need the room. */
  private tableTab(narrow = false): Tab {
    const T = championship(this.S), n = T[0].each.length, cal = ralliesOf(this.S); return { name: 'Championship', title: 'Championship', about: `${GAME}, ${n < cal.length ? `after ${n} of ${cal.length} rallies` : 'the season is over'}`, box: LEVELS[this.S.level].name, right: 3, grid: `${narrow ? '.6rem' : '.84rem'} 1fr ${cal.map(() => narrow ? '.54rem' : '.72rem').join(' ')} ${narrow ? '.95rem' : '1rem'}`, columns: ['', 'Driver', ...cal.map((_, i) => String(i + 1)), 'Points'], lines: T.map((r, i) => ({ mark: r.who === PLAYER, cells: [String(r.place), this.who(r.who), ...cal.map((_, k) => r.each[k] === undefined ? '' : String(r.each[k])), ink(String(r.points), i)] })) };
  }
  private table(): Page { return new SheetPage([this.tableTab()], 0, () => this.host.close(), this.host.back()); }
}

/** What the time card says about a stage of a rally (pages.ts). */
export interface RallyCard { /** "SS3" */ box: string; title: string; /** seconds behind the best of the others, < 0 = in front of them */ gap: number; foot: [label: string, text: string][]; stamp: string | null }
/** The stage that has just been finished. */
export function rallyCard(S: Season): RallyCard {
  const R = rallyOf(S), k = stageAt(S) - 1, r = S.results[S.rally][k], stage = stageTable(r).find(t => t.who === PLAYER)!, all = rallyTable(S), me = all.find(t => t.who === PLAYER)!, front = all.find(t => t.place === me.place - 1);
  return { box: 'SS' + (k + 1), title: R.name, gap: r.times[PLAYER] - Math.min(...r.times.slice(1)), stamp: stage.place === 1 ? 'Stage win' : null, foot: [['Stage', `${nth(stage.place)} of ${r.times.length}`], ['Rally', `${nth(me.place)} of ${r.times.length}`], front ? [`To place ${front.place}`, delta(Math.round((me.time - front.time) * 100) / 100)] : ['In front by', delta(Math.round((all[1].time - me.time) * 100) / 100).replace('+', '') + ' s'], ...(S.podium ? [['Points', String(me.points)] as [string, string]] : [])] };
}
