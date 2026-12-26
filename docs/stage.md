# The stage: track, plants in their places, things beside the road

`public/assets/stage/{track,run,scatter,litter,props}*` are made from the film project by `pipeline/stage/`. The byte layout of every file stands in [ASSETS.md](ASSETS.md) and, complete, in the `note` of its `meta`.
Coordinates: `s` = metres along the centre line, 0…1604 (3208 on the long road); `d` = metres to the right of it. World: X east, Y north, Z up; heading 0 = north, clockwise.

| file | MB | content |
| --- | --- | --- |
| `track.pack` | 5.7 | centre line, height that the wheels feel, water, dirt, softness, 11,994 solid things, map world → (s, d) |
| `run.pack` | 1.0 | the drive of the film at 120 Hz and all its cameras at 30 Hz, with exposure and sun |
| `scatter.pack` | 8.1 | 695,696 plants, trees, stones, leaves: place, turn, size, variant in 16 bytes, and (s, d) |
| `litter.pack` | .17 | shapes of the small things on the road |
| `props.pack` + 3 pictures | 1.6 | posts, snow poles, tape, boards, signs, fences, culverts, timber: 96,533 vertices |

## `src/world/track.ts`
`Track.load(url)`; no function makes objects when it gets an `out`. `sample(s)` centre line · `toWorld(s, d)` · `project(x, y, hint)` → (s, d), exact and continuous even in the hairpin · `height`, `normal`, `surface` (water, dirt, soft) · `solidsNear(x, y, r)` · `runAt(t)`, `runAtS(s)`, `filmCamera(shot, frame)` the film.
* The fine noise of the tarmac (3.5 mm) that the car of the film felt is **not** in `h_road`; its numbers are in `meta.rough`.
* `h_road` is the tarmac inside the broken edge and the visible ground outside of it, with shoulder and ditch. `h_land` holds means over its cells.
* `meta.solidInfo` says for every type whether it is fixed, breaks or bends, and its mass.
* Compared with the functions of the film at 100,000 places (`check_track.py`): tarmac 0.12 mm off in the mean, 99 % below 1.1 mm; land beyond 4 m 8 mm in the mean.

## The world behind the ends (`src/world/ends.ts`, `src/render/wgsl/ends.wgsl`, `pipeline/stage/ends.py`)
The film ends at s = 0 and s = 1604. The game shows both ends, so the world goes on there for 300 m as its own **mirror image**; the mirrors are upright planes across the road. (s, d) with s < 0 is the image of (−s, d), s > 1604 that of (3208 − s, d), at the same height and on the same side of the road.
* Nothing of light, sun, water or ground had to be made again: look it up at the folded place (`world_fold(p)`, `stage_fold(s)`; `foldS(s)`). Meshes are drawn once more with `world_image(rel, end)`; a reflection turns the winding of triangles round.
* `Track` goes on by itself: `project` gives s < 0 or > 1604 there, all other functions take such an s. `track.length` stays 1604.
* `scatter.pack` holds 74,000 images (small plants only as far as they can be seen), its first 10 m cell begins at `10 · meta.firstCell` = −300 m. `sd` of an image is that of its original. Seventy metres of dense spruces close the view 225 m behind each end: of 241 rays at eye height within 20° of the road none leaves the world, from seven places between s = 1380 and 1600 and four at the start, looking back. The game draws trees up to 320 m away: with that limit, too, a tree stands in every direction within 6° of the road while a car rolls out from s = 1545 to 1720.
* `solids` 10121… are the images: trees, stones, bushes for 130 m, posts, poles and culverts for 230 m. No boards, signs, fences and stacks.
* The images of posts and signs are turned, not reflected, so that their reflectors look at the driver.

## Start, finish, stop (`race.py`)
The film shows none of them. Boards: start s = 17, yellow warning 1402, finish 1500 (each at d = ±3.3), stop 1603.4 (right); tape on both sides 1479…1501. They are solids 10104–10120, behind everything that the film has.

