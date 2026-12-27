# Platte Street frontage study

This detached Blender proposal covers four existing city solids with **170.14 m** of primary street wall, excluding side returns, the chamfer and gaps. It spans 2401 15th Street through 1615 Platte Street on one side of Platte. The study keeps the survey roofs, corner cut, rear steps, parcel gaps and paired heights at 1615. No REI, bridge, trail or live game asset is included.

## Address evidence

[Denver building outlines](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111) supply the 2022 forms through the [corridor survey](../README.md). [Denver parcels](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) provide five street addresses. [Parcels.json](Parcels.json) records the query and share of each footprint intersecting those parcels. Multiple addresses can share one modeled shell.

| City outline | Building | Height | Parcel overlap | Proposed detail |
| --- | --- | ---: | --- | --- |
| 2298968 | 32722 | 14.94 m | 2401 15th, 99.66% | Chamfered corner entrance, segmental arches, paired upper windows |
| 2307344 | 34092 | 13.41 m | 1537, 1549 and 1553 Platte, 27.75%, 7.56% and 63.44% | Three storefront groups, narrow light central bay, striped canvas and copper trim |
| 2309237 | 35850 | 25.91 m | 1615 Platte, 100% | Vertical glazed corner with dark ribs |
| 2309236 | 35850 | 18.90 m | 1615 Platte, 100% | Repeated warm piers and glazed panels |

The overlap percentages describe footprint area. Approximate storefront breaks near Commons U −43.7 and −36.0 m follow parcel intersections at the street face. The colored finishes, bay counts, doors, canopies, street number plaques and glass patterns are design proposals. The parcel records do not establish actual door locations, tenant boundaries, building age or architectural style. Check current photographs and changes since the survey before adopting these details.

## Geometry and access

Each Survey object preserves one closed municipal solid. Additional objects group trim, panes, doors and address details by outline. Geometry uses metres in Blender (U, −V, Z). All floors start at a flat Z 0. The grouped details sit over solid walls. Doors do not open and the glass is opaque. Side and rear walls away from the featured street fronts have limited treatment. Keep these review meshes separate from the baseline to avoid overlapping shells.

The export has 25 meshes and 63,396 triangles. [Checks.json](Checks.json) reports minimum plan distances to all 67 mapped walking axes and the street line. The closest proposed detail is 1.164 m from a walk axis. Restricting the screen to triangles reaching below 2.4 m gives 1.517 m. New elements extend at most 0.612 m. No projected detail intersects a neighboring survey interior with a 1 mm tolerance. These are centerline checks on a flat datum. Full walkway width, door clearance, terrain, collisions and driving visibility still need checking in context.

## Rebuild

Use Python 3.10+, NumPy, Shapely 2.1+ and Blender 4.3.2. Run the parent build once from Platte to generate work/kit.json, then run these commands from Frontage. The model builds offline. The optional last command refreshes only the public parcel comparison.

```sh
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py
python3 -B check.py
blender -b -t 1 --factory-startup --python-exit-code 1 -P reload.py
python3 -B evidence.py
```

Frontage.glb contains only the proposed four shells and detail layers. Street, Block and Lantern each have Before and After PNGs. Before uses the earlier corridor’s generic window grid. After uses the proposal. Both states use the same camera, exposure, lighting, pavement and scale. Road and walk bands are studio conventions. Matched.json records the nominal camera raster and 80% output scale. The checker compares projected triangle coverage, normals, access, image dimensions and triangle totals. [Reload.json](Reload.json) records a second import into Blender. Optional RT previews use the existing pipeline’s CPU denoiser. They can soften fine lines and are excluded from all geometry checks.
