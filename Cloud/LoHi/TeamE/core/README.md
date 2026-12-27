# Team E · Downtown core

These two original exterior studies export at district scale. Use **one variant per tower**. The far meshes retain the same roof heights and setbacks while omitting most individual window rows. The near meshes use stone bands and thin vertical strips over the glazing. The generators add no interiors, collision, branding, lighting or gameplay.

| Tower | Denver BUILDING_I | Matched roof OBJECTIDs | Near triangles | Far triangles |
| --- | --- | --- | ---: | ---: |
| Republic Plaza | 6659 | 2349072 | 988 | 212 |
| 1801 California | 13496 | 2095841, 2095842, 2095843, 2095845 | 3,940 | 460 |

## Reproduce

From this directory, use Python 3.10+ with Shapely 2 and Blender 4.3.2. Choose an empty output directory outside the repository.

```sh
python3 -B check.py
python3 -B check.py --city
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$HOME/core-study"
```

The first check compares all roof slices to the exposed perimeter. The optional second check queries Denver's live layer. It verifies the matched IDs, grades and heights, compares plan areas and tests clearance to retained outlines in the surrounding two metres. The measured footprint intersection over union was 99.98% for Republic and 98.67% for 1801. All 11 nearby retained outline parts cleared the 8 cm test margin, including the 7 cm façade offsets. Those figures measure fit to the source used to construct the studies.

Blender exports and reopens `republic_{near,far}.glb` and `california_{near,far}.glb`. It compares vertex positions, triangle counts, duplicate faces, areas and normals. The two near meshes total 4,928 triangles and five material slots. The far pair totals 672 triangles and seven slots. These are geometry counts. Profile draw calls and frame time in Unreal.

## Placement and evidence

- [Denver Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [layer 111](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111), City and County of Denver, supplied the roof parts and grades. The data is provided as is for visualization and is unsuitable for engineering. The simplified California plan allows a narrow clearance along the adjacent structures.
- Use [the district projection](../../Neighborhood/Review/City34.py) with east and south in metres from 39.76018° N, 105.0093008° W. The surveyed upper roof centers are approximately (1767.66, 1856.86) and (1669.72, 1385.71) respectively. The grades are 5,230 ft and 5,221 ft. Blender uses east, north, up. The Y-up GLBs already contain east, up, south. Vertical placement is `(ground_ft - 5180) × 0.3048 + height_m`. The 5,180 ft reference is specific to the comparison.
- The Council on Vertical Urbanism's [Republic Plaza](https://www.skyscrapercenter.com/building/republic-plaza/1307) and [1801 California Plaza](https://www.skyscrapercenter.com/building/1801-california-plaza/1328) records give architectural heights of 217.6 m and 216.1 m. Their galleries inform the pale rectangular grid and tall top row on Republic, and the offset octagons, dark mechanical bands and unmarked stone cap on California. These heights exclude accessory equipment. Denver's corresponding upper outline heights are 717 ft and 713 ft.
- [USGS 3DEP, CO_DRCOG_2_2020](https://s3-us-west-2.amazonaws.com/usgs-lidar-public/CO_DRCOG_2_2020/ept.json) supports the main elevations. The two small south steps within record 2095845 use return clusters about 158.8 m and 184.9 m above the recorded grade. Denver supplies the broader 58.8 m, 110.9 m and 203.3 m shoulders. The precise step edges, finishes and façade rhythms are interpretations.

## Integration review

Check the current skyline inventory for existing custom or generic forms before placing either model. Match individual roof records and keep the other parts of 13496, including the adjacent garage. Preserve any better existing work. Neither generator removes or installs anything in the game.

Reconcile local grade and units once. Inspect both levels from the same Avanti terrace, Highland Bridge deck and Commons Park views. In the Denver outline study, the center of Republic's roof is screened from Commons Park and California's is screened from Highland Bridge. Nearby massing can hide parts of the other views too. Keep the true positions. Verify actual visibility, near/far switching, material shimmer, culling, duplicates and performance against loaded terrain, structures and vegetation in Unreal. The cloud checks do not validate the live scene.
