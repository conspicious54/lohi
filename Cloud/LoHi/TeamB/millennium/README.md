# Millennium Bridge over the rail corridor

This 16th Street crossing widens toward the park. On the city side a tapered white mast leans away from the pedestrian axis. Twenty stays fan out across the plaza and five backstays land along a curved berm. The exposed edge tubes, raised screens, stepped approaches, secondary downtown stair, glazed lift towers and timber links are all generated in Blender. The meshes use solid colours and procedural geometry only.

## Build and check

Run from this directory with Blender 4.3.2. Both commands work offline. Use a fresh output directory outside Git. The builder refuses to overwrite either export.

```sh
out=$(mktemp -d)
blender -b -t 2 --factory-startup --python-exit-code 1 -P millennium.py -- "$out"
blender -b -t 2 --factory-startup --python-exit-code 1 -P check.py -- "$out"
```

The checker opens `Millennium.blend`, then starts with an empty scene and imports `Millennium.glb`. It checks finite coordinates, nondegenerate triangles, component bounds, areas and triangle counts, mast tip, stay counts and diameters, outer beam positions, rail crossings, two walking lanes, every main stair level, three points on the side stair and both boardwalks. The GLB uses the standard Y-up conversion and embeds its geometry. The review build has **13 meshes and 27,936 triangles** in each format.

## Placement

Follow the [survey transform](../../Survey/README.md#coordinate-convention). Each object has local axes `(V − 625, U, Z)` in metres. Positive local X goes southeast toward downtown. Positive local Y goes northeast toward 17th Street. The objects already carry the −45° turn and translation to Blender world `(district X, −district Y, Z)`. Their shared origin is district (442.344, 647.917) m. Preserve these transforms when comparing to the district. Z = 0 represents an assumed flat plaza at both stair feet. No elevation survey is included.

| Route control | District X east (m) | District Y south (m) | Local Z (m) |
| --- | ---: | ---: | ---: |
| Park stair foot | 419.716 | 615.390 | 0 |
| Park top landing | 434.566 | 630.239 | 7.62 |
| Downtown top landing | 467.092 | 662.766 | 7.62 |
| Downtown stair foot | 481.942 | 677.615 | 0 |

The City and County of Denver [Bridges and Retaining Walls layer 129](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) has an **unnamed** polygon at this crossing, OBJECTID 849. Its identification is inferred from location, the parkward flare and the tracks below. Four outer beam endpoints fit four corner coordinates to within 0.06 m after rounding. This measures the fit to that polygon only. We approximate the intermediate edges by straight lines. At Commons U = 7 m the mapped outline spans about 44 m. We assume the published 130 ft describes the opening and set the inner abutment faces 39.624 m apart there. The inset concrete surface measures about 29.5 m along the park end and 19.8 m along the city end.

The checker independently projects nearby WGS84 line segments from Denver [Railroads layer 141](https://www.arcgis.com/home/item.html?id=af309d3fd6654c6da5809841d14c51fe) and [Rail Transit Lines layer 278](https://www.arcgis.com/home/item.html?id=8882940d9a724a7f8c2be1875b272fc5). At U = 7, the freight lines 292, 708 and 465 cross at V = 618.200, 623.077 and 628.170 m. Transit feature 51 crosses at V = 643.306 m and represents a **double-track corridor**. Vertical rays from Z = 0.01 hit the underside of the slab at all four points. Lower girders elsewhere, individual light-rail tracks and overhead wires require separate clearance checks. Denver GIS is supplied as-is for map reference. See the [city terms](../../Survey/Source/Bridges_metadata.json).

## Dimensions and uncertainty

- John Eddy and Steve Kite, [Denver Millennium Bridge, The Arup Journal 1/2003](https://www.arup.com/globalassets/downloads/arup-journal/the-arup-journal-2003-issue-1.pdf), pp. 37–39, give the 130 ft crossing, varying width around 80 ft, 25 ft deck rise, 165 mm slab, 200 ft mast height, approximate 1.0 / 2.1 / 0.45 m diameters, twenty 65 mm stays and five 110 mm backstays. We use feet for nominal heights and the rounded metric diameters. The mast tip is placed 60.96 m above the assumed plaza.
- [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [park stair](https://www.openstreetmap.org/way/708169978), [city stair](https://www.openstreetmap.org/way/41751114), [side stair](https://www.openstreetmap.org/way/798954403) and [16th Street path](https://www.openstreetmap.org/way/25654365) inform the 46 and 43 main risers, side connection and approximate walking axis. Runs, intermediate landings, bicycle channels and lift dimensions are study choices. The 6 m wide main stairs each use 21 m of run.
- The mast lean, attachment stations, front cable pairing, anchor arc, supports, screens, finishes and furniture are interpretations. The solid mast, intersecting structural components, glass enclosures and closed lift doors are visual proxies. The generator includes no live elevator, collision, rail vehicles, landscaping, lighting or surrounding buildings.

## Integration priorities

1. Compare the broad silhouette from both ends of 16th Street, especially the city-side mast lean, fan, edge tubes and widened park landing.
2. Reconcile each stair foot and lift with current terrain and adjoining buildings. Check the side stair and anchor berm against plaza paths.
3. Test actual track and wire envelopes, then pedestrian collision, bicycle access, lift connections, sightlines and navigation in the game. Preserve the open central route when adjusting the plaza furniture.