## A stage is a stretch of a road (`src/stages.ts`, `src/world/course.ts`)
`STAGES` names a road, a direction and sometimes only a part of the road. `courseOf()` makes the `Course` of it, in the driver's metres from the end of the road where he begins:
* `start` 10 m after its beginning, `finish` 104 m before its end, `splits` at a quarter, a half and three quarters. On the first two roads these are 10, 1500 and 401, 802, 1203.
* Clock, notes, map, cameras, boards and leaderboard take their numbers from `track.course`, nothing else knows a length. Notes outside the stretch are left out.
* A part begins in the middle of its road: `s` at its start is not 10. Another stretch of the same road needs no new files and starts at once.
* Start and finish of a part belong to the fingerprint of the physics (`src/game/record.ts`), so its times have a table of their own. Whole roads keep their old fingerprint.

## Weather (`src/game/stage.ts`)
`AIR` holds the usual day of every road: sun, rain and fog over `s`, and its two suns. `Game.look` puts another day on the same road: `dry`, `storm`, `fog`, and on the moor `dusk`, the evening from start to finish. On gravel the usual day is a dry one, so `dry` is left out there; `isDry(look, road)` knows this, and `lookText(road, look)` has the names for the menu. `looksOf(road)` lists what a road can do; `?look=fog` shows it.

Storm, fog and evening change picture and sound only: the road is as wet as on the usual day, so those times can be compared. A dry day is another road:

* **Physics:** the car gets other numbers (`onDry(spec)` in `src/cars.ts`, [physics.md](physics.md)). `Game.dry` says so, and `Weather.wet` (1 or 0) always follows it, so picture, sound and grip cannot disagree.
* **Times:** another `CarParams` means another fingerprint, so a dry run has its own table of the world, best time, ghost and list on this computer (`.dry` behind the names in the store). The wet ones are what they were.
* **Picture:** standing water sinks by 45 mm, which empties the puddles and leaves the ditches full; the tarmac is rougher and loses its mirror; no rain, no drops on the panes, no spray; the car drives without lights ([outside.md](outside.md)). Loose ground gives dust ([fx.md](fx.md)).

**Who chooses:** `src/game/day.ts`. The player takes one of the looks in the menu, or *Random*: then every start from the menu draws another one, never the same twice running, and "Drive again" keeps it. A look that a road does not know becomes the road's own. A rally has its own weather ([career.md](career.md)).

## The other direction (`src/stages.ts`, `src/world/back.ts`)
"Trollvei reversed" and "Skye reversed" are the same roads from their end to their beginning; no file is made for them. `?stage=back`, `?stage=skyeback` or the menu chooses them; when the road is loaded already, the change takes a moment (docs/app.md).
* **The game** (physics, clock, notes, computer driver, cameras) gets `track.turned()`: a view of the track with s' = length − s and d' = −d. Start, splits and finish of a whole road keep their numbers. The fingerprint of the physics differs, so every car has a table of its own there, and `checkRun` finds the direction by itself.
* **The picture** stays in the coordinates of the film: `App.seen()` hands over the car with its original s and d. Weather and sound tables are looked up with `track.origin(s)`, or `Controls.back`.
* **Boards and tape of the race** (`RACE` in `back.ts`: solids 10104-10120 on Trollvei, 1106-1122 on Skye, 2189-2205 on Quiraing, 10648-10664 on Kuusijärvi, 21658-21674 on Pitkäharju) stand at the lines of the whole road in the files, and go to those of the stage that is driven. `turned()` moves the solids, `src/render/props_back.ts` their triangles while the props are loaded.
* **Cameras** of the replay are turned by `shotsOf()`. `PARKS` in `cameras.ts` holds the places of the car behind the menu, for each direction; the first one that lies on the stage is taken. Roads without cameras chosen by hand get them from `along()`: a tripod in every bend and behind every jump.
* On Trollvei the baked sun still has the thin shadows of the boards at their old places.
* `node test/back.test.ts` checks all of it on both roads and lets the computer drive both cars to the finish.

