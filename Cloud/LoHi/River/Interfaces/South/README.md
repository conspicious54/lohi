# Southern riverfront transfer review

[Open the two plans and shoulder profile](Plan.svg) or [inspect all measured contacts](Report.json). This review compares the exported Fishback, Centennial and Lakewood Gulch meshes. Each study passed its own geometry checks. **The stadium pavement meets, but the shoulders need refitting and the water references overlap.** Neither pedestrian deck is present in these three exports.

## Stadium seam

The Fishback and Gulch cuts share the same four encoded vertices, with no plan gap or pavement overlap. The shared edge measures 3.048007 m and is centred at district (−634.361, 1916.090). Both files use local Z zero there. Their source datums differ by 1.345 mm. Gulch also contributes six end triangles from the seam down to local Z −0.160 m. Keep the exposed end cap out of the joined collision surface.

The ground seam is a separate issue. Compare both shoulder profiles before joining terrain. At 1.8 m inland from the centre the Gulch side sits 53 mm lower. At 15 m inland it sits 319 mm higher. At 3.5 m toward the river it sits 578 mm higher. The two projected ground meshes share only 0.001892 m², with up to 752 mm of vertical disagreement in that sliver. The larger offsets apply to the default Gulch shoulder model. Recheck with any replacement terrain. Each diagnostic sample sits 20 mm from the cut plane in its own study.

## Crossings to keep open

| Missing deck | Axis without exported walk | Of that, beyond deck outline | Nearest pavement to outline, west / east | East minus west elevation |
|---|---:|---:|---:|---:|
| 276 · Confluence | 63.882 m | 4.447 m | 2.211 / 0.617 m | +0.477 m |
| 707 · Stadium | 44.844 m | 2.763 m | 2.234 / 0.420 m | −0.713 m |

The reference axes are 6524 and the omitted end of 3544f. Pavement extends a short distance across the branch mouth, so the unsupported lengths differ from full line lengths. The inventory outline alone does not span the approaches. Design and test the transitions separately. The elevation differences compare pavement centres at the intended junctions using Fishback as the west reference at 707. They do not prescribe deck grades. No other study's rails or low plant triangles project onto these walks, and none of the six prop sets touches a 3.048 m wide test strip along either missing crossing. Tree instances, loaded foliage, overhead collision, navigation and the game camera are outside this check.

## Contact coordinates

District X increases east and Y south. All values are metres. HALL positions are stored in centimetres. Heights use the study offsets added back to local Z. These are fitted model heights in the source terrain frame.

| Transfer | Centre XY | Local Z | Adjusted Z | Width 4 m inward |
|---|---:|---:|---:|---:|
| 276 west | −4.921, 647.668 | −2.228 | 1581.393 | 3.659 |
| 276 east | 39.690, 695.916 | 1.870 | 1581.870 | 3.047 |
| Stadium, Fishback | −634.361, 1916.090 | 0 | 1583.621 | 3.048 |
| Stadium, Gulch | −634.361, 1916.090 | 0 | 1583.620 | 3.048 |
| 707 east | −589.795, 1928.841 | 2.908 | 1582.908 | 3.048 |
| South clip 5714a | −770.690, 2469.078 | −1.610 | 1582.010 | 3.048 |
| South clip 5713 | −1053.002, 2469.078 | −0.254 | 1583.366 | 3.048 |

At 276 both centres equal the Central line endpoints. The four exported edge tips lie within 0.63 mm of the perpendicular ends derived from the Central widths and tangents. The Central extract supplies no Z. At the southern survey boundary, the horizontal cut spans only 1.526 m on 5714a and 1.917 m on 5713. Each end also has an oblique edge. Reconstruct full-width continuation sections before extending the paths. The clip gives no evidence of a physical bottleneck.

## Duplicate water

Use one fitted water layer per reach and exclude all display water from collision. The Fishback reference and Centennial channel coincide over 10,535.225 m². Fishback minus Centennial ranges from −1.921 m to +0.254 m, with the largest difference near (24.248, 693.425). The Fishback and Gulch water layers coincide over 158.907 m². Fishback lies 79–108 mm lower there. Avoid stacking these display layers. The data report includes the much smaller water-to-ground projection slivers.

## Reproduce

Use the three matching study versions and their private rebuild instructions in separate directories. The reviewed Fishback and Centennial USGS terrain files matched their documented checksums. The archived district and South inputs also reproduced the Gulch extract. Run the default Gulch build without its optional terrain raster. Keep all HALL outputs private. The comparison uses NumPy 2 and Shapely 2.1+ with Python assertions enabled. It performs no downloads.

Run from the River/Interfaces/South directory. Place the three resulting directories under one working folder named here as `review`. Its subdirectories must be named `West`, `East` and `Gulch`. Choose a fresh results folder.

```sh
python3 -B compare.py /path/to/review ../../South/South.json ../../Central/Central.json /path/to/results
```

The script reads triangle positions directly from the HALL files. It takes upward faces for surface tests, identifies the Centennial channel by its distinct exported tint, and intersects triangles in plan. A vertical difference between two planes reaches its extremes at vertices of their intersection. The report evaluates those vertices, and integrates signed differences with area-weighted centroid values. Labels W, E and G denote Fishback, Centennial and Gulch. The recorded datums are 1583.621344882, 1580 and 1583.62 m. Update the Fishback value if the 3DEP source changes. These results describe the archived outputs and carry no in-game verification.
