# Ball Arena exterior

The silhouette pairs a low silver roof with a dark eave and an oxide-red upper wall. The stepped service wing faces LoHi. The nearer variant adds the projecting entrance, curtain-wall fins, ribbon windows and a curved row of pale piers. Both are original exterior studies with opaque materials and no lettering, textures, interiors or collision.

## Build and check

Run from this folder with Blender 4.3.2. Keep the output directory private and outside the checkout.

```sh
out="$(mktemp -d)"
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$out"
```

The generator requires an empty directory. It checks the mesh, exports each variant, imports the GLB again and checks triangle count, duplicate and degenerate triangles, bounds, ridge centre and height. Two independent builds matched byte for byte in Blender 4.3.2.

| Output | Triangles | Opaque material slots | Projected footprint IoU |
| --- | ---: | ---: | ---: |
| `arena_near.glb` | 2,608 | 6 | 97.2% |
| `arena_far.glb` | 576 | 4 | 95.5% |

The separate survey check measured intersection over union (IoU) between the union of projected GLB triangles and the union of all 22 Denver outline parts. The outline includes the low connected annex. Small bays, parapets and roof equipment are simplified.

## Placement and references

- [Denver Building Outlines, layer 111](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111) gives `BUILDING_I=16099`, snapshot `OBJECTID` 2126213–2126234. The primary roof (2126234) rises 137 ft (41.7576 m) above the 5,186 ft ground record. The service wing rises 115 ft with 128 and 130 ft projections.
- The [district projection](../../Neighborhood/Review/City34.py) places the centre of the oriented roof bounds at 147.849 m east, 1281.161 m south. The short axis points 71.6° south of east. The curved roof is offset 2.8 m along the west-southwest axis to exclude a projecting bay from the main arc.
- [USGS 3DEP, CO_DRCOG_2_2020](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CO_DRCOG_2_2020/ept.json) shows a roughly 36 m level ridge with a shallow fall to the eave, about 32.65 m above grade. The highest return in the arena sample was 41.64 m above the Denver ground record. The model retains the city's 137 ft nominal peak. [USGS imagery](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer) provided a plan check.
- Public views of the [roof in profile](https://commons.wikimedia.org/wiki/File:Pepsi_Center_2006.jpg), [entry](https://commons.wikimedia.org/wiki/File:Ball_Arena_exterior_2022.jpg) and [curved facade](https://commons.wikimedia.org/wiki/File:Democratic_National_Convention_site_2008.jpg) informed the colours and proportions. The [venue overview](https://www.ballarena.com/arena-information/about-ball-arena/) identifies the five-level building. No reference imagery or GIS downloads are included.

Placement is baked once in metres. Blender uses (east, north, up) and the exported Y-up GLB uses (east, up, south). Study Z is relative to 5,180 ft, so the ground and peak are 1.8288 and 43.5864 m. Match terrain and the game's vertical datum before integration.

## Visibility and Unreal review

The arena lies in the panorama sector from all three viewpoints. In the Denver outline study, other roofs obstructed sightlines to all sampled far-mesh edges. Each edge was sampled at 12 evenly spaced points including its ends, giving 8,954 distinct samples after rounding coordinates to five decimal places in metres. The test ignored intersections within 2 m of the eye. For each ray it measured the largest vertical excess of an intervening roof above the ray at the outline entry, then took the smallest such margin across all samples. This result depends on the surveyed context and estimated camera elevations.

| View | District eye in m (east, south, study Z) | Range to roof centre | Closest sampled vertical obstruction |
| --- | --- | ---: | ---: |
| Avanti | 287, −223.9, 15.3 | 1,511 m | 2.88 m |
| Highland Bridge | 42.184, 245.886, 10.45 | 1,041 m | 14.75 m |
| Commons Park | 321, 417, 8.05 | 881 m | 0.87 m |

Check the actual game cameras, terrain, trees and foreground meshes in Unreal, especially at Commons Park. Keep the surveyed height even when the arena disappears. Compare existing arena geometry before substituting any matching placeholders. Preserve unrelated actors and show only one variant at once. Start with the far variant at these distances. Check axis conversion, metre-to-centimetre scaling, material slots, LOD transitions, streaming and occlusion in the editor and a packaged build. This source makes no changes to a game or level.
