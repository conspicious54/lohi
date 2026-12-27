# Boulder Street between 15th and 17th

Five exterior studies cover four Denver outlines on opposite sides of Boulder Street. Their shared ground plane is a review assumption. The cloud checkout contains no current Unreal inventory or terrain, so **none of these IDs is cleared for replacement**. Denver building numbers identify records, not game actors.

## Evidence and interpretation

| Frontage | Denver BUILDING_I | Evidence | Modeled interpretation |
| --- | --- | --- | --- |
| 1513 Boulder | 37074, clipped | The 1914 retail parcel is triangular. The city assigns 46 ft to a combined outline extending over three parcels. | A lower shop with a stepped brick cornice, green canopies and one entrance. The 5.47 m maximum and colors are estimates. |
| 1539 Boulder | 37074, clipped | The 2015 condo parcel covers the northeast end. [DenverInfill’s construction view](https://denverinfill.com/2014/03/lower-highland-2930-umatilla-update-1.html) identifies a five-story project and shows the angled return. | Five levels, alternating metal balconies, deep white bands and a slatted return. Cladding, entry and opening pattern are inferred. |
| 2559 16th | 38962 | The 1922 mixed-use building extends along Boulder for about 45.6 m. Denver reports 37 ft. | Three levels with light masonry, repeated piers and divided windows. Three doors, the awnings and roof seams are interpretive. |
| 1636 Boulder | 39115 | The 2015 parcel has a narrow offset front and a recorded 23 ft height. The earlier aerial shows an open lot. | Two levels with deep green cladding, a cedar screen, canopy and two risers. No contemporary elevation was verified. |
| 2560 17th | 40140 | The 2000 condominium has a stepped 38 ft outline. [Highland Crossing history](https://denverinfill.com/2010/07/highland-crossing-final-phase-under-construction.html) identifies the earlier phases along Boulder. | Three levels, brick bays, pale trim, balconies and a central arched entrance. Window spacing, handrails, stoop and roof fittings are estimated. |

The [last aerial in DenverInfill’s June 2015 report](https://denverinfill.com/2015/06/lower-highland-studio-lohi-final-update.html) informed the contrasting masonry, roof shapes and bay divisions along the 1600 block. The article’s featured project across 17th lies outside this study. All geometry and materials are original. No source photographs or tenants’ logos are embedded. Address plates indicate parcel identity. Doors remain closed.

[Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [Parcels](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) and [Street Centerlines](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_TRANS_STREET_L/FeatureServer/145) are from the City and County of Denver, provided as is, unsuitable for engineering. [records.json](records.json) holds a small geometric extract. The search envelope was −105.013, 39.757 to −105.007, 39.762 in WGS84. The fields used are BUILDING_I, BLDG_HEIGH, GROUND_ELE, SITUS_ADDRESS_LINE1, COM_ORIG_YEAR_BUILT, RES_ORIG_YEAR_BUILT and FULLNAME. Heights and ground fields are in feet. Only reported heights inform this flat study.

The 37074 pieces are the largest connected intersections with their respective parcels, excluding 2902 Umatilla. Rings were simplified at 4 cm or less and rounded to millimetres. District coordinates use the [project projection](../../Neighborhood/Review/City34.py), with 111,320 m per degree and longitude scaled by cos(39.76018°). From district east X and south Y, the street frame is `u = (X − Y)/√2`, `v = (−X − Y)/√2`. Positive u heads toward 17th. Blender uses east, north, up in metres about 39.76018 N, 105.0093008 W. The GLB uses east, up, south from the same origin, with zero at the assumed walking surface.

## Reproduce the review

Run from this directory with Blender 4.3.2 and a separate Python environment with NumPy and Shapely 2. No network requests are needed. Use a fresh output path outside the repository.

```sh
work=$(mktemp -d)
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$work/run" --width 1040 --samples 7
python3 -B check.py "$work/run" > "$work/checks.json"
cat "$work/checks.json"
```

Use `--views Stoop Crossing` for a subset, or a trailing `--views` for the export and reload checks alone. [build.py](build.py) saves the candidate-only GLB before adding review context. The Blender file keeps the baseline, candidate and flat ground separate. Procedural brick relief appears in Blender only. The GLB retains material colors, metal and roughness. For optional CPU denoising see [the pipeline guide](../../Pipeline/README.md).

Each before view extrudes the same recorded footprints to reported heights, including 46 ft on **both** clipped parts of 37074. This exaggerates the smaller shop. The after view uses [the proposed solids](frontages.py). These are matched review views, with no capture from the game. Cameras, lighting and paving remain unchanged within each pair. Fifteenth, Rise, Sixteenth, Storefronts, Crossing and Stoop have eyes 1.63 m above the flat surface. Plan looks down with 17th to the right. Only the five subjects appear. The blank sections have no proposed changes.

## What the checks cover

The build tested closed component edges and compared oriented triangles after GLB reimport to 0.1 mm rounding. It also reopened the saved Blender scene. [check.py](check.py) uses the reimported triangle arrays and the entry manifest from the same run. It checks projected overlap between candidates, against six neighboring outlines and against buffered reservations, including the three separate landmark sites and their approaches. It also checks a 28 m circle at 16th and Central for the Highland Bridge approach and a 4 m buffer around [Line 28](https://denverinfill.com/2013/04/lower-highland-line-28-at-lohi-final-update.html). These buffers are study margins. They do not establish the limits of any game asset.

- The tested export has **18 meshes and 40,468 triangles**. Shell intersection over union against the design records was 93.22% at 1513, 95.81% at 1539 and 100% to reported precision at the other three. This measures plan agreement with the input shapes.
- Candidate projections have at least 0.166 m between them. The nearest buffered reservation is Line 28 at 18.205 m. Inspect the much tighter 0.121 m gap to 39716 and 0.137 m gap to the Umatilla parcel before any placement. The minimum distance to a selected street centerline is 7.919 m. Pavement edges and travel lanes require a live check.
- Two separate 1.8 m wide walk strips total 165.7 m, with at least 0.221 m left to any candidate projection. They do not connect across 16th. Seven approaches use a 0.34 m radius and 2.1 m clearance above the highest applicable landing. Across 5,223 samples at 1 cm intervals or closer along three tracks, the largest rise was 0.145 m. Treads use upward-facing exported triangles. Unstepped ground is assumed flat. Probes stop 0.68 m from the shell. These checks do not verify engine collision, accessibility or door operation.

## Integration decision

Keep the study separate until the coordinator compares each address against the current generic-shell inventory and completed work. Exclude the entire 1575 parcel, the ice cream plaza, Linger, Avanti, Line 28, the bridge landing and unrelated street assets. Never replace 37074 wholesale. Keep each named shell, detail, roof and step group together for terrain fitting. Resample the sidewalk and entrance grades before choosing foundation and riser heights. Review the narrow seams, trees, overhead clearances and approach widths against loaded meshes. Recheck capsule sweeps, curb transitions, lighting, pedestrian routes, traffic and the same camera views in an isolated Unreal session. This source makes no game, road, navigation or traffic changes.
