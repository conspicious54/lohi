# South Platte riverfront

Use these studies alongside the [Denver survey](../Survey/README.md). The game has moved some trails and bridges to accommodate its road and terrain layout. Use survey coordinates for comparison and game coordinates for replays. These checks ran outside Unreal.

| Reach | Result | Next engine test |
| --- | --- | --- |
| [Commons Park](Commons/README.md) | 25 mapped walks across 1.71 km, 271 inventory trees and five test routes. | Compare existing trees and path edges, then fit the heights and walk both ways. |
| [Path 421](Spur421/README.md) | The flared end stays 2.63 m from 233 in the model. The single-path HALL bake has 776 triangles. | Keep the turnaround separate. Check the join to 420 and 422. |
| [19th Street](Ramp19/README.md) | The 90° restart can put the back wheel outside the lane in a 2D model. Shifting the pilot aim within the corner passed 50,616 modeled starts. | Compare original and shifted aims in both directions with saving disabled. Keep lane and collision thresholds unchanged. |
| [Cuernavaca and the north bend](North/README.md) | Six reference routes with 2,008 horizontal targets. The bridge and the path beneath it remain separate. | Check the two real transfers. Keep both proposed Rockmont crossings disabled until road and visibility checks pass. |

Run the local checks from this directory with Python, NumPy, Shapely 2.1+ and a C++17 compiler. The [Commons instructions](Commons/README.md) describe the separate Blender rebuild.

```sh
python3 -B check_river.py
```
