# LoHi skyline from the northwest

Wells Fargo Center's lower north vault meets a taller south vault across a vertical step. From the Avanti terrace, the top of that step appears just to the right of 1801 California. Nearer roofs screen the tower from the other two study cameras. The outline study also shows 707 17th Street from Avanti and the split crown of 1144 Fifteenth through gaps from Highland Bridge and Commons Park.

## Build the eastern skyline

Run in this directory with Blender 4.3.2. Each GLB is a single, already placed exterior with opaque materials. Choose one distance variant for each site. The build reopens all six files, compares coordinates, checks triangle areas and duplicates, and casts vertical rays across both vaults, the stepped terraces and the mechanical roof.

```sh
out="$(mktemp -d)"
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$out/east"
```

| Model | BUILDING_I | Roof OBJECTIDs in study | Ground ft | Height m | Triangles near / far |
| --- | ---: | --- | ---: | ---: | ---: |
| wells | 8034 | 2365203 | 5231 | 212.8 | 2,528 / 52 |
| fifteenth | 1318288 | 2086857–2086859 | 5213 | 183.6 | 282 / 90 |
| seventeen | 12203 | 2072876, 2072877 | 5223 | 159.1 | 1,174 / 86 |

- [Denver Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) supplies roof footprints and ground elevations. The reviewed district XY uses [City34](../../Neighborhood/Review/City34.py). All lengths are metres. Blender stores east, north, up and the standard Y-up GLBs store east, up, south. Study Z is `(GROUND_ELE − 5180) × 0.3048 + local height`. This datum is provisional. Denver data is provided as is for planning and visualization.
- The Council on Vertical Urbanism's [Wells Fargo Center](https://www.skyscrapercenter.com/building/wells-fargo-center/1401), [1144 Fifteenth](https://www.skyscrapercenter.com/building/1144-fifteenth/16984) and [707 17th Street](https://www.skyscrapercenter.com/building/707-17th-street/3412) entries provide architectural heights and exterior views. [Avanti Denver](https://avantifandb.com/denver/) shows the Pecos Street terrace. Photos informed proportions, colors and shapes only.
- [USGS 3DEP CO_DRCOG_2_2020](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CO_DRCOG_2_2020/ept.json) provides a cross-check. Convert XY from EPSG:3857 to WGS84, then district XY. Across Wells at X 2018–2074, returns rise north to south from Y 1835 to the step at about 1849.6. They drop again towards Y 1869. The two crests are about 206 and 217 m above the recorded grade. The Denver outline gives 711 ft (216.7 m). We retained the roughly 11 m difference and anchored the higher crest at the published architectural height of 212.8 m. Confirm this roughly 4 m difference in vertical references on site integration.
- 1144 Fifteenth uses opposite high corners, a central roof near 174 m and end terraces near 162 m. The outer blades overlap the central spine slightly at concealed joints. The 707 roof follows the clipped corners and raised plant enclosure. The precise shoulders, façade grids, opaque glazing and finishes are interpretations. Fine rails and piers are single-sided surface details. The studies omit signage, collision and interiors.

## Reproduce the private comparison

The public checkout contains no playable skyline. The baseline extrudes the same Denver roofs to their recorded heights. Each comparison replaces only the enumerated parts in memory. Other roofs that share a building ID, including the lower buildings near Wells, stay in place. No level or asset is edited.

Use Python 3.12 in an isolated environment. The optional fetch accesses [layer 111](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111). Keep the JSON, models, rendered views and report outside Git. A live data revision may require rechecking all IDs.

```sh
python3 -m pip install -r ../../requirements.txt trimesh==5.2.6 embreex==4.4.0.post1 mapbox-earcut==2.1.0
python3 -B survey.py "$out/denver.json"
python3 -B review.py "$out/denver.json" "$out/east-views" "$out/east"
```

For the combined review, first run the other three independent generators into their own empty folders. Supply those folders alongside the east output. The checker requires exactly one file for each model and variant.

```sh
python3 -B review.py "$out/denver.json" "$out/all-views" "$out/east" "$out/core" "$out/coors" "$out/arena" --combined --density 96
```

## Matched cameras and visibility

The [survey convention](../../Survey/README.md#coordinate-convention) has east-positive X and south-positive Y. All three eyes use a level cylindrical view from −12° to 114° south of east. At 96 pixels per degree each image is 12,096 pixels wide. Lighting, eyes, projection and external occluders are fixed. The Avanti eye is estimated at the south edge of 3200 N Pecos, building 45520. Highland uses Denver bridge 441 at its midpoint. Sampled deck and open hillside heights are about 8.8 and 6.4 m above the study datum.

| Camera | District eye X, Y, Z (m) | Visible shapes in combined review |
| --- | --- | --- |
| Avanti | 287, −223.9, 15.3 | 1801 California, a partial Wells crown, 707 17th and Republic. 1144 has a 46-pixel sliver only. |
| Highland Bridge | 42.184, 245.886, 10.45 | Republic and the upper edges of 1144 |
| Commons Park | 321, 417, 8.05 | 1144 and a narrow slice of 1801 |

Across 6,927 records, 11 zero-height outlines were skipped. The study substitutes 69 distinct roof records at seven sites. Every mesh passed the grade and top checks within 1 cm of the modeled controls. Plan intersection over union ranges from 92.61% to 99.98%. The seven plans are mutually disjoint, with no overlap over 0.1 m² per retained roof. These checks compare to the reference data used for modeling.

Both variants of Coors Field and Ball Arena have zero first-hit pixels in all three views. The uniform-height Denver proxy for the arena peeks through at Commons Park. The curved roof sits below that gap. Preserve this occlusion. The ray test is two-sided and uses solid envelopes, with walls extended below grade. It omits terrain, trees, street furniture, transparent openings and bridge structures. Pixel counts measure this particular projection and resolution.

| Seven sites together | Triangles | GLB primitives | GLB bytes |
| --- | ---: | ---: | ---: |
| Near | 16,330 | 31 | 907,296 |
| Far | 2,072 | 23 | 119,708 |

## Unreal review

Compare the active generators and loaded actors before replacing any proxies. Preserve finished meshes, reconcile local grades, and convert metres to centimetres once if required. Test the eyes against current terrain, vegetation and foreground geometry. Confirm that only one LOD renders at a time. Check popping, shimmer, backface culling, material cost, shadows, streaming, draw calls and frame time in a packaged build. The numbers above describe exported geometry only.
