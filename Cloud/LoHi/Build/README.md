# Independent cloud checks

Each matrix job gets its own standard Linux runner and a pinned public source revision. The eight jobs cover the bridge, Casa Bonita, Shotgun Willie's, the curved bay, Platte Street, the REI powerhouse, river routes and pedestrian traffic. The Casa check runs synthetic cases for the shared venue guard. The river job also generates the compact map and tests its local input parser. The traffic job checks the original simulation and both sets of synthetic comparisons. They read no private game assets, use no repository secrets and have no write permission. Only the check results leave the runner. A green result covers the offline study and its named checks. Unreal requires separate testing.

The workflow runs when a change to its configuration or driver is pushed to the dedicated cloud/parallel-builds branch. It does not trigger on game branches, pull requests or a timer. To test a newer reviewed revision, replace its full commit ID in the corresponding matrix entry. Keep each revision pinned to a checked version of the public source.

Run a single job on a disposable checkout using the corresponding source revision and an unused output directory.

```sh
bash Cloud/LoHi/Build/check.sh /path/to/checkout bridge /path/to/new-output
```

The driver creates its own output folder. The bridge, Casa and Shotgun jobs install the locked dependency in Bridge/Source. The Platte job uses a copy of its generator inputs. The GitHub runtime uses Debian 13, Blender 4.3, Python with NumPy, Shapely and Pillow, and a C++17 compiler for the simulation checks.


| Job | Reviewed source branch | Output checked on each runner |
| --- | --- | --- |
| bridge | main | Bridge meshes and river render |
| casa | cloud/venue-exteriors | Venue guard fixtures, entrance mesh and arrival render |
| shotgun | cloud/venue-exteriors | Exterior mesh and canopy render |
| bay | cloud/venue-exteriors | 28-segment projection, four draft views and GLB reload |
| platte | cloud/platte-street | 37 building solids and street render |
| rei | cloud/platte-street | Powerhouse renders, GLB reload and walk-axis separation |
| river | cloud/riverfront | Routes, compact atlas, local parser, proximity and bicycle checks |
| traffic | cloud/traffic | Replay and reservation comparisons |

The GitHub runners finish when each job completes. To run a new batch, review the proposed commits, update their matrix revisions on the dedicated build branch, and check the results in Actions. Updating a source branch alone does not start a deployment or change other worktrees.
