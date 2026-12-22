# The second car

The GAUPE is made out of the VARG R4 by one script, without Blender and without new light maps:

    python3 pipeline/car2/build.py

It needs numpy, scipy, Pillow with AVIF, node, and the condensed letters of macOS (another font works, the words look different). It takes about 25 seconds and writes `public/assets/car2/`, 6.8 MB:

| file | takes the place of | content |
|---|---|---|
| `exterior.pack` | `car/exterior.pack` | the body in another shape, 1,760 new triangles |
| `exterior_base.avif` | `car/exterior_base.avif` | another paint |
| `hurt.pack` | `car/hurt.pack` | the damaged car, with the new parts |
| `driver_base.avif` | `car/driver_base.avif` | helmet and suit in the colours of the car |

`files` in `src/cars.ts` says so to the loader. A visitor downloads only the files of the chosen car; the other ones stay in the store of the browser.

* **Shape**: `field()` moves every point, so nothing tears. Normals follow it. Round nose, lamps and arches that rise to the outside, longer roof with a steep tail, a line under the windows that climbs.
* **The windscreen must not move** (`test/cars.test.ts`): cabin, driver, rain and wiper are those of the first car.
* **New parts**: double wing, splitter with fins, skirts, diffuser. Each flat face takes one texel of the atlas with its colour that looks the same way, so it has a light that fits. They belong to the bumpers, the spoiler and the skirts of the damage model.
* **Paint**: the clear coat in `exterior_orm` tells what is paint and how dirty it is. Name, number and colours stand at the top of the script, the pictures in `sideview()`, `topview()`, `frontview()` and `backview()`.
* **Still shared**: cockpit, wheels, box for collisions, the places where lamps shine from. The atlas has the old bumps, so the edge of an old sticker can be felt under the new paint at a flat angle.

`/test/car_out.html?dir=...` shows a folder with all files of a car; link those of `car` and `car2` into one folder that ends with `_wip`.
