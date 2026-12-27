#!/usr/bin/env bash
# Every job has a fresh public checkout plus an optional pinned reference.
set -euo pipefail
src=$(cd "$1/Cloud/LoHi" && pwd)
ref=$(cd "$2/Cloud/LoHi" && pwd)
part=$3
mkdir "$4"
cd "$4"
out="$PWD"
export PYTHONDONTWRITEBYTECODE=1
corridor="$ref/Platte/Corridor.json"
blender_job(){
  blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P "$@" > "$out/job.log" || { tail -40 "$out/job.log"; return 1; }
}
case "$part" in
  fishback|centennial|cuernavaca|gulch)
    python3 "$src/RiverSections/sections.py" "$ref/River" "$part" walk
    python3 "$src/RiverSections/check.py" "$ref/River" walk
    ;;
  sidewalks)
    python3 "$src/Sidewalks/study.py" "$corridor" --out plans
    python3 "$src/Sidewalks/check.py" "$corridor" plans
    for file in Review.json Sidewalks.html Stations.csv; do cmp "plans/$file" "$src/Sidewalks/$file"; done
    ;;
  north)
    block="$src/PlatteNorth"
    python3 "$block/check.py" "$corridor"
    python3 "$block/build.py" "$corridor" review
    blender_job "$block/export.py" -- review --render
    test -s review/LittleRaven.png
    blender_job "$block/check_export.py" -- review
    test -s review/PlatteNorth.glb
    ;;
  west34)
    block="$src/Neighborhood/North34"
    python3 "$block/verify.py"
    blender_job "$block/build.py" -- "$out/review" --render --draft
    test -s review/North34.png
    python3 "$block/verify.py" --glb review/North34.glb
    ;;
  evening)
    export npm_config_cache="$out/npm-cache"
    npm ci --ignore-scripts --no-audit --no-fund --prefix "$src/Bridge/Source"
    node "$src/Casa/Casa.mjs"
    cp "$src/Casa/Lighting/"*.py .
    blender_job "$src/Pipeline/render.py" -- "$out/ArrivalAligned.hall" --out "$out/base" --casa --blend --width 1080 --samples 14 --views none
    cp base/Review.blend Day.blend
    blender -b --factory-startup -t 2 --disable-autoexec Day.blend --python-exit-code 1 -P lighting.py > lighting.log || { tail -40 lighting.log; exit 1; }
    blender_job "$out/verify.py"
    python3 measure.py
    ;;
  *) exit 2 ;;
esac
echo "PASS $part"
