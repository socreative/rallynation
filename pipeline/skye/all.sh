#!/bin/sh
# Builds the whole stage Skye: public/assets/skye. About two minutes.   FILM_ROAD=<film project> BUILD_DIR=<folder for intermediate files> sh pipeline/skye/all.sh [land | pack]
set -e; cd "$(dirname "$0")/../.."; B=$(mkdir -p "$BUILD_DIR" && cd "$BUILD_DIR" && pwd); export PYTHONDONTWRITEBYTECODE=1 BUILD_DIR="$B"
[ -f "$B/skye/relief.npz" ] || python3 pipeline/skye/relief.py
FILM_DIR="$FILM_ROAD" python3 pipeline/skye/setup.py
export BUILD_DIR="$B/skye" FILM_DIR="$B/skye/film" STAGE_OUT="$PWD/public/assets/skye" STAGE_OPEN=1 STAGE_ROAD=skye; B="$BUILD_DIR"; mkdir -p "$STAGE_OUT" "$B/road" "$B/stage" "$B/old"
( cd "$FILM_DIR/assets" && RELIEF="$B/relief.npz" python3 drive.py && RELIEF="$B/relief.npz" python3 env_build.py )
for f in props scatter; do [ -f "$B/old/$f.pack" ] || node pipeline/lib/unsqueeze.mjs public/assets/stage/$f.pack "$B/old/$f.pack"; done
python3 pipeline/skye/move.py furniture
( python3 pipeline/road/land.py prep && node pipeline/road/land.mjs && python3 pipeline/road/land.py finish && node pipeline/lib/squeeze.mjs "$B/road/land_raw.pack" "$STAGE_OUT/land.pack" ) & one=$!
( python3 pipeline/stage/make_scatter.py && STAGE_FURNITURE="$B/stage/furniture.npy" python3 pipeline/stage/make_track.py && python3 pipeline/skye/move.py props ) & two=$!
wait $one; wait $two
( python3 pipeline/road/mesh.py && node pipeline/lib/squeeze.mjs "$B/road/road_raw.pack" "$STAGE_OUT/road.pack" ) & one=$!
( RELIEF="$B/relief.npz" python3 pipeline/skye/hills.py ) & two=$!
python3 pipeline/skye/light.py; wait $one; wait $two; ls -la "$STAGE_OUT"
