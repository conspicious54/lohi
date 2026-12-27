# Headless StreetData rendering

The reader accepts project HALL files with little-endian section counts and 35-byte position, normal, UV and linear RGB vertices followed by uint32 indices. It rejects invalid lengths, non-finite attributes and bad indices. Strict mode also fails for near-zero triangle area or a face opposed to the first stored corner normal. Collision, passage and terrain tests are separate. Material slots follow the project's street convention with slot 1 luminous. The renderer ignores engine-specific UV behaviors, traffic and dynamic characters. It presents every supplied mesh section, including any collision-only overlays. Review the section mapping before using it with another asset family.

## Build the examples

Use Blender 4.3.2, Node 22 or later, Python 3.10+ with NumPy, Pillow and Shapely 2, a C++17 compiler and Git. The work was tested on Linux with Node 24. Run from the LoHiCloud directory, or from Cloud/LoHi in the portable Git branch.

```sh
npm ci --ignore-scripts --prefix Bridge/Source
python3 -B verify.py
base="$PWD"
work=$(mktemp -d)
(cd "$work" && node "$base/Bridge/Source/Generate.mjs" && node "$base/Casa/Casa.mjs")
python3 Pipeline/hall.py --strict "$work/Road.hall" "$work/Span.hall" "$work/ArrivalAligned.hall"
blender -b -t 3 --factory-startup --python-exit-code 1 -P Pipeline/render.py -- "$work/Road.hall" "$work/Span.hall" --out "$work/Bridge" --bridge --blend --glb --width 1440 --samples 18
blender -b -t 2 --factory-startup --python-exit-code 1 -P Pipeline/render.py -- "$work/ArrivalAligned.hall" --out "$work/Casa" --casa --blend --glb --width 1080 --samples 14
```

The GLB is written before adding scenery. The Blender file keeps the scenery and cameras separately. The example generators refuse to replace an existing mesh. Use a fresh output directory for each run. To render only selected cameras add `--views River,WestTrail` or `--views Arrival`. The packaged Casa detail renders used 740 px width and 10 samples. Blender on this machine lacks integrated Open Image Denoise. For the packaged PNGs, the standalone CPU RT filter ran via `oidn==0.2.1` in a separate Python environment. An example invocation follows.

```sh
python3 Pipeline/finish.py "$work/Bridge/River.png" "$work/Bridge/River-final.png"
```

## Other project meshes

Omit the scene switches to get a framed review of any compatible HALL files in district XYZ, in metres with south negated for Blender. The optional `--origin X Y Z` sets a local reference. The optional `--clip minX minY maxX maxY` retains triangles whose XY bounds overlap a district rectangle. It keeps full triangles, including overhangs. Use this to study one block from a larger source file.

```sh
blender -b --factory-startup --python-exit-code 1 -P Pipeline/render.py -- /path/to/StreetData/Commons.hall --clip 85 490 205 630 --out "$work/Block" --blend --glb
```

The source adapter implements the Three.js operations needed by the study modules. Keep it out of Tools in the live checkout. A source-only checkout still needs the input meshes or the original generators and their maps. The package does not include Unreal Engine.
