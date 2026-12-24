# Interface

`src/ui/`: loading screen, menu, entry form, settings, instruments, pause, time card, best times, error pages, the page for phones and the display on the steering wheel. DOM + CSS on top of the canvas, no framework, nothing from the network except the table of the world ([scores.md](scores.md)). 190 kB of source including the typeface, plus `public/assets/ui/still.avif` (95 kB).

## Use

```ts
import { UI, DashDisplay, loadSettings } from './ui';
const ui = new UI(document.body, loadSettings(), { start, restart, resume, menu, replay, settings, fullscreen, career }, { test });   // test: nobody plays, see below
ui.board = () => fingerprint(track);           // which table of the world belongs to this physics, asked for when it is needed
ui.setTrack(x, y, z, length);                  // centre line of the stage in metres, any number of samples: all maps are drawn from it
ui.loading(.4, 'Forest', '48 of 190 MB');      // the third argument is optional
ui.ready();                                    // the loading screen goes away with the next update()
// every frame
game.input.enabled = !ui.modal; ui.update(game.hud, game.playRate);
if (dash.draw(car, hud)) upload(dash.canvas);
```

* The pages follow `hud.phase`. `ui.modal` = a page is open: the interface reads keyboard, mouse and gamepad itself, keeps the keys away from the game, and also the release of a key that closed a page.
* After the finish the instruments stand still for 1.6 s, as long as the game shows the car from inside; then the time card comes. Back from the replay it comes at once.
* The second argument of `update()` only names the speed of the replay (`4×`, `Slow motion`, `Held`).
* `F` (full screen) and `H` (instruments) are handled here, in every phase.
* `ui.setSettings(s)`: settings that were changed somewhere else. The interface stores its own changes (`localStorage`: `trollvei84.settings`, `trollvei84.times`, `trollvei84.driver`, `trollvei84.world`) and reports them through `settings(s)`. Graphics and sharpness are stored only after somebody has chosen them; until then they follow from the measurement at the start.
* `ui.unsupported(reason)`, `ui.deviceLost(reason)`, `ui.fatal(title, text)` end everything with a page. `ui.slowGpu(name)`: menu and pause say how to give the browser the faster graphics card.
* `hud: false` hides all instruments, also the start clock; the time at the finish and the time card still come.
* Runs of the computer (`result.driver`) get into no list. With `test: true`, or in a browser that is steered by a program, there is no entry form and nothing is sent.
* Penalties are explained when `hud.penalties` grows: "Back on the road" when the car stands, "Corner cut" below the clock when it drives on.
* `result.time` contains the penalties, `hud.time` and `splits[].time` do not.

## Choosing a stage

* *Stage* opens the countries (`PLACES` in `src/stages.ts`), a country its stages with length and best time. The line below the title says something about the one that is chosen: `List.moved` in `widgets.ts` tells the page when that changes.
* *Weather* lists the kinds of day that the road of the chosen stage knows, and *Random*. The line below the name of the game says what the road is like ("dry tarmac"), or "random weather" while nobody can know. At the start line the road stands below the clock, and the time card, the list of best times and the copied result name it too. Without `sky` among the events there is no such entry.
* The page opens on the country and the stage of now. A new stage needs a row in `STAGES`, nothing here.

## The championship

`career.ts` has the pages, [career.md](career.md) the rules. The pages ask a `Desk` for everything that happens (`src/app/career.ts` in the game, a pretended one in `test/ui.ts`) and read the season with the functions of `src/career/state.ts`. Without `career` among the events there is no such entry in the menu.

| `data-page` | Page |
| --- | --- |
| `newseason` | car, level, calendar, rules |
| `rally` | the season as it stands: next step on the left, timetable and standings on paper. Also the end of a rally, the end of the season and the question before giving up |
| `service` | five groups with a bar (wear now, wear afterwards), time and penalty |
| `standings` | results stage by stage, the rally, the championship: tabs like the best times |

* *Career* is the first entry of the menu. The cursor starts on it when a season runs, otherwise on *Start stage*.
* In a rally the time card has the place on the stage and in the rally and goes on instead of driving again; the pause says how many restarts are left and asks for them. The instruments compare with the time to beat, not with the own best time.

## The first start, and phones

* The first "Start stage" opens the entry form: a name for the time card (2 to 16 Latin letters or figures, an empty field takes "Driver 4821"). It is never shown again; the name can be changed under *Driver*.
* `author.ts` holds name, links and logo of the author. `ask: true` would add the step of the original game (follow the author on X before the first start), `badge: true` the name in the corner, on the time card and on the page for phones. Both are off here. The credits always name the author: the licence of the art (CC BY 4.0) asks for it.
* With `badge: true`, who made it stands on every screen (`madeBy()`, the last child of `.ui`): in the corner, during the drive above the rev bar, also when H hides the instruments. A new page must leave the corner at the bottom right free, or move `.made`.
* On the form all letters go into the name, none reaches the game. A gamepad turns a wheel of letters: up and down, A next, X delete, B done.
* `index.html` asks `device.ts` first: phones and tablets get `handheld.ts` (30 kB with the letters, 97 kB for the picture) and nothing of the game. Laptops with a touch screen, Chromebooks and Macs get the game; `?pc=1` does it everywhere. Browsers without `navigator.gpu` get `nogpu.ts`: the interface with the page of `ui.unsupported()`, without the game, whose modules cannot even be loaded there.

