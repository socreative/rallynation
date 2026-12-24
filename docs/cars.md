# The other cars

Three cars are made out of models from Sketchfab, all [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The licence asks for the name of the author: it stands in `CREDITS.md`, in `public/licences.txt` and on the page Credits of the game, and must stay there.

| in the game | id | model | drive | how to get it |
|---|---|---|---|---|
| MERLIN RS | `car3` | [Ford Sierra Cosworth RS500](https://sketchfab.com/3d-models/ford-sierra-cosworth-rs500-4ce93fca01c2461fa27a6dcab7b01aaf) by TheTallOne | rear | a place on the podium of any rally of the championship (`src/career/prize.ts`) |
| KAZE GT | `car4` | [Subaru Impreza WRX 1996](https://sketchfab.com/3d-models/subaru-impreza-wrx-1996-0f780b0178e94ab294be62e5bd2fc07e) by Mac CGI, seats and dashboard from the Sierra | all four | free |
| LUTIN 16 | `car5` | [Peugeot 205 Gti](https://sketchfab.com/3d-models/peugeot-205-gti-b52c8e5e8070463ab1485039246f527c) by la_freizz | front | free |

Names, colours, stickers and number plates are invented. Badges, plates and lettering of real makers are taken off, in the shape as well as in the pictures; whoever changes something here keeps it that way. The [second car](car2.md) has its own steps in `pipeline/car2`, written for a model that already was a rally car.

The models are not in this repository. Download them as GLB, then:

    sh pipeline/cars/build.sh sierra  ford_sierra_cosworth_rs500.glb
    sh pipeline/cars/build.sh impreza subaru_impreza_wrx_1996.glb ford_sierra_cosworth_rs500.glb
    sh pipeline/cars/build.sh p205    peugeot_205_gti.glb

Each takes about six minutes and writes `public/assets/car3`, `car4` or `car5`, 9 to 10 MB. It needs what [car2.md](car2.md) needs. A visitor downloads only the files of the chosen car.

| file in `pipeline/cars` | what it does |
|---|---|
| `lib.py` | what the bodies have in common: surfaces with their numbers, `Along` (stretches a body smoothly so that its wheels reach ours), `thin` (fewer triangles), solids for cage, lamp pod, brakes and mud flaps |
| `shape.py` | step 1, asks the module of the car (`sierra.py`, `impreza.py`, `p205.py`) for its `build` |
| `paint.py` | step 5, brings the pictures of the model into the new layout and asks the same module for its `colours` |
| `inks.py` | lettering and signs for the liveries |

Unwrapping, packing, light and the last step are those of `pipeline/car2`; they read the tables that `shape.py` puts into `shape.npz`.

* **Must stay**: wheelbase 2.46 m, track, radius of the wheels, the box for collisions, and the places where the lamps shine from: four driving lamps at x ±.0975 and ±.292, z .6395 (`Shape.pod`), headlamps around x ±.5575, z .6065.
* **Relief**: the files of Sketchfab have the green axis of their normal maps upside down compared with glTF. `paint.py` takes it as it is; turned round, every gap becomes a ridge.
* **Thinning** eats the narrow rows of points beside the gaps between panels, and the light of the gap is smeared over the door. `thin(..., gaps=True)` holds them.
* **Numbers of the driving** are `CAR3`, `CAR4`, `CAR5` in `src/physics/params.ts`. After a change there run `node tools/rivals.mjs`: the rivals' times hang on them.
* **Cockpit**: the driver sits in the cabin of the first car in all of them, and looks over the bonnet of this one.

To look at a car: `?drive=car4&s=300&out=30&dist=5&up=1.3`, with a crash `&dmg=front:14`. The query also drives a car that has not been won yet.