## Things beside the road (`src/render/props.ts`, `wgsl/props.wgsl`)
* One mesh in world space, cut into stretches of 50 m, two levels of detail. 392 `pieces` can fall; each has a row in a table of matrices, so a fallen post costs nothing.
* Poles, posts and wires are **axes with a radius**, not tubes: the shader makes them at least about a pixel wide and takes the same share of their colour away. That is why they do not sparkle.
* Tape and wires know the two posts between which they hang: they follow a falling post and tear when it is too far away.
* `Flight` moves what was hit: rigid body at 240 steps per second with air, ground friction, bumper, bonnet and windscreen of the car. The path is stored, so the replay shows the same accident, forwards and backwards. A new run calls `reset()`; without it the class notices by itself that the clock went back.
* Sky light on them comes from the light volume times the openness of the thing itself; the ground below is **not** in this factor (the volume knows it already).

## How it is made
```
export FILM_DIR=… BUILD_DIR=…                                   # film project, folder for intermediate files; numpy, scipy, pillow
blender -b --python pipeline/stage/measure.py                   # how thick trees and stones are at the height of a bumper
python pipeline/stage/make_track.py                             # track.pack; then check_track.py
python pipeline/stage/make_run.py                               # run.pack
python pipeline/stage/make_litter.py && python pipeline/stage/make_scatter.py
blender -b --python pipeline/stage/props_bake.py                # materials of the film on the light shapes
python pipeline/stage/make_props.py
python pipeline/stage/publish.py track.pack scatter.pack …      # only if the steps above ran without node: squeeze and copy
```
`track.pack` and `run.pack` are gzip only, never with "vertex" or "index" hints: the server of the leaderboard drives every run again with them and cannot load the WebAssembly decoder of the mesh codecs.
The scripts do not copy the generators of the film, they call them or repeat their random draws in the same order. Places of plants are rounded to 2 mm (on the road 1 mm), otherwise no codec could pack them.

## Proofs
* `node test/track.test.ts` – `Track` against values of the film (`track.ref.json`), the ends, speed of every function.
* `test/stage.html?s=850&zoom=6` – map of everything: ground, plants, solids, driving line. Drag, wheel, keys 1–4, text under the pointer.
* `test/stage_props.html?view=s:d:h:yaw:pitch:fov` – things beside the road alone, as linear light, to be compared with `props_ref.py` (Cycles); `hit=post:3:25:.4` stages an accident, `calm=1` measures flicker.
* `look.py -- check` – every instance against the matrices of the film's geometry nodes.

## The roads on Skye

Two roads of their own over open moor. They use the sky, the plants, the litter and the materials of Trollvei; everything else is in a folder of its own and takes the place of Trollvei's files by `ROADS` in `src/stages.ts`. Only the files of the chosen road are loaded.

| Road | Metres | Folder | Stages |
|---|---|---|---|
| `skye` | 1604, like Trollvei | `public/assets/skye`, 37 MB | Skye, both ways |
| `quiraing` | 3208: 1.5 km fast along a loch, then two hairpins up to a pass below a cliff | `public/assets/quiraing`, 67 MB | Quiraing, and its halves Staffin (0…1640) and Flodigarry (1568…3208), all both ways |

    FILM_ROAD=<film project> BUILD_DIR=<folder> sh pipeline/skye/all.sh skye        # everything, no Blender: skye 3 minutes, quiraing 10

| File in `pipeline/skye` | What it makes |
|---|---|
| `roads/<road>.py` | **all numbers of a road**: lengths and radii, heights, jumps, water, trees, signs, hills, shore, cliff, light. Begin here for another one |
| `shape.py` | the line. `python shape.py map.png` draws it |
| `relief.py` | the country out to 7 km. Land rises along a few lines while water cuts it down (stream power law); ridges stay jagged, other hills are rounded. A shore beside the road, and a cliff with the blocks that have slid down from it |
| `over_route.py`, `over_side.py` | heights, puddles, jumps; what grows where |
| `setup.py` | copies the film's stage tools and changes the copy; the film project is only read |
| `move.py` | signs, posts, fences, tape and stones of Trollvei, put up along this road; on a longer one they are used again |
| `light.py` | light under an open sky by formula, no baked shadows (`suns` is empty in `sun.pack`) |
| `hills.py` | `hills.pack` and its three pictures: everything farther than about 125 m from the road, and the water beside it |

