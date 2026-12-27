# South Platte riverfront

Use these studies alongside the [Denver survey](../Survey/README.md). The game has moved some trails and bridges to accommodate its road and terrain layout. Use survey coordinates for comparison and game coordinates for replays. These checks ran outside Unreal.

| Reach | Result | Next engine test |
| --- | --- | --- |
| [Stadium and south banks](South/README.md) | A 3,143.502 m loop closes over the stadium and Confluence bridges. The southbound routes cover 2.12 km and 2.17 km. | Check the landings in both directions and measure clearances under Speer, I-25 and Colfax. |
| [Confluence to Cuernavaca](Central/README.md) | A 1,245.258 m east-bank route connects bridge 276 to North path 4333 via 15th and 19th. | Check the west bank offsets and the 9.366 m gap between the mapped 19th Street ramp and bridge paths. |
| [Commons Park](Commons/README.md) | 25 mapped walks across 1.71 km, 271 inventory trees and five test routes. | Compare existing trees and path edges, then fit the heights and walk both ways. |
| [Path 421](Spur421/README.md) | The flared end stays 2.63 m from 233 in the model. The single-path HALL bake has 776 triangles. | Keep the turnaround separate. Check the join to 420 and 422. |
| [19th Street](Ramp19/README.md) | The 90° restart can put the back wheel outside the lane in a 2D model. Shifting the pilot aim within the corner passed 50,616 modeled starts. | Compare original and shifted aims in both directions with saving disabled. Keep lane and collision thresholds unchanged. |
| [Cuernavaca and the north bend](North/README.md) | Six reference routes with 2,008 horizontal targets. The bridge and the path beneath it remain separate. | Check the two real transfers. Keep both proposed Rockmont crossings disabled until road and visibility checks pass. |

Run the local checks from this directory with Python, NumPy, Shapely 2.1+ and a C++17 compiler. The [Commons instructions](Commons/README.md) describe the separate Blender rebuild.

```sh
python3 -B check_river.py
```

The South, Central and North checks cover 22 routes with 10,771 horizontal targets. Routes can share trail sections. All four Central endpoints match the adjacent studies. The six review gaps in South and Central remain disabled. Survey coordinates alone cannot establish grade, rider clearance or collision behavior.

The compact files are enough to run these tests offline. To compare South and Central with the original survey, point the checker at the full archive directory containing `DistrictXY.json`. It also detects this file automatically in `../Survey`.

```sh
python3 -B check_river.py --survey /path/to/Survey
```

Both extracts rebuilt in a temporary directory and matched their checked copies byte for byte using the archived 27 December 2026 survey. A newer snapshot may differ.

The [offline route atlas](Atlas/README.md) puts 27 survey routes and seven field checks on one map. It can compare local route geometry in memory without sending the file anywhere.
