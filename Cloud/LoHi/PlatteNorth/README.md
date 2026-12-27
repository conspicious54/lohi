# Beyond Platte Street

[Open the numbered inspection plan](Plan.svg) and match each solid to its Denver building ID, component ID, height and area. The 24 orange outlines add **38,212.86 m²** in plan, including the buildings around Little Raven and the far end of Rockmont Drive. Two courtyard openings remain clear. The tallest component is #8, Denver building 41560 at 48.16 m. Small structures are retained as mapped and need individual identification.

Platte Street ends at district XY **(444.531, −28.536)**, or Commons UV **(479.8709, 148.2223)**. Rockmont Drive continues 433.281 m from this point across five connected city street records. The study also covers the 19th and 20th Street approaches to Little Raven. These measurements describe mapped axes. No travel permissions or at-grade connections are inferred.

## Check the bridge levels first

Both 20th Street lines end on Rockmont in plan inside bridge outline 360. The city identifies this structure as 20th over Platte Street. **Keep the levels separate.** Rockmont overlaps its outline for 34.363 m. Check actual ramp connections, deck heights and the riding route beneath it before making changes in Unreal.

| River crossing | Structure | Axis within outline | Listed length |
|---|---:|---:|---:|
| 19th Street | 394 | 71.438 m | 62.728 m |
| 20th Street eastbound | 148 | 82.109 m | 83.271 m |
| 20th Street westbound | 247 | 82.670 m | 83.271 m |

The 19th Street measurements differ by 8.71 m. Confirm the abutments before locating a deck or terrain cut. Structure 394 is distinct from the pedestrian crossing in the separate 19th Street ramp study. The snapshot retains the long HOV structure 808 as context. It is omitted from the inspection graphic and render.

## What the model contains

Each GLB mesh name records the building ID followed by its outline ID. Geometry uses the same Commons frame as the Platte study. In Blender, X is U, Y is −V and Z is up in metres. All bases share a flat Z of zero. Inventory heights were converted from feet. The recorded ground elevations remain in the snapshot for later terrain review. Actual grade, façades, roof shapes, openings, access and game clearance remain unverified.

The selection keeps full positive-height outlines within 110 m of the chosen street axes after excluding all base building IDs. This is a study boundary. Tests also reject duplicate component IDs or footprint overlap with the original 37 components. Three new pairs share edges or points without sharing any area. Ground, water, roads, bridge outlines and trail bands appear only in the illustrative render and plan. Road and path bands in the render use graphic widths of 8 m and 1.7 m. The GLB includes only the additional building solids.

## Reproduce offline

Use Python 3.10+, Shapely 2.1+ and Blender 4.3.2. The only external input is the original Platte study's Corridor.json. Choose a new output directory. All generated art stays separate from these sources.

```sh
python3 -B check.py /path/to/Platte/Corridor.json
python3 -B build.py /path/to/Platte/Corridor.json review
python3 -B plan.py /path/to/Platte/Corridor.json review
blender -b --factory-startup -t 4 --python-exit-code 1 -P export.py -- review --render
blender -b --factory-startup -t 2 --python-exit-code 1 -P check_export.py -- review
```

The export checks manifold edges, orientation and volume. Reopening PlatteNorth.glb in Blender verified 24 solids, 5,268 triangles, every ring vertex, base and roof areas, heights and IDs. LittleRaven.png shows the river approaches. The plan covers the full study.

## Public records

[Snapshot.json](Snapshot.json) retains the query URLs and selected geometry from 27 December 2026. Sources include Denver [building outlines](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [streets](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1), [bridges](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915), [park trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) and [USGS hydrography](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). The snapshot uses the project's local east and south metre approximation. The water polygon is clipped to the study area. The 40 nearby trail records and five structure records are reference layers for comparison.

To inspect later public records, run `python3 -B fetch.py /path/to/Platte/Corridor.json candidate.json` separately with network access. Compare any changes before rebuilding with `--snapshot candidate.json`. Street IDs and expected joins are specific to the archived study.
