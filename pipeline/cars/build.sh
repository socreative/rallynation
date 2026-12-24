#!/bin/sh
# Another car out of a downloaded model, about five minutes.   sh pipeline/cars/build.sh sierra model.glb [donor.glb]
# The Impreza and the 205 borrow seats and dashboard: their donor is the model of the Sierra.
# BLENDER=/path/to/blender when it is not in the usual place. One step after the other: with 8 GB of memory two at once are too many.
set -e; here=$(cd "$(dirname "$0")" && pwd); root=$here/../..; old=$here/../car2; name=$1; glb=$2; donor=$3; blender=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
case $name in sierra) id=car3 suit=232,98,20;; impreza) id=car4 suit=16,150,120;; p205) id=car5 suit=120,175,30;; *) echo "which car?"; exit 1;; esac
work=$root/build/$id; out=$root/public/assets/$id; mkdir -p "$work" "$out"
for s in hurt driver; do node "$old/unpack.mjs" "$root/public/assets/car/$s.pack" "$work/$s"; done
python3 -I "$here/shape.py" "$name" "$glb" "$work" ${donor:+"$donor"}
"$blender" -b --factory-startup --python-exit-code 1 --python "$old/unwrap.py" -- "$work"
python3 -I "$old/pack.py" "$work"
rm -f "$work"/prt_?.npy
"$blender" -b --factory-startup --python-exit-code 1 --python "$old/light.py" -- "$work"
python3 -I "$here/paint.py" "$name" "$glb" "$work" "$out" "donor=$donor"
python3 -I "$old/paint.py" "$glb" "$work" "$out" what=light
python3 "$old/mesh.py" "$work" "$out"
python3 "$old/driver.py" "$out" $suit
