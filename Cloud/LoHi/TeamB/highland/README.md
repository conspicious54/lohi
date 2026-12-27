# Highland pedestrian bridge over I-25

The crossing has two distinct entrances. From Central Street, the walk splits around a shared arch anchor and comes together beneath a white triangular lattice. Toward Platte Street, the paired ribs spread apart and the walk divides into a straight stair and a descending loop. Both routes lead into the same promenade. The plaza, seating and red landmark are separate meshes so the coordinator can keep any existing context.

## Rebuild offline

Use Blender 4.3.2 with its bundled glTF support. From this folder choose a new output directory outside Git.

```sh
out="$(mktemp -d)/highland"
python3 -B placement.py
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$out"
blender -b -t 2 --factory-startup --python-exit-code 1 -P check.py -- "$out"
```

The checker opens `highland.blend`, clears the scene and imports `highland.glb`. Both should have **21 meshes and 52,852 triangles**. It checks finite coordinates, nonzero areas, native mesh edge continuity, placed deck corners, width at both highway crossings, arch and loop extents and per-part counts and bounds. Solid members meet or overlap at their joints. The 2 mm bounds tolerance compares exports of the same study.

Each import gets **3,399 walking samples**. Rays cast down from 2.1 m above the expected surface check the split entrance, span, stair treads, loop, passage below the stair and two paths into the plaza. The lower arc shifts toward I-25 to leave room under the stair. These samples can catch misplaced supports or blocked passages. They do not certify a continuous swept path, ramp slope, traffic clearance or in-game access.

## Public placement controls

[City and County of Denver bridge 441](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/ArcGIS/rest/services/ODC_TRANS_BRIDGE_A/FeatureServer/129/441?f=pjson), D-04-BOST-060, gives **321 × 12 ft**. Its two end-edge midpoints are 99.035 m apart in the [district frame](../../Survey/README.md#coordinate-convention). Centering the listed 97.841 m length on that line leaves 0.597 m per end. The 3.658 m width controls the straight deck. The mapped polygon flares toward Platte Street. Neither its edges nor the inventory length determine the walkable route around the loop.

| Control | Local station (m) | District X east, Y south (m) |
| --- | ---: | --- |
| Central inventory limit | −48.920 | 6.893, 212.008 |
| Placement origin | 0 | 42.184, 245.886 |
| Stair and ramp split | 31.500 | 64.909, 267.701 |
| Platte inventory limit | 48.920 | 77.476, 279.764 |
| Promenade exit sample, 3 m right of axis | 76.000 | 94.934, 300.682 |

Local X follows the crossing at 43.829° south of east. Local Y points left toward the loop. Objects already carry the rotation and translation into Blender world metres (east, north, up). GLB uses glTF Y up. The level deck ends at the split. The loop and plaza extend beyond the inventory limits. **Z = 0 at deck level** and the 3.84 m descent to the plaza are modeling assumptions.

[Denver street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) 345670 and 340844 cross the axis at −18.540 and −0.695 m. To compare the offline control points against fresh public data, use the optional commands below. The data are supplied as-is for planning. See [Denver terms](../../Survey/Source/Bridges_metadata.json). This study is unsuitable for engineering.

```sh
fetch="$PWD/../../Survey/fetch.py"
data=$(mktemp -d)
(cd "$data" && python3 -B "$fetch" Bridges Streets)
python3 -B placement.py "$data/Source"
```

## Appearance and integration

- [Construction photographs](https://denverinfill.com/2006/10/hot-dam-saturday-morning-in-denver.html) and [the view from Platte](https://denverinfill.com/2006/12/big-day-for-highland.html) inform the three chords, cross bracing, paired hangers, flared feet and central anchor. [Opening coverage](https://denverinfill.com/2006/12/denvers-highland-bridge-dedication.html) reports 320 ft in 2006. Denver's record lists 2008 as the build year. The opening photos show temporary fencing. The screen pattern, light strips, structure sizes and finishes are interpretations.
- The [bridge outline](https://www.openstreetmap.org/way/462376263), [24 steps](https://www.openstreetmap.org/way/27827515), [upper turn](https://www.openstreetmap.org/way/1491104797), [return path](https://www.openstreetmap.org/way/462376265) and [plaza](https://www.openstreetmap.org/way/719978873) inform the circulation and paving layout. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL. The curves, stairs and paving are original approximations.
- [Denver Public Art](https://denverpublicart.org/public-arts/national-velvet/) describes John McEnroe's 20 ft *National Velvet*. A simple faceted red volume on a metal block marks its scale and location. Omit the two art meshes when a finished asset exists.
- First compare the silhouette and both approaches with the current 16th Street route. Match the sidewalks and grade, check the loop against buildings and existing hardscape, and remove overlapping context. Then test freeway and under-stair clearance, guards, bike access, navigation and collision in the full project. The study includes no highway, terrain, installed assets or live game checks.
