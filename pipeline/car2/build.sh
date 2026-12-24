#!/bin/sh
# The second car out of the downloaded model, about ten minutes.   sh pipeline/car2/build.sh ozutsu_ronin_rallyecar.glb [work folder]
# BLENDER=/path/to/blender when it is not in the usual place. One step after the other: with 8 GB of memory two at once are too many.
set -e; here=$(cd "$(dirname "$0")" && pwd); root=$here/../..; glb=$1; work=${2:-$root/build/car2}; out=$root/public/assets/car2; blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}; mkdir -p "$work" "$out"
for s in hurt driver; do node "$here/unpack.mjs" "$root/public/assets/car/$s.pack" "$work/$s"; done
python3 -I "$here/shape.py" "$glb" "$work"
"$blender" -b --factory-startup --python-exit-code 1 --python "$here/unwrap.py" -- "$work"
python3 -I "$here/pack.py" "$work"
"$blender" -b --factory-startup --python-exit-code 1 --python "$here/light.py" -- "$work"
python3 -I "$here/paint.py" "$glb" "$work" "$out"
python3 "$here/mesh.py" "$work" "$out"
python3 "$here/driver.py" "$out"
node "$here/unpack.mjs" "$out/exterior.pack" "$work/ext"
python3 "$here/plain.py" "$work" "$out"
