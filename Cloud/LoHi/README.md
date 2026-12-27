# LoHiAvanti • Cloud review

These are separate development studies for the Unreal 5.9 project. None has been merged into the active game. The Git version is for review under Cloud/LoHi. The full review archive includes renders, Blender files, GLBs and the Denver data snapshots.

| Work | Start here | Decision for integration |
|---|---|---|
| Riverfront | [Commons Park to the north bend](River/README.md) | Compare the mapped walks, 19th Street replay and north reach with live terrain before integration. |
| 15th Street bridge | [Geometry and alignment](Bridge/README.md) | Preserve the extra approach spans over the two displaced game trails. Compare the latest StreetData against the recovered profile. |
| West 34th | [Four-address infill](Neighborhood/README.md) | Check the 2214 and 2220 boundary, trees and current terrain before replacing the generic shell. |
| Casa Bonita | [Entrance study and patch](Casa/README.md) | Check the current letter emitter. The patch fixes eight backward-facing triangles in the recorded version. |
| South Platte | [Map sources and limits](Survey/README.md) | Use the 1,769 screened tree records for comparison with local ground, paths and buildings. The historic inventory does not determine safe spawn points. |
| Umatilla | [Replay and candidate](Traffic/README.md) | Compare the two walkers with actual free-stop traces and no-save engine runs before adopting the selector. |
| Cloud handoff | [Mac integration guide](GitHub/MAC-HANDOFF.md) · [Local source scan](GitHub/STAGING.md) | Use [conspicious54/lohi](https://github.com/conspicious54/lohi) for reviewed cloud source. Keep the full Unreal project separate. |

## What ran in the cloud

The Blender and geometry work used generator code and sampled positions recovered from the project’s recorded development work, plus the public datasets listed in each study. The workspace did not initially contain a full Unreal checkout. No editor, packaged executable, game session, or user save was used. The model review covers 117,613 triangles across three GLBs. All three Blender scenes and all three GLBs reopened in Blender. See Models.json in the full package.

## Run the checks

From this folder, install NumPy, Pillow and Shapely 2 in a local Python environment. The tests also need Node.js, npm, Git, a C++17 compiler and a filesystem supporting symbolic links. The cloud ran them on Linux. Use a clean working directory for any extra outputs.

```sh
npm ci --prefix Bridge/Source --ignore-scripts
python3 -B verify.py
```

The check runs independent bakes, validates native files and the Casa patch, probes the exterior steps and runs the traffic and staging tests. It also verifies the survey when its source snapshot is present. The lightweight Git version omits large renders, geographic caches and binaries. Use the [pipeline instructions](Pipeline/README.md) for fresh renders. The full archive includes the offline atlas, ground masks and rendered views. No installation into the game is automatic.