What the code knows about them, all by `Track.roadId` (`road_id` in the head of `track.pack`) or by `ROADS[…].moor`:

- **Finish.** `setFinish()` in `src/world/ends.ts` moves the mirror at the end of the road, and `finishRow()` hands the same numbers to the shaders (`A.finish` in `ambient.wgsl`). `Track.use()` does it for the road that is being driven; the menu may look at another one meanwhile. All roads must begin at 0, 0 towards +Y.
- **Hills.** `src/render/hills.ts` draws the mesh into the picture and into its mirror in the wet road. It ignores the reach of the view. The mesh leaves a gap where the road's own land lies, so `ground.ts` draws that land to its end as soon as there are hills: from the loch one sees the pass 2 km away.
- **Air and grass.** `A.d.z` in `ambient.wgsl` (number 6 of `light.pack`) is 1 here: `moor_fog()` lets the eye reach the mountains, `moor_tone()` turns green turf into straw and rust.
- **Weather, cameras, menu, sound.** `AIR`, `SHOTS_SKYE`, `PARKS`; the echo of the wood and the repair patches are off. The first sun stands behind the driver, the second one in the west over the sea. `relief.py` keeps that direction free, and both suns are written down in `stage.ts`, `light.py` and `hills.py`: change them together.
- **Length.** `s` is stored in steps of 5 cm in 16 bits without sign: 3276 m is the longest road. The light volume has a step of 4 m on the long road, because a 3D texture ends at 2048 places.

`node test/skye.test.ts` checks files, finish, ground, hills, cameras, weather and a drive of both cars. `node test/sections.test.ts [road] [drive]` does the same for the long road and all its stages.

## The roads in Finland

`kuusijarvi` ("spruce lake"), 1604 m of gravel through a summer wood, two jumps, driven both ways: `public/assets/kuusijarvi`, 46 MB. It is the first road where trees stand close and the sun is high.

`pitkaharju` ("long ridge"), 3208 m, 90 MB, cut in two halves like Quiraing: Koivuranta ("birch shore", 0-1640 m) runs fast past an open birch meadow, Karhunmäki ("bear hill", 1568-3208 m) is tighter and hillier. Four jumps, at 725, 1312, 2418 and 2702 m.

    FILM_ROAD=<film project> BUILD_DIR=<folder> sh pipeline/finland/all.sh kuusijarvi | pitkaharju        # everything, no Blender; the long one needs a quarter of an hour

It is built like the roads on Skye and borrows `shape.py` and `move.py` from there. `pipeline/finland` has what is different:

| File | What it makes |
|---|---|
| `roads/<road>.py` | all numbers of the road: bends, heights, jumps, washboard, puddles, where the wood begins and which trees it has |
| `over_route.py`, `over_side.py` | the surface of a gravel road (two swept tracks, loose stones between and beside them, no patches, no tarmac), and the wood along it |
| `light.py` | three steps, half a minute together. `sun`: shadows of all trees for one high sun ([sun.md](sun.md)). `sky`: how much sky every place sees through the leaves, by sweeping a grid of the wood on the processor; one volume for the closed sky (`light.pack`), one for the summer day with its sunlit leaves (`evening.pack`). `drive` draws it for a look |

What the code knows about it:

- **`A.d.z` = -1** (number 6 of `light.pack`) means summer wood: `summer()` in `ambient.wgsl`. Blue sky with clouds (`summer_sky()`, the same formula stands in `light.py`: change both), green leaves out of the autumn ones (`summer_leaf()` in `scatter_shade.wgsl`), `gravel.wgsl` in place of the tarmac.
- **`gravel` in `track.pack` and `ROADS`.** The ground is loose from edge to edge (`dirt` .84 and more), which is what the car feels. The computer drives at .84 of its usual pace and brakes earlier (`Pace.loose` in `ai.ts`), dust comes as large clouds ([fx.md](fx.md)), and the tyres do not squeal.
- **Exposure.** `frame.ts` goes to a darker look (`BRIGHT`) as the high sun comes out, or the gravel would burn out.
- After the jumps the belly may touch the gravel. That is heard, but leaves no dent and no wear.

