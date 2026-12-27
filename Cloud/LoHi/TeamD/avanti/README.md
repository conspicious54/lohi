# Avanti Food & Beverage · 3200 N Pecos Street

This exterior study models the chamfered shopfront, recessed Pecos entrance, stepped seating, lower court, exterior stair, upper bar and east canopy. Denver building **45520** is the only subject. The current Unreal inventory is unavailable here. Leave any finished asset in place until the coordinator can compare it in the game.

## Evidence

- City and County of Denver [Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [parcels](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) and [street centerlines](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_TRANS_STREET_L/FeatureServer/145) supply the plan. The search envelope in WGS84 ran from (−105.00696, 39.7619) to (−105.00564, 39.7628). The outline covers 693.01 m². Its BLDG_HEIGH is 20 ft and GROUND_ELE is 5,207 ft. That single height misses the split roof and slope. [survey.py](survey.py) contains rounded controls for the parcel, outline, nearby bounds and Pecos segment. Use these city data as supplied for visual comparison only.
- [USGS CO DRCOG 2, 2020](https://usgs-lidar-public.s3.amazonaws.com/CO_DRCOG_2_2020/ept.json) provided an independent height check. A partial sample of returns in 2 m bins puts the Pecos approach around 1,589.6 m, the lower court around 1,587.2 m, the open deck near 1,594.8 m, the canopy near 1,598.1 m and the raised roof near 1,599.6 m. Returns can include furniture and mechanical equipment. The model uses approximate levels, with zero near 1,590 m.
- The [venue aerial](https://www.avantifandb.com/denver/), [Westword corner photo](https://www.westword.com/food-drink/avanti-denver-closing-first-floor-for-a-remodel-23031314/) and [Denver Post view from the southeast](https://www.denverpost.com/2026/03/17/shuck-brothers-opens-oysters-avanti-denver/) informed the proportions, brick band, wood cladding, glazing, guards, painted letters, service opening, awning and bleachers. Esri World Imagery helped orient the roof. Photos were used for observation only.
- **Inferred** features include the door width and setback, stair return, risers, stair passage, parapet heights, rear elevations, rooftop equipment, furniture, festoons, finishes and simplified wall paint. The letter strokes and wall medallion are original geometry. Doors are closed. The study omits interiors and any internal connection between the terraces.

## Rebuild privately

Run in this directory with Blender 4.3.2 and Python 3.10+ with Shapely 2. The last path component must be new. The build works offline.

```sh
work=$(mktemp -d)
blender -b -t 2 --factory-startup --python-exit-code 1 -P review.py -- "$work/run" --width 1200 --samples 10
python3 -B plan.py "$work/run"
```

Pass a trailing `--views` without names for geometry tests alone. The full build produces Avanti.glb with only the candidate, Avanti.blend with separate review collections, audit.json, faces.json and matched PNGs. [Pipeline](../../Pipeline/README.md) describes optional CPU denoising. Keep these files private.

Pecos, Threshold and Terraces have eye heights of roughly 1.6 m over the illustrative grade. Above looks down on the level changes. Each **before** image extrudes the Denver outline to its one recorded roof level. Each **after** uses the same camera, ground and lighting. The reference has no game geometry. The surrounding blocks, pavement and slopes exist only in the review scene.

## Placement and results

Use the [district projection](../../Neighborhood/Review/City34.py). Blender uses local east, north and up in metres. Rotate the horizontal pair counterclockwise by 0.23343° and add (254.772, 214.515) before negating north to obtain district south. GLB coordinates are local east, up, south. The study deliberately insets the west face by about 32 cm from the record to keep trim within the parcel. Check the exact curb and threshold before placement.

- The exported and reloaded geometry has 14 groups and 49,928 triangles. The build compares triangle counts by group and checks finite vertices and triangle areas. [plan.py](plan.py) projects the reloaded upward faces on a 1 mm grid. The projection covers 99.37% of the reference outline. It totals 794.32 m² including 105.71 m² beyond the outline, chiefly the stair and open court. All of it falls inside the selected parcel. Coverage is one-sided.
- Clearances to conservative bounds for 45365, 45510, 45584 and 1508213 are 4.34, 11.85, 5.68 and 18.79 m respectively. The closest approach to the Pecos centerline is 9.81 m. These measurements exclude live curb, traffic and neighboring game geometry.
- [verify.py](verify.py) samples ten strips on reloaded triangles at intervals up to 4.5 cm along and 6 cm across. The 2 m Pecos strip and 1.75 m link test obstruction only against an assumed grade. The entrance recess, court door, deck aisle, court link, two flights, turn and covered aisle also require support. The 55,499 samples test vertical clearance from 3.5 cm to 2.10 m above each foot point. Each segment also tests triangle intersection with a continuous box between 0.22 and 2.10 m over its nominal grade. This caught a 4 cm clip at the stair return. Moving the turn 12 cm south cleared the post. Maximum adjacent rise is 18.5 cm, including a plank seam. The narrowest strip is 1.14 m. These are sampled design checks. They establish neither accessibility nor capsule collision.

## Unreal review

Check the loaded asset at 45520 before considering replacement. Inspect the west inset, chamfer, the east service edge and the extra court area against current curb, terrain, trees and utilities. Align both entry elevations and the upper stair passage. Test collision, rail gaps, landings, step limits, agent navigation, materials and draw cost. Replay the matched walking views with the live sidewalk and traffic. Keep this candidate separate from street, bridge, transit and map progress data.
