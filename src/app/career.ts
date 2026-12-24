/** The championship in the running game: brings the car and the road of the season, builds the game with what the car has brought along, and writes every step down (src/career/state.ts has the rules, src/ui/career.ts the pages). */
import { CARS, type CarId, type CarSpec } from '../cars';
import { prize } from '../career/prize';
import type { LevelId } from '../career/rivals';
import { begin, finish, inService, leaderNow, leave, loadSeason, newSeason, next, nextStage, saveSeason, serve, stageAt, type Season } from '../career/state';
import { healthy, read, worn, type Jobs, type Wear } from '../career/wear';
import type { Game } from '../game/game';
import type { Look } from '../game/stage';
import { STAGES, type StageSpec } from '../stages';
import type { Phase } from '../types';
import type { Desk } from '../ui/career';
import type { App } from './app';

export class Career implements Desk {
  season: Season | null = null; active = false; news = ''; /** what stood in the damage of the car at the start of this stage */ private before: Wear = healthy(); /** the next stage with its number in the rally */ private named: StageSpec | null = null;

  constructor(private app: App) {
    if (app.p.test) return; const S = this.season = loadSeason(); if (S) this.reward(); if (!S?.running) return;
    // the page was closed, or it broke, while the clock ran
    const k = stageAt(S) + 1; this.news = leave(S) ? `The page was closed during SS${k}: that cost a restart.` : `The page was closed during SS${k}. No restart was left, so it counts as given up.`; this.save();
  }
  private save() { if (!this.app.p.test && !saveSeason(this.season)) this.news = 'This browser keeps nothing: the season ends with this page.'; }

  /** A podium has brought a car that could not be chosen before. */
  private reward() { const c = prize(this.season!); if (c) this.news = `The ${CARS[c].name} is yours now: choose it on the page Car.`; }

  get counts() { return this.app.game?.lists ?? true; }

  // ---------------------------------------------------------------- pages
  open() { this.active = true; this.prepare(); }
  close() { if (!this.active) return; this.active = false; this.news = ''; this.app.changes.home(); this.app.deal(); }
  create(car: CarId, level: LevelId) { this.news = ''; this.season = newSeason(car, level); this.save(); }
  abandon() { this.season = null; this.news = ''; this.save(); }
  go() { const S = this.season; if (!S || !nextStage(S) || inService(S)) return; this.news = ''; this.prepare(); this.app.drive(() => this.app.game!.start()); }
  serve(jobs: Jobs) { serve(this.season!, jobs); this.save(); this.prepare(); }
  proceed() { this.app.game!.toMenu(); this.prepare(); }
  nextRally() { next(this.season!); this.save(); this.prepare(); }
  restart() { const G = this.app.game!, S = this.season!; if (leave(S)) { this.save(); G.restart(); } else this.out(); }
  leave() { const S = this.season!, k = stageAt(S) + 1, cost = S.running; if (leave(S)) { this.save(); this.news = cost ? `You left SS${k}: that cost a restart.` : ''; this.app.game!.toMenu(); this.prepare(); } else this.out(); }
  /** The stage was given up. */
  private out() { const k = stageAt(this.season!); this.save(); this.news = `SS${k} counts as given up.`; this.app.game!.toMenu(); this.prepare(); }

  /** The car of the season, and its next stage as far as it can be there without the loading page. */
  private prepare() { const S = this.season!, A = this.app, q = nextStage(S); A.changes.visit(CARS[S.car], q ? STAGES[q.stage] : A.stage); if (!A.changes.busy) A.deal(); }

  // ---------------------------------------------------------------- the game
  /** Car, weather and rally run for a new game with the car and the stage that are loaded; null = this is a single stage. */
  get setup(): { spec: CarSpec; look: Look | null; run(g: Game): void } | null {
    const S = this.season, A = this.app; if (!this.active || !S || A.spec.id !== S.car) return null; const q = nextStage(S), here = !!q && q.stage === A.stage.id, p = worn(A.spec.p, S.wear);
    return { spec: p === A.spec.p ? A.spec : { ...A.spec, p }, look: here ? q.look : null, run: g => { const best = here ? leaderNow(S) : { time: 0, splits: [] }; g.enter({ kept: S.kept, worn: p !== A.spec.p, time: best.time, splits: best.splits }); this.before = read(g.wreck); } };
  }
  /** The weather of the next stage of the rally; null = no stage of a rally is on. */
  get look(): Look | null { return this.active && this.season ? nextStage(this.season)?.look ?? null : null; }
  /** The loop tells every change of the phase: the clock has started, the car has crossed the line. */
  phase(ph: Phase) {
    const S = this.season, G = this.app.game; if (!this.active || !S || !G?.rally) return; if (ph === 'drive' && !S.running && nextStage(S)?.stage === G.stage) { begin(S); this.save(); } else if (ph === 'finish' && S.running && G.hud.result) { finish(S, G.hud.result.time, G.wreck, this.before); this.save(); this.reward(); }
  }
  /** The stage as the pages name it: in a rally its number counts from the first stage of the rally. */
  shown(stage: StageSpec): StageSpec { const S = this.season; if (!this.active || !S || !nextStage(S)) return stage; const number = stageAt(S) + 1; if (this.named?.id !== stage.id || this.named.number !== number) this.named = { ...stage, number }; return this.named; }
}
