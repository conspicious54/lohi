# Linger at West 30th

**Exterior study for review. Hold the raised walk for a terrain and right-of-way check.** The approach extends about 53.13 m² beyond the mapped parcel. It follows a photographed elevated walkway along a steep street. Keep `Linger_Walk`, `Linger_Entry` and `Linger_EntrySign` separate until the coordinator checks the live sidewalk, retaining wall, utilities and level changes. The west connection to public pavement remains unresolved.

This study covers the building, closed entrance, rooftop dining area, two repurposed vehicles and diagonally braced sign. It includes the connected buff-brick wing. It omits interiors, public pavement, neighboring properties, waypoints and vehicle routes. No edits were made to game generators, saves or installed assets.

## Location and evidence

[Edible Beats](https://ediblebeats.com/restaurants/linger/) gives the restaurant address as **2030 W 30th Ave**, describes the former mortuary and identifies the 1975 RV bar and kitchen truck. Denver's [parcel layer](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) records the shared site under **2000 W 30th Ave**, object 1261606. The study treats the two addresses as references to the same site. It makes no determination of tenant or property rights.

- [Denver Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) records **BUILDING_I 38961** as features 2313217 and 2313218. The upper feature fills a hole in the main feature. The neutral comparison extrudes the outer ring from 5,249 ft to a height of 46 ft and raises the inner part another foot. This is a records-based massing proxy. No current game mesh was available.
- [Denver's 2016 aerial](https://www.arcgis.com/home/item.html?id=5dc7989b61964c0fa453a8ada788a6a8) informed the diagonal sign, perpendicular vehicles, south awning and upper enclosure. The [operator's rooftop photograph](https://ediblebeats.com/wp-content/uploads/2024/07/linger-slide02-restaurant-exterior-signage-eatuaries.jpg), [seating view](https://ediblebeats.com/wp-content/uploads/2025/02/linger-rooftop-patio-seating.jpg) and [evening view](https://ediblebeats.com/wp-content/uploads/2024/07/hero-linger-outside-eatuaries.jpg) show the terrace and the dark O and M on the illuminated sign.
- The [Atlas Obscura gallery](https://www.atlasobscura.com/places/linger-eatuaries) shows the raised entrance, stepped street grade, iron rails, projecting blade, east window pattern and sign frame. A [Denver Post photograph](https://www.denverpost.com/wp-content/uploads/2020/03/TDP-L-CORONAVIRUS-AAO-_7AO6053xxx.jpg) also shows the eastern brick wall above the plaza.
- [USGS DRCOG 2020 LiDAR](https://usgs-lidar-public.s3.amazonaws.com/CO_DRCOG_2_2020/ept.json) supports different heights across this block. [elevations.py](elevations.py) samples five EPT nodes and reports box medians relative to **1,600 m**. The west and east grade samples were +3.665 and +0.373 m, the walkway +3.946 m, the west roof +8.787 m, the terrace +9.497 m, the headhouse +12.352 m and the pergola +13.586 m. The highest of 66 high returns in the diagonal band was +18.596 m. The modeled top reaches +19.315 m. Sparse samples constrain the silhouette without determining its exact top or the height of individual details.

The hand-built strokes, brick pattern, inset glazing and rooftop furniture use original geometry and procedural materials. Opening dimensions, colors, secondary elevations, vehicle details, services, structural members and some roof equipment are estimates. References span different years. The model represents one possible arrangement.

## Reproduce

Run in this directory using Blender 4.3.2 and a Python 3.10+ environment with NumPy and Shapely 2. The build uses [survey.json](survey.json) offline. Use a fresh output path outside the checkout.

```sh
work=$(mktemp -d)
blender -b -t 2 --factory-startup --python-exit-code 1 -P study.py -- "$work/linger" --width 1090 --samples 9
python3 -B check.py "$work/linger/Linger.glb"
```

Add `--views` with no names for geometry and reload checks only. Use `--views Plaza Entry` to render just the walking views. The other cameras are `Letters` and `Roof`. The script writes matched `_massing` and `_study` PNGs, a Blender scene, a GLB and a scene report. The cameras and sloping ground appear only in the review scene. The [shared renderer guide](../../Pipeline/README.md) describes optional CPU denoising with separate input and output paths.

To review current records separately, run `python3 -B survey.py > "$work/current.json"` and compare with the checked-in extract. Each query URL and feature ID is in that extract, including [sidewalk centerlines](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_TRANS_SIDEWALKS_L/FeatureServer/143). The optional command `python3 -B elevations.py` also needs pyproj, laspy and lazrs. It reads public point samples in memory.

## Placement and checks

The district uses east and south in metres from 39.76018 N, 105.0093008 W, with 111,320 m per degree and cosine correction for longitude. The model pivot is district **(−185, 87)**. Blender axes are east, north, up. For GLB coordinates `(x,y,z)` recover district east, south, review height as `(x−185, z+87, y)`. The vertical datum is for comparison only. Reconcile the current terrain before applying any transform.

The Blender and GLB reload check compares triangle counts for each of ten named groups. [check.py](check.py) reads the exported triangle streams, checks indices, area, finite attributes and normal direction, and measures the following.

| Measure | Study result |
| --- | --- |
| Total geometry | 46,120 triangles across 2,091 closed solids with positive signed volume. Bounds in district east, south and review height are (−204.558, 68.465, −0.180) to (−163.870, 103.360, 19.315) m. |
| Wall fit | 821.82 m² projected walls against 853.05 m² city outline. Intersection over union is 96.02%. The walls are inset along both street edges. This measures fit to the design input. |
| Neighbor gaps | Shortest projected distances to outlines 38282, 38006, 38625 and Little Man 38776 are 1.207, 5.581, 7.233 and 11.950 m respectively. All vertices outside the three entrance groups lie inside the parcel. |
| Sidewalk | Minimum plan distance from any triangle to the selected mapped sidewalk centerlines is 1.055 m. Centerlines do not give usable pavement widths or heights. |
| Upper approach | A 1.20 m diameter, 2.10 m high cylinder has continuous support on the exported walk at +3.91 m. The 23.85 m straight run from (−203.40, 69.54) to (−179.55, 69.54) turns 0.50 m toward the door. The closest obstacles to the axis are 0.9504 m on the straight and 0.6490 m over the full route. The axis stays 0.710 m from the nearest unsupported edge. Overhead clearance is at least 2.156 m. |

The approach check projects each triangle spanning the tested height range and sweeps through the turn with round ends. It stops in front of the closed door. It does not test a door swing, street connection, roof access, navigation mesh, collisions inside the assembly or other installed objects.

## Before any Unreal integration

1. Confirm the current site and existing asset owners against live inventory. Keep any finished work and the adjacent 38282 structure. Check the connected wing and the exact 2030 entrance before selecting replacements.
2. Compare surveyed street and west approach levels against current terrain. Inspect the projecting walk, its underside, supports, blade and railing at walking height. Resolve any conflicts with public routes before considering placement. Leave the street, Little Man plaza, Highland Bridge landing, Line 28 and traffic under their current owners.
3. Review material conversion, emission, draw cost and simplified collision in an isolated project copy. Replay the two approach cameras, sidewalk and nearby vehicle routes. No Unreal test, inventory replacement or integration approval is implied by this study.
