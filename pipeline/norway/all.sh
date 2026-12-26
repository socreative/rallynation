#!/bin/sh
# Builds a road in Norway: public/assets/<road>, a few minutes. The numbers of the road are in pipeline/norway/roads/<road>.py. No Blender, no graphics card.
#   FILM_ROAD=<film project> BUILD_DIR=<folder for intermediate files> sh pipeline/norway/all.sh ravneskar [folder for the result]
set -e; cd "$(dirname "$0")/../.."; ROAD="${1:?name of the road}"; B=$(mkdir -p "$BUILD_DIR" && cd "$BUILD_DIR" && pwd); export PYTHONDONTWRITEBYTECODE=1 BUILD_DIR="$B" SKYE_ROAD="$PWD/pipeline/norway/roads/$ROAD.py"; T=$(date +%s); say() { echo "== $1 $(($(date +%s) - T)) s"; }
FILM_DIR="$FILM_ROAD" python3 pipeline/norway/setup.py
export BUILD_DIR="$B/$ROAD" FILM_DIR="$B/$ROAD/film" STAGE_OUT="${2:-$PWD/public/assets/$ROAD}" STAGE_OPEN=1 STAGE_ROAD="$ROAD"; B="$BUILD_DIR"; mkdir -p "$STAGE_OUT" "$B/road" "$B/stage" "$B/old"
export STAGE_LENGTH=$(python3 -c 'import os,runpy; print(runpy.run_path(os.environ["SKYE_ROAD"])["L"])')
[ -f "$B/relief.npz" ] || ( cd "$FILM_DIR/assets" && RELIEF="$B/relief.npz" python3 skye_relief.py ); export RELIEF="$B/relief.npz"; say relief
( cd "$FILM_DIR/assets" && python3 drive.py > "$B/drive.log" && say drive && python3 env_build.py ); say land
for f in props scatter; do [ -f "$B/old/$f.pack" ] || node pipeline/lib/unsqueeze.mjs public/assets/stage/$f.pack "$B/old/$f.pack"; done
python3 pipeline/skye/move.py furniture; say furniture
( python3 pipeline/road/land.py prep && node pipeline/road/land.mjs && python3 pipeline/road/land.py finish && node pipeline/lib/squeeze.mjs "$B/road/land_raw.pack" "$STAGE_OUT/land.pack"; say land.pack ) & one=$!
( python3 pipeline/stage/make_scatter.py && STAGE_FURNITURE="$B/stage/furniture.npy" python3 pipeline/stage/make_track.py && python3 pipeline/skye/move.py props; say track ) & two=$!
wait $one; wait $two
( python3 pipeline/road/mesh.py && node pipeline/lib/squeeze.mjs "$B/road/road_raw.pack" "$STAGE_OUT/road.pack"; say road.pack ) & one=$!
( if python3 -c 'import os,runpy,sys; sys.exit(not runpy.run_path(os.environ["SKYE_ROAD"]).get("WINTER"))'; then say 'hills: those of the road without snow'; else python3 pipeline/norway/hills.py; say hills; fi ) & two=$!
python3 pipeline/norway/light.py; wait $one; wait $two; say done; ls -la "$STAGE_OUT"
