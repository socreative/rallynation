# The second car

The body of the RONIN RS is the model [Ozutsu Ronin Rallyecar](https://sketchfab.com/3d-models/ozutsu-ronin-rallyecar-582cbda0558d47c19695d0bfeafb96dd) by [Swiss_Fox](https://sketchfab.com/Swiss_Fox), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The licence asks for the name of the author: it stands in `CREDITS.md` and on the page Credits of the game, and must stay there. The model itself is not in this repository. Download it from that page as GLB, then:

    sh pipeline/car2/build.sh ozutsu_ronin_rallyecar.glb

It needs Blender 5, numpy, scipy, Pillow with AVIF and node, takes about ten minutes and writes `public/assets/car2/`, 9 MB. `files` in `src/cars.ts` tells the loader which file of the first car each one replaces. A visitor downloads only the files of the chosen car.

| step | what it does |
|---|---|
| `shape.py` | turns the model into car space, fits it to the wheels of the physics (length .84, width .88, height .89) and sorts it: nodes, lamps, panes, parts that can be torn off. Mud flaps are new |
| `unwrap.py` | a texture layout in which no point is used twice. Good islands of the model stay, folded ones are unwrapped again |
| `pack.py` | puts 5,350 islands into one atlas, 600 texels per metre on the paint |
| `light.py` | light from the 24 directions for every texel, as for the first car |
| `paint.py` | colours, roughness, metal; black becomes graphite, dirt from the road on top |
| `mesh.py` | `exterior.pack` with a light version for the distance, `hurt.pack` for the damage |
| `driver.py` | suit and helmet in blue |
| `plain.py` | one flat blue instead of the stripes, names and numbers of the model; badge painted over, letters off the brake covers. Only the dirt of the road stays. It works on the finished picture: another colour needs `shape.py`, `unpack.mjs` and this step, half a minute without Blender, and takes `r,g,b` as its last argument |

* **Two rooms**: from the seat the driver looks out of the cabin of the first car, over the bonnet of this one. Seen from outside the car has its own seats, cage and dashboard, and the driver sits in them a little lower (`ownCabin` in the meta of `exterior.pack`, read by `src/render/car.ts` and `cabin.ts`). So the shape is free. A bonnet that is higher than that of the first car would be seen from below, with the engine under it: `ownCabin.sink` says by how many metres the bodywork goes down while the driver looks over it (.135 here; `Car.lower`). The camera on the bonnet stands higher by the same amount (`FrameBuilder.raise`). To try another value without building the car again: `node pipeline/lib/meta.mjs public/assets/car2/exterior.pack ownCabin.sink=.14`.
* **Bodywork seen from the seat** has `hero: 1`: bonnet, mirrors and what lies ahead of the windscreen. The rest would stand inside the cabin.
* **Must stay**: wheelbase, track, radius of the wheels and the box for collisions. Rain, dust, dents and sound have these numbers written into them.
* **Damage**: bumpers, bonnet, wing, mirrors, lamps and panes come off. Lamp pod, roof scoop and skirts are parts of the first car only. The engine under the bonnet is the one of the model.
* **Shared with the first car**: cockpit, box for collisions, the places where the lamps shine from.

`/test/car_out.html?dir=...` shows a folder with all files of a car; link those of `car` and `car2` into one folder that ends with `_wip`. In the game: `?drive=car2&s=300&out=40&dist=5&up=1.3`, with a crash `&dmg=front:14`.