## Files

| File | Content |
| --- | --- |
| `ui.ts` | class `UI`: pages, keyboard, gamepad, scale |
| `entry.ts`, `letters.ts`, `driver.ts`, `author.ts` | entry form, the name field, what is stored about the driver, who made it |
| `times.ts` | best times: the world and this computer |
| `career.ts` | the pages of the championship |
| `handheld.ts`, `handheld.css`, `device.ts` | the page for phones and tablets, and who gets it |
| `nogpu.ts` | the page for browsers without WebGPU |
| `pages.ts`, `widgets.ts` | the pages; lists, rows of settings, key caps |
| `hud.ts`, `digits.ts`, `clock.ts` | instruments, rolling figures, start clock |
| `map.ts` | drawing of the stage, finds the corners in the centre line; start, finish and splits come from the `Course` of the stage (`src/world/course.ts`) |
| `paper.ts`, `drawings.ts` | paper of the time card, arrows and signs |
| `dash.ts`, `dashfont.ts` | display on the steering wheel |
| `settings.ts`, `results.ts` | what is stored, valid ranges |
| `ui.css`, `typeface.css` | all styles; the letters |
| `build/` | scripts that made the letters and the still (below) |

## Design

* Four materials, each with one meaning: bare type on the picture (instruments, menu), a yellow direction sign (what is chosen), an engraved dark plate (settings, controls, credits), printed paper (times). Red and white tape means that something is wrong. Nothing else has a frame.
* The picture stays free: instruments sit in the corners and along the upper edge, where the cockpit has its roof. The pace note waits until the start clock is gone. Texts on the picture have a tight dark shadow instead of a box, checked on the brightest frames of the film.
* `1rem` = 100 px of a layout of 1920 x 1080, in steps of 1/24, so that lines and figures stay sharp in the usual windows. Classes for other shapes: `short` (low), `tight` (no key bar at the start), `narrow` (upright phone).
* The hints name keys or gamepad buttons, whichever was used last (`data-input` on `.ui`). There are no touch controls.
* `prefers-reduced-motion` switches the animations of the pages off.

## Speed

`update()` writes only what has changed: figures are strips that are moved with `transform`, texts are text nodes. Mean 0.003 ms, at most 0.4 ms. During a drive the browser needs about 0.05 ms per frame for style and layout.

## Dash display

A canvas of 1024 x 518 = the visible opening of the bezel, 88 x 44.5 mm. The renderer uses it as emission: sRGB to linear, times `DASH_EMISSION` (1.3, film units). Positions, sizes, colours and characters come from the film's `steering_wheel.py`; laid over a render of the wheel they coincide.

* While driving it shows what the film shows: gear, water and oil temperature. At the start line the two fields show revs and boost, after a split and at the finish time and difference.
* The car has no thermometers: the temperatures follow load and speed with some delay around the 89 and 103 °C of the film.
* The film has no rev bar, speed or oil pressure on this screen, so neither has the game. Revs are shown by the ten lamps above it, which are part of the car model: `ledColor(i)` and `ledsOn(rpm)` give the film's values.
* `draw()` returns true at most 30 times a second, while driving only when the gear or a temperature changes.

## How the assets are made

```
export FILM_DIR=... BUILD_DIR=...              # film project, folder for intermediate files; needs numpy and pillow with AVIF
blender -b --factory-startup --python src/ui/build/dash_outlines.py                          # characters and layout of the display -> BUILD_DIR/ui/dash_outlines.json
python src/ui/build/dash_font.py $BUILD_DIR/ui/dash_outlines.json src/ui/dashfont.ts
python src/ui/build/typeface.py src/ui/typeface.css [folder for .ttf files]                  # draws, spaces, kerns and embeds the typeface; no input
python src/ui/build/still.py FRAME.png public/assets/ui/still.avif 50                        # a graded frame of the film, 1920 x 1080
```

* The typeface "Trollvei" (500 and 700) is drawn by program for this game: straight lines and arcs with one pen in the manner of road signs, all figures equally wide. `glyphs.py` holds the letters, `outline.py` the geometry, `typeface.py` writes TrueType without other libraries.
* The characters of the dash are outlines of Blender's built-in font (`Bfont Regular`), which the film's scene uses. Blender's list of third-party licences does not name this font separately.

## Test

* `test/ui.html?screen=menu` shows every page with invented data, without the game; the parameters are listed in the file. `&bg=` puts any picture behind it. It keeps its data in the session storage, away from the best times of the game.
* `node test/ui_keys.ts [folder for pictures]` goes through all pages with the keyboard only, then with a pretended gamepad and with the mouse, and checks about 110 steps, entry form, weather and best times among them. Both need the dev server.
* `node test/career_keys.ts [folder for pictures]`: the same for the championship, half a minute. `test/ui.html?career=3` is a season in which three stages are over, `&hurt=1` adds a worn car, `&level=`, `&share=` (own times as a part of the computer's) and `&news=` change more; `?career=` has no season yet.
* `node test/scores.test.ts`: the leaderboard, without a browser.