`node test/summer.test.ts [kuusijarvi | pitkaharju | worbarrow | hive | winspit | ravneskar | vinterskar] [road | drive | people]` checks files, ground, light and weather, a drive of every car both ways, and drivers from careful to full throttle.

## The road in Dorset

`worbarrow`, 1604 m of old tarmac along the edge of chalk cliffs, one jump at 888 m, driven both ways: `public/assets/worbarrow`, 33 MB. The land is invented; Worbarrow is a bay on the real coast. The edge is about 20 m to the right of the road at the bays, and 25 m from its middle a car is put back.

    FILM_ROAD=<film project> BUILD_DIR=<folder> sh pipeline/dorset/all.sh worbarrow        # everything, no Blender, four minutes

It is built like the roads on Skye, with the same names for the same things. `pipeline/dorset` has what is different:

| File | What it makes |
|---|---|
| `roads/worbarrow.py` | all numbers of the road, and of its coast: shore line, stacks, the arch, the ridge and its dry valleys, gorse, hedges |
| `relief.py` | the country: broad chalk hills, valleys as a share of the height of the ridge, and a shore with a cliff where the sea has cut it open |
| `over_side.py`, `setup.py` | what grows where: short turf, gorse in flower, hedges. Chalk is dry, so ditches hold water only at the two springs (`SPRINGS`) |
| `hills.py` | `hills.pack` and its pictures. It uses `pipeline/skye/hills.py` for the land and adds rocks that no height field can hold, stacks and the arch, as meshes of their own |
| `sky.py` | fair-weather clouds, marched through a field of noise, 5 s. They go into `evening.pack` as cover and brightness (`meta.shade`) |
| `light.py` | light under the closed sky and on the summer day |

What the code knows about it:

- **`A.d.z` = 2** means downs: `downs()` in `ambient.wgsl`. `summer()` is true here and in Finland, `gravel()` only there. `clear_sky()` and `downs_sky()` have a twin in `sky.py`: change both.
- **`downs.wgsl`** is the chalk: beds, bands of flint, stains, scree and shingle by height above the sea. The land beside the road and the hills behind it both call `coast_at()`, so a cliff looks the same on either side of their border.
- **The sea** is `downs_sea()` in `hills.wgsl`. The blue channel of `hills_shape.avif` is the distance to the water line here (0…255 = -100…100 m); surf and shallows follow it.
- **`summer` in `ROADS`** makes a sunny day with a dry road the usual weather, also on tarmac.

## The beach in Dorset

`hive`, 1604 m of sand below golden sandstone, one jump at 1262 m in the dunes, a ford at 556 m, driven both ways: `public/assets/hive`, 21 MB. The land is invented; Hive Beach is a place on the real coast. Built with the same command as Worbarrow, `all.sh hive`. The switch for everything is `SAND = True` in `roads/hive.py`.

| File | What it makes |
|---|---|
| `roads/hive.py` | the numbers of the road and of the beach: how wide it is, how high and how steep the cliff behind it (`BEACH`), dunes, the stream, blocks beside the track, and `THINGS`: huts, boats, groynes, flags |
| `relief.py` | `strand()`: beach, scree, wall and the edge of the land, by the distance to the water; `sand()` is the slope of the beach |
| `over_sand.py`, `over_strand.py` | the track: two ruts, ripples, the ford, no edge; what a wheel finds (`nature()`): firm where it is damp, soft beside the line where it is dry; and what grows there |
| `setup.py` | blocks at the foot of the wall, the tide line, the water of the stream |
| `things.py` | huts, groynes, boats, flags on canes that give way, and a row of solids along the foot of the cliff |
| `light.py` | shadows of rocks, huts and grass with the tool of Finland, without grass above the ground |

