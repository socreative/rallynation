# Championship

`src/career/`: the rules, without DOM, tested in Node. `src/ui/career.ts`: the pages. `src/app/career.ts`: brings the car and the road of the season and writes every step down.

| File | Content |
| --- | --- |
| `season.ts` | the calendar: stages of every rally, the ways its weather can go, where the service is; points, number of restarts |
| `rivals.ts` | the nine other drivers, the three levels, their times |
| `pace.ts` | made by `tools/rivals.mjs`, do not edit: times of the computer on every stage, in every car, wet and dry, at nine paces |
| `wear.ts` | damage becomes wear, wear becomes other numbers of the car; the service |
| `state.ts` | the season as it stands, the steps from one stage to the next, the tables, the browser's store |

## Rules

* Seven rallies of 4 to 6 stages: Trollvei, the Isles, Finland, Dorset, the mountain road in Norway, the same road under snow, Quiraing. Points 25-17-15-12-10-8-6-4-2-1, and 5-4-3-2-1 for the last stage, the Power Stage. With equal points more wins count, then more second places. With equal times in a rally, whoever was faster on the first stage that differs stands in front.
* Three restarts per rally. Starting again or leaving while the clock runs costs one, and so does closing the page (the season is saved with `running` as soon as the clock starts). Before the clock starts nothing is lost. Without a restart the stage counts as given up: slowest time of the others + 30 s, which is also the slowest time that anybody can get by driving.
* A stage that is finished is finished, there is no second try from the time card. The key that starts again opens the pause instead.
* No crash ends a rally. The penalty for being put back on the road is the usual one.
* The car is new at the start of every rally.

## Weather

Every rally has three or four ways for its weather to go (`days` in `RALLIES`), one kind of day per stage: rain that comes in, fog that lifts, a storm that dries up. `newSeason()` draws one per rally from the seed and writes all of them into the season (`sky`), so the timetable is a forecast that comes true. A season has 16 to 24 dry stages of 39 (hard snow counts as dry), most of them in Finland, Dorset and on the mountain in Norway; the Rally of the Isles has at least two. What the player has chosen for single stages does not count here.

Seasons that were begun before there was a dry road have no `sky`. They keep the weather of the calendar (`look` in `RALLIES`), always ask `stagesOf(S)` for it.

## A car that has to be won

The MERLIN RS is locked until the player has finished one rally of the championship among the first three; one rally, at any level, is enough. `src/career/prize.ts` knows what has to be done for a car (`PRIZES`) and keeps what was won in the browser (`trollvei84.won`), also when the season is given up. The page Car shows it with "to be won", a new season offers only cars that are free. `?drive=car3` drives it in any case.

## Times of the others

Nobody drives them while the stage runs. The computer has driven every stage beforehand at paces from 0.45 to 1.25, on the wet road and on the dry one (2160 runs), and a time between two of these belongs to a pace between them, with its splits. So every time in the table could be driven.

A time is: usual time of the computer × share of the level × the driver (place in the field, form of the year, of the weekend and of the stage, what suits them: a dry road, storm, fog, evening, open land), and in one stage of 25 a mistake of 3 to 14 s, seldom a minute. Everything accidental comes from `seed`, the number that a season begins with. The times are written down when the player has finished the stage, so later versions of the game do not change a season that is running.

| Level | Best of the others | Slowest | Wins Trollvei in about | dry |
| --- | --- | --- | --- | --- |
| Clubman | 1.13 | 1.42 | 1:04 | 1:00 |
| National | 1.02 | 1.20 | 0:58 | 0:54 |
| World | 0.945 | 1.06 | 0:53 | 0:50 |

These shares were chosen with the simulated drivers of `test/physics.drivers.ts`: a good one at the keyboard needs about 1.0 on every road, a careful one 1.2. On a dry road the computer and these drivers gain about the same, so the shares fit there too.

