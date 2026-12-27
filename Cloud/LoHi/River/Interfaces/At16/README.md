# 16th Street bridge and both lower trails

This review joins the bridge, nine historical tree sites, mapped shoreline, walking routes and an inferred terrain fit in a single removable model. Open the [model results](Results.json) for the individual checks. The west underpass is the first place to measure in the game.

## Headroom across the full pavement width

| Underpass | Minimum in model | At local s, t | After a 50 mm path rise |
| --- | ---: | ---: | ---: |
| West, 2869 | 2.512 m | 14.250, −1.900 | 2.462 m |
| East, 226 | 2.991 m | 61.668, +1.900 | 2.941 m |

The underside of the pan controls both minima. The 2.50 m comparison level is a sensitivity reference only. The west margin is just 12 mm. An alternate grade can easily consume it. The [full-width check](clearance.py) clips the bridge triangles against each pavement triangle over an 18 m band along each lower route. It retains vertical faces. Its minima fall below the initial five-lane sample estimates of 2.517 and 2.997 m.

Verify the underside, finished trail and actual collision shapes in the same vertical frame. Sweep the player, bicycle and camera both ways. Preserve the bridge’s backing in the 6 mm board joints. It lies 50 mm below the deck. The exported GLB has no gameplay collision.

## What is measured and what is inferred

- The [pinned inputs](../README.md) retain the provenance for Denver bridge 503, trails 2869, 2870, 1626, 225, 226 and the connecting lines. The timber span follows the inventory length of 242 ft. Path 2870 turns back from the west trail. The approaches are cut to the actual landing mouths. Replacing those cuts with perpendicular trail caps can leave triangular gaps.
- Blender uses metres along the span southeast (s), toward the northeast (t) and up. District east and south are x = 190.4234 + s cos θ + t sin θ and y = 396.2204 + s sin θ − t cos θ at θ = 45.138°. The origin is on the plan axis at the northwest deck end. Z zero is the assumed water level. The GLB uses the standard glTF Y-up conversion.
- The one-metre USGS 3DEP bare-earth crop is bilinearly sampled onto a quarter-metre mesh. This interpolation adds no survey detail. Median heights at the two outer landing sections are 1579.941 and 1579.907 m. Their mean gives a provisional flat deck 5.778 m above the midstream proxy. Actual deck height, camber and water stage are unknown.
- Raw ground at the west and east crossing axes is 0.059 and 1.281 m above the underpass estimates. To limit bridge artifacts, the fit joins smoothed trail samples 6 m to either side. The alternative offsets in the results show how sensitive the gaps are to a uniform height change. They are not recommended grade corrections.
- The USGS shoreline reaches the bridge axis at stations 16.758 and 50.323 m. The bank slope and tapered relief are illustrative. The water check samples a 3 m centre strip between stations 29 and 40 at 0.125 m intervals. All 2,225 rays have 2 m of overhead space. The first blocked lateral samples by the piers are 2.125 m from centre. **Depth, current, swim volume and pier collision are unknown.** The submerged ground is a display surface.
- The nine tree origins use the full Commons canopy. The optional Planting mesh adds 41 willow groups, 151 grass clumps and 49 reed clusters. Their locations are design choices. Their projected bounds keep over 1 m from pavement. No new stone sites were invented for this crop.
- [Terrain readback](surface.py) tests every positive-area overlap between the pavement and ground triangles. The first independent check found 16 intrusions on the 2870 loop. Matching the terrain diagonals and protecting adjacent switchback grades removed them. The nominal 40 mm lift separates display skins. Treat it as a drawing convention during integration.
- The two matched views compare the fitted base and the same crop with bridge and riparian plants. The base already has the revised ground, trails and nine trees. Neither view represents the state of a running game. The remaining cameras show the two lower trail approaches and the walk from Commons.

## Rebuild

Use Python 3.11 or newer with NumPy 2, Shapely 2.1+ and pyproj, then Blender 4.3.2 with the glTF add-on. Start in this directory. Set DEM, KIT, BRIDGE and TREES to the files in the [input table](../README.md). Use a fresh output directory. The camera pass uses CPU Cycles and can take several minutes.

```sh
python3 -B -m unittest -v
python3 -B fit.py "$DEM" "$KIT" study
blender -b -t 3 --factory-startup --disable-autoexec --python-exit-code 1 -P scene.py -- study "$BRIDGE" "$TREES"
python3 -B surface.py study/Crossing16.glb --central ../../Central/Central.json
python3 -B clearance.py study/Crossing16.glb --fit study/fit.json
blender -b -t 3 --factory-startup --disable-autoexec --python-exit-code 1 -P views.py -- study
```

The optional [CPU denoiser](../../../Pipeline/finish.py) takes a raw render and a separate output filename. Use the same settings for each image in a comparison. Keep intermediate grids, exports and render files outside the repository.