- **`A.d.z` = 3** means beach: `strand()` in `ambient.wgsl`. `downs()` and `summer()` stay true there, `gravel()` does not, although `gravel` in `track.pack` is true.
- **`sand.wgsl`** makes the sand of the track and of the land from one function of the place in the world, `sand_at()`. Up to about 1.5 m above the sea it is damp. The waves on the sand are `swash()`. The road mesh and the land dive under each other at 3.2 m from the middle, where both have the same height; their normals turn upwards there, or the seam would show.
- **`gold_at()`** in `downs.wgsl` is the sandstone, `sandstone()` in `scatter_shade.wgsl` a fallen block of it, `marram()` the grass of the dunes.
- **Water.** On a dry day puddles run away everywhere but here (`meta.sea`): the ford stays. More than 6 m from the middle everything below the sea counts as water.
- **Dust** rises only where the sand is dry (`emit.ts`).

## The quarry in Dorset

`winspit`, 1604 m of white gravel through a limestone quarry above the sea, driven both ways: over the turf between dry stone walls, through a cutting and under an arch of rock into the pit (17 m, the turf lies at 38 m), around the pool, up two ramps with a hairpin, over a crest at 1030 m and along the cliffs. `public/assets/winspit`, 29 MB. Quarries like this lie on the real coast, one of them has the name; this one is invented. Built with `all.sh winspit`. The switch for everything is `QUARRY = True` in `roads/winspit.py` (`SAND` is true as well: no crown, no ditch, no verge).

| File | What it makes |
|---|---|
| `roads/winspit.py` | the numbers of the road and of the quarry: `PITS` (outline, floor, benches), `LAKE`, `HEAPS`, and `YARD`: arch, galleries, blocks, walls, machines |
| `relief.py`, the part below `PITS` | `quarry()`: the old plateau, what has been dug out of it, and the ramps: rock goes up beside the road as a wall, loose stone goes down as a bank. Every piece of the road has its say, so the ramps of the hairpin get along |
| `over_quarry.py`, `over_pit.py` | the track: gravel without an edge that runs out into the floor of the pit; no culverts |
| `rubble.py` | broken stone below the walls and on the heaps, the water of the pool |
| `yard.py` | arch, galleries, stacks of blocks, dry stone walls, derrick, excavator, dumper, containers, and a row of solids where the rock stands beside the road. `things.py` puts all of it into `props.pack` |
| `nets.py` | the surface of a field as a mesh, for rock with holes in it (also stacks and arches in the sea) |
| `light.py` | the shadows of Finland, and the ground itself as something that throws one |

- **`A.d.z` = 4** means quarry: `quarry()` in `ambient.wgsl`. `gravel()`, `downs()` and `summer()` are true there, `strand()` is not.
- **`quarry.wgsl`** has the floor (`quarry_floor()`, one function of the place in the world for road and land), the land and the colour of the pool. **`stone_at()`** in `downs.wgsl` is the wall: beds, joints, marks of the drill, soil on top.
- **`stuff()`** in `props.wgsl` gives painted things a material: cut blocks, dry stone, rock, sheet metal.
- **`quarry_bounce()`** in `ambient.wgsl` is the sunlight that the white floor throws back at walls and blocks. Without it everything in the shade was as blue as the sky.
- **The pool** is 1.4 m deep and can be driven through, slowly. `Track.surface()` knows it from `meta.pool`; spray and wet tyre marks come from water deeper than 6 cm, on a dry day too.

## The mountain road in Norway

`ravneskar` ("raven pass"), 3208 m of tarmac, cut in two halves like Quiraing: Langvik ("long bay", 0-1640 m) runs along a fjord through autumn forest and through a tunnel of 49 m at 717 m, Femsvingen ("five bends", 1568-3208 m) climbs five hairpins out of the wood to an open pass. One jump, at 1495 m, 41 m before the finish of Langvik; on the pass, at 2932 m, there is only a crest, because it lies in a bend. `public/assets/ravneskar`. The land and the names are invented.

    FILM_ROAD=<film project> BUILD_DIR=<folder> sh pipeline/norway/all.sh ravneskar        # everything, no Blender

