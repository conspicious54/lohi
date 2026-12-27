# Coors Field exterior

This study keeps the outfield low and the center open. The old warehouse façades, the sloping shade strip above the grandstand and four separated light banks carry the silhouette. Both meshes use opaque colors. The near variant adds the gate clock, masonry piers, arched roofs, stepped right-field terrace and exposed framing. The far variant keeps the shade strip and light banks and simplifies their supports. Neither includes seating, a field surface, signs, logos, collision or lights.

## Rebuild

From this directory, run Blender 4.3.2 in a fresh background process. The script resets its scene, writes two GLBs to a new or empty private folder and imports each one for checks.

```sh
out="$(mktemp -d)"
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$out"
```

| Output | Triangles | Material slots | Plan overlap |
| --- | ---: | ---: | ---: |
| `coors_near.glb` | 4,810 | 5 | 93.73% |
| `coors_far.glb` | 596 | 3 | 92.61% |

The build checks winding, edge continuity and triangle area before export. It checks bounds, finiteness, counts and the imported roof, open center and light banks with vertical rays. Plan overlap was checked separately by dividing the intersection area of the projected triangle union and the city footprint by their union area. Neither variant overlaps a neighboring Denver building outline in that comparison. Material slots are a cost indicator. Actual draw counts depend on the engine and pass.

## Placement and sources

- [Denver Building Outlines, layer 111](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111) supplies the plan and roof bands. The study covers `BUILDING_I 33132`, the 36 parts with `OBJECTID 2302913–2302948`. The shared ground value is 5,180 ft. The shade strip on 2302948 reaches 129 ft (39.32 m) above it. The center-field return stays substantially lower. The simplified sections follow the [district and Commons axes](../../Survey/README.md#coordinate-convention).
- [USGS 3DEP CO_DRCOG_2_2020](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CO_DRCOG_2_2020/ept.json) resolves steel above the city roof polygons. Convert EPSG:3857 XY to longitude and latitude, project to district metres and subtract 5,180 × 0.3048 from the elevation in metres. The three long bank faces cluster at about 50.5–53.5 m. The short left-field array reaches about 55.5 m. The study omits individual spikes and aerials. The vault profiles, bay spacing and small details are approximations.
- [Aerial from center field](https://commons.wikimedia.org/wiki/File:Coors_field_aerial_1.JPG), [2022 entrance view](https://commons.wikimedia.org/wiki/File:Coors_Field_exterior_2022.jpg), [MLB ballpark guide](https://www.mlb.com/rockies/ballpark/information/guide) and [AISC, April 1998](https://www.aisc.org/modern-steel/archive/april-1998/) inform the open frame, barrel vaults, clock and brickwork. The older aerial predates the current right-field rooftop and scoreboard. Only original procedural geometry is included.

## Visibility and integration

The light banks fall behind closer buildings in the Denver envelope study. Sampling 51 points along each bank top gave no clear rays from the three study eyes. The first blockers were Denver building 45365 at Avanti, 35850 at Highland Bridge and 32219 at Commons Park. A solid footprint extrusion can fill openings. Field visibility still depends on the actual nearby geometry.

Use one distance variant at a time and reconcile any existing stadium or city proxy first. Preserve surrounding buildings. The GLBs bake the district position once, with Blender coordinates `(east, -south, up)` in metres and standard glTF Y-up export. The 5,180 ft study datum needs alignment to the active terrain. In Unreal verify world scale, base elevation, mutual exclusion of the two variants, visibility through real foreground openings and roof stability across the LOD switch. Keep the thin trusses out of collision and inspect their shadow and aliasing cost. No engine assets or game settings are changed here.