**When the physics of a car or a road changes:** `node tools/rivals.mjs` (three to four minutes) measures again, `node tools/rivals.mjs kuusijarvi` only the stages of one road (20 seconds) and keeps the rest, `node tools/rivals.mjs check` says whether that is needed.

## Wear

In single stages damage never changes how the car drives, and that stays so. In a rally the damage at the finish becomes wear of five groups (0 = new, 1 = worn out), and the next stage is driven with other numbers: a changed copy of `CarParams`.

| Group | Comes from | Does |
| --- | --- | --- |
| Engine | a leaking radiator, hard blows | up to 55 % less torque |
| Suspension | bent wheels, hard blows, kilometres | up to 12 % less grip, half of the damping |
| Steering | bent front wheels, blows | smaller lock, slower answer |
| Brakes | kilometres, bent wheels | way from 100 km/h: 43 m new, 56 m at half, 68 m at 80 % |
| Bodywork | dents, lost panels, glass, lamps | more drag, less downforce, less light |

* Wear below 0.12 does nothing: a rally without contact is driven in a healthy car. Such a car has the very same `CarParams` object, so its fingerprint is the usual one and its times count for the best times and the table of the world. Times in a worn car go into no list (`Game.lists`).
* The computer and the simulated drivers brake early and lose next to nothing with weak brakes. That is why the test looks at the stopping distance.
* Service: 30 minutes for all groups together, every minute more costs 10 s of the rally. Every group can be left, patched up (60 % of the wear gone in less than half of the time) or made new. The page opens with the best use of the 30 minutes; `suggested()` tries all 243 ways.
* What can be seen stays on the car as well: `Damage.keep()` writes dents, panes, lamps and hanging parts down, `Damage.clear(kept)` puts them on the car, a minute old when the stage begins. Patching up the bodywork brings back lamps, glass and panels and leaves the metal bent.

## In the running game

* `Game.enter({ kept, worn, time, splits })` makes a game the stage of a rally: damage at the start, times to beat at the splits, no ghost.
* `Career.setup` is asked by `App.deal()` whenever a game is built: worn car, kind of day, rally. While the pages of the season are open the season's car and stage are loaded with `Changes.visit()`, which does not touch the choice for single stages; `Changes.home()` brings that back.
* Another road is loaded only when its first stage is started, behind the loading page. In the calendar a rally changes its road only at a service: the one in Dorset does so twice, from the cliffs to the beach and on to the quarry.
* Store: `trollvei84.career`. `parse()` refuses everything that is damaged or has another version. With `?test=1` nothing is read or written.

## Another country

Stages in `src/stages.ts`, their paces with `node tools/rivals.mjs`, a rally with its `days` in `RALLIES`. A new rally can stand anywhere in the list. A season writes down the ids of its rallies when it begins (`cal`) and keeps them, whatever the calendar says later; ask `ralliesOf(S)`, not `RALLIES`. Seasons without `cal` were begun when there were four, `calendar()` knows which; those of the version before Dorset have five in `cal` and those before the snow six, and keep them. When a rally gets other stages, give it a new id and move the old one to `PAST`: seasons that were begun with it drive it to the end. That is how the Autumn Rally moved from Trollvei (`autumn`) to the mountain (`mountain`).

## Tests

* `node test/career.test.ts [rules | drive]`: calendar, times, points and ties, whole seasons that are saved and loaded at every step, restarts, wear and service, damaged entries of the store; then with the road: what worn parts cost, damage that comes along, lists of best times.
* `node tools/career.mjs [first] [later] [away] [roads]`: in Chrome, the computer drives. `first` = a new season, a page reload while the clock runs, restarts; `later` = a crash, the service, the end of the rally; `away` = the next rally on the other road and back to the main menu; `roads` = the rally in Dorset with another road at each service. Each needs one and a half to two minutes.
* `node test/career_keys.ts`: all pages with keyboard, gamepad and mouse, on invented data (`test/ui.html?career=2`).