| File in `pipeline/norway` | What it makes |
|---|---|
| `roads/ravneskar.py` | the numbers of the road: line, heights, rock cuts (`CUTS`), walls on the side of the valley (`DROPS`), the spur with the tunnel (`NOSE`, `TUNNEL`), the waterfall and its stream (`FALL`, `STREAM`), how dense the wood is on either side (`ZONE`) and where it opens to the water (`VIEWS`) |
| `over_relief.py` | the country: fjord, slopes that hold the hairpins, peaks, beds dug for falling and running water |
| `over_route.py`, `over_side.py`, `setup.py` | the surface, what grows where up to the tree line, the changed copy of the film's tools |
| `works.py` | what is built: tunnel, guard stones, dry walls below the road, ribbons of water. `things.py` of Dorset puts it into `props.pack` (`THINGS = dict(BUILDER="works")`) |
| `hills.py` | the distant country, with the snow line and the crowns of the wood in its picture |
| `light.py` | the shadows and the sky of Finland, the clouds of Dorset, walls that throw shadows, and darkness in the tunnel (`dark()`) |

- **`STEEP = True`** in the road file: rock beside the road is higher than the usual formats hold, so `land.py` and `make_track.py` store it in coarser steps.
- **`A.d.z` = 5** means fell: `fell()` in `ambient.wgsl`. `wide_sky()` is true for everything from 2 on, `downs()` only up to 4.
- **`fell.wgsl`** is the rock (`gneiss()`, one function of the place in the world for land, hills and built things), white water, and how far up the wood goes (`above_wood()`). The fjord is `fjord()` in `hills.wgsl`.
- **`tunnel` in `ROADS`**: no rain inside, little fog, lamps on (`Weather.dark`), and the engine echoes (`open`, a curve along the road here).

## The mountain road in winter

`vinterskar` ("winter gap") is `ravneskar` in March: the same line, mountains and tunnel under snow, as a whole and in the same two halves, Rimvik ("rime bay") and Kvitsvingen ("white bend"). `public/assets/vinterskar`; the four files of the hills are those of `ravneskar`.

    FILM_ROAD=<film project> BUILD_DIR=<folder> sh pipeline/norway/all.sh vinterskar

- **Land**: `roads/vinterskar.py` takes all numbers of `ravneskar.py` and sets `WINTER`, the depth of the snow (`DEEP`), the height of the banks along the road (`BANKS`) and the distance of the snow poles (`POLES`). `over_snow.py` has the road, the banks and the snow behind them, `over_drift.py` takes away the small plants and sinks the trees. A wheel stands lower than what one sees (`sunk()`): the snow gives way.
- **Surface**: `dirt` is how loose the snow lies, `soft` how deep a wheel is in the bank, `patch` = 0 where the rock of the tunnel shows. `meta.snow` in the head of `track.pack` tells the game that it is snow.
- **Grip**: `snowed()` in `params.ts`, factors of the numbers for gravel. `Car` puts the tyres on by itself on such a road, so nothing else has to know.
- **Banks**: `bank()` and `DRIFT` in `collide.ts`. They hold what moves into them, push back a little, cost speed (`plough`) and break at `all` newtons across the road. `ICY` in `ai.ts` is the pace of the computer.
- **Picture**: `A.d.z` = 6, `frost()` in `ambient.wgsl` (`fell()`, `wide_sky()` and `summer()` are true as well); `snow.wgsl` for road and land, `winter_rock()` in `fell.wgsl`, `winter_shade()` and `frozen_fjord()` in `hills.wgsl`, `winter_leaf()` in `scatter_shade.wgsl`. The road is never wet there (`weather.wet` = 0 on every kind of day), so there is no spray and no mirror, but white powder.
- **Weather**: days without sun bring fresh snow (`fresh_snow()` in `snow.wgsl`), `storm` is a snowfall, `fog` white fog, `SNOWING` in `stage.ts` has their thickness. `weather.rain` is how much falls: `flake()` in `src/fx/rain.wgsl` draws flakes in the place of drops, `MELT` in `windscreen.ts` is the share of them that ends as drops on the warm glass, and nobody hears them. The car then has the numbers of the wet road under its winter tyres, 2 to 3 % slower than on hard snow, and drives with its lamps on.
- **Sound**: `C.snow` in `controls.ts` makes the tyres dull and quiet.

After a change of grip or banks: `node tools/rivals.mjs vinterskar`, and `node test/summer.test.ts vinterskar people`, which also checks that nobody gains by driving flat out from bank to bank.
