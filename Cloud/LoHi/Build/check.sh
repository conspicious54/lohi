#!/usr/bin/env bash
# Run a single isolated check against a clean public checkout in the first argument.
set -euo pipefail
root=$(cd "$1/Cloud/LoHi" && pwd)
job=$2
mkdir "$3"
out=$(cd "$3" && pwd)
cd "$out"
export PYTHONDONTWRITEBYTECODE=1
render() {
  blender -b -t 2 --factory-startup --python-exit-code 1 -P "$@" > "$out/blender.log" || { tail -40 "$out/blender.log"; return 1; }
}
case "$job" in
  bridge|casa|shotgun)
    export npm_config_cache="$out/npm-cache"
    npm ci --ignore-scripts --no-audit --no-fund --prefix "$root/Bridge/Source"
    if [[ $job == bridge ]]; then
      node "$root/Bridge/Source/Generate.mjs"
      python3 "$root/Pipeline/hall.py" --strict Road.hall Span.hall
      render "$root/Pipeline/render.py" -- Road.hall Span.hall --out "$out/view" --bridge --glb --views River --width 960 --samples 8
      test -s view/River.png && test -s view/StreetData.glb || exit 1
    elif [[ $job == casa ]]; then
      python3 "$root/Shotgun/Guard/test_guard.py"
      node "$root/Casa/Casa.mjs"
      python3 "$root/Pipeline/hall.py" --strict ArrivalAligned.hall
      render "$root/Pipeline/render.py" -- ArrivalAligned.hall --out "$out/view" --casa --glb --views Arrival --width 800 --samples 8
      test -s view/Arrival.png && test -s view/StreetData.glb || exit 1
    else
      node "$root/Shotgun/bake.mjs" geometry
      python3 "$root/Pipeline/hall.py" --strict geometry/*.hall
      cp -R "$root/Shotgun" view
      node view/test.mjs > view/study.json
      render "$out/view/render.py"
      test -s view/Exterior.png
    fi
    ;;
  bay)
    cp -R "$root/Shotgun/Bay" view
    cd view
    node prepare.mjs "$root/Shotgun"
    python3 audit.py "$root/Shotgun"
    render "$PWD/render.py" -- --draft
    for image in CornerBefore CornerAfter CurveBefore CurveAfter; do test -s "$image.png"; done
    render "$PWD/reload.py"
    python3 "$root/Pipeline/hall.py" --strict SouthBay.hall
    ;;
  rei)
    cp -R "$root/Platte" view
    cd view
    python3 build.py
    cd Powerhouse
    render "$PWD/make.py"
    for image in HallBefore HallAfter PortalBefore PortalAfter; do test -s "$image.png"; done
    render "$PWD/check.py"
    python3 clearance.py
    ;;
  platte)
    cp -R "$root/Platte" view
    cd view
    python3 build.py
    render "$PWD/render.py"
    test -s Platte.glb
    test -s Powerhouse.png
    render "$PWD/check_export.py"
    grep -F 'PASS 37 solids' "$out/blender.log"
    ;;
  river)
    python3 "$root/River/check_river.py"
    node "$root/River/Atlas/test_intake.js"
    node "$root/River/Atlas/test_compare.js"
    python3 "$root/River/Atlas/build.py" --out Trails.html
    test -s Trails.html
    ;;
  traffic)
    python3 "$root/Traffic/test_replay.py"
    python3 "$root/Traffic/test_policy.py"
    python3 "$root/Traffic/compare_reservations.py"
    python3 "$root/Traffic/Study/verify.py"
    python3 "$root/Traffic/Study/sweep.py"
    ;;
  *) exit 2 ;;
esac
echo "PASS $job"
