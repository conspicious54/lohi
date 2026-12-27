# South Platte banks · 15th to 19th

[View the reach](Plan.svg) and [read the measured seams](Checks.json). The water surface follows the archived USGS polygon. Bank widths, relief, rock shapes, colours and individual rock placements are proposals. No terrain elevations, stream stage, depth or clearance were measured. No game assets changed.

The GLB contains five separate meshes. The water and both banks are open surface meshes for terrain fitting. Two optional riprap groups can be hidden or removed independently. Bridges, paths, trees and collision volumes are excluded.

## Handoff

District X increases east, Y south. The origin is latitude 39.76018°, longitude −105.0093008°. Coordinates are metres. Blender imports the GLB at **(U, −V, Z)** with Z up. Use the following transform to recover district coordinates.

```text
X = 0.402 + (U + V) / sqrt(2)
Y = 205.975 + (V - U) / sqrt(2)
```

The reach occupies **585.200 m along U**. Clip adjoining water and banks at these exact U planes. At each cut, join the shoreline endpoints before fitting heights. Order in the table runs from west to east.

| Cut | U | Water V interval | West district XY | East district XY | Bank span along V |
|---|---:|---:|---|---|---|
| 15th Street, structure 399 | −146.850 | 315.685–341.155 | 119.786, 533.037 | 137.796, 551.046 | West 0 m, east 8 m |
| 19th pedestrian crossing, structure 393 | 438.350 | 185.980–219.335 | 441.870, 27.523 | 465.455, 51.108 | West 8 m, east 0 m |

The 15th plane follows the project deck axis. The 19th plane crosses the pedestrian deck upstream of road structure 394. These are modeling boundaries. The two zero-width ends reserve existing paths.

## Fit and review

- **Water.** The model retains all source shoreline bends and adds intermediate sections at most 0.9 m apart along U. The 664 sections span 24.737–44.895 m along V. The projected area is 21,304.149 m². Surface Z is zero throughout. Colour variation illustrates the edges and implies no depth.
- **Banks.** The west and east surfaces cover 2,460.320 m² and 4,389.992 m² in plan. Each extends up to 8 m in V. The illustrative bank profile rises as `1.52 × (1 − exp(−d / 3.9))` metres with a small irregular relief term. Here d is the outward offset along V. The exported terrain reaches about 1.47 m above relative water. Match both surfaces and the rock groups to the actual game elevations together.
- **Path reservations.** Ground paths reserve half their recorded width plus a provisional 0.25 m each side. Bank width tapers to zero where necessary. Paths 1626 and 2872 cross the water on bridge alignments and are excluded from those ground reservations. Check their decks, approaches and underpasses at game heights. No in-game collision or accessible-width check has run.
- **Unresolved overlaps.** The water polygon intersects 57.884 m of path 2869 and 6.468 m of 2868 near 15th Street. At the other end it intersects 10.596 m of 424, 0.751 m of 426 and 0.638 m of 2871. Compare the current walls and landings before adjusting either layer. The mapped water remains intact.
- **Stones.** Denver recorded boulders and riprap in areas 1225 and 1226. The model places 146 and 664 illustrative stones respectively within those areas and the available bank surfaces. It excludes a 1.5 m buffer around all three bridge outlines, including the 16th Street crossing. Some buried stone bases extend below relative water elevation while remaining outside the water footprint.

## Reproduce offline

Use Python 3.10+, Shapely 2.1+ and Blender 4.3.2. Run from the Banks directory with the adjacent Central study available. Choose a fresh review directory.

```sh
python3 -B check.py ../Central/Central.json
python3 -B build.py ../Central/Central.json review
python3 -B plan.py ../Central/Central.json review/Plan.svg
blender -b --factory-startup -t 4 --python-exit-code 1 -P export.py -- review --render
blender -b --factory-startup -t 2 --python-exit-code 1 -P check_export.py -- review
```

The first check compares the three structures and shared path positions with the Central study. It also checks the projected bank and water areas, path reservations, rock bounds and inspection plan. Reopening Banks.glb in Blender verified **66,972 triangles**, five meshes, retained vertex colours, surface orientation, projected areas and shoreline coordinates. Riprap.png shows the illustrative east bank near U 313.

[Reference.json](Reference.json) contains only the required projected survey geometry. To reproduce the extraction, run `python3 -B extract.py /path/to/Survey/DistrictXY.json refreshed.json`. Compare with the archived survey via `python3 -B check.py ../Central/Central.json --district /path/to/Survey/DistrictXY.json`.

Sources include [USGS hydrography](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7) object 7153282, Denver [land cover](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd), [trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) and [bridge inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) from the 27 December 2026 archive. Historical records may differ from current site conditions.
