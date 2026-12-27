# Platte Street sidewalk review

Open [Sidewalks.html](Sidewalks.html) locally. The overview runs southwest to northeast. Select a letter for a north-up close-up. **H** is the only point contact. **B** shows REI. **G** has the longest continuous stretch close to an outline.

## Where to check first

The table gives the closest point on each sidewalk in district metres, X east and Y south. The offset is the distance from the sidewalk axis to the mapped building outline in plan.

| Site | Walk / building | Nearest XY | Offset | Inspection |
|---|---|---|---:|---|
| H | 791612 / 41460 | 470.607, −31.500 | 0 m | The first vertex of the 3.08 m walk equals an outline vertex along a nearly straight edge. Confirm where the walk ends and whether an entrance exists. |
| B | 776780 / REI 28964 | −43.947, 475.669 | 0.762 m | Inspect the corner 21.39 m along this sidewalk. Follow the frontage back to the junction with 720784 and 775609. Three records contribute 27.49 m within the filter. |
| D | 736895 / 1318884 | 19.272, 416.835 | 0.338 m | Check the smallest positive offset. Two separate intervals lie on this record. |
| E | 786012 / 32770 | 104.646, 326.451 | 0.405 m | Check the corner and the 33.32 m approach. |
| G | 741383 / 1507993 | 194.474, 181.885 | 0.622 m | Walk the 36.43 m section and check changes along the building face. |

No sidewalk axis enters a building outline for a positive length. A projected roof or overhang could extend beyond a wall, and the archived fields cannot identify which edge a particular outline represents. No overhang, obstruction or usable sidewalk width has been established. Record the wall base, both pavement edges, overhead height, doors and grade separately before any model changes. No collision geometry has been altered.

## Files and measurement

- [Stations.csv](Stations.csv) lists the 15 review intervals with source identifiers, district XY, Commons UV and longitude and latitude for each closest point. Start, nearest and end stations are metres from the first vertex of the original sidewalk feature. Branches can share a point.
- [Review.json](Review.json) adds the clipped axis coordinates, nearest outline points and site notes. Each building group is ordered by offset. Short branches remain visible in the data even when map symbols overlap.
- The **1 m filter** is a review choice for prioritizing close approaches. It imposes no design width or required setback. Intersecting each axis with an outline buffered by 1 m captures corners and parallel sections. Buffers use 256 segments per quadrant. Rechecking with 512 changes each site total by less than 1 mm. Coordinate precision supports reproducibility and does not imply equivalent survey accuracy.

The archived Platte study selects 67 walk and crossing records and 37 building components. All 2,479 pairs were checked. Fourteen pairs qualify at eight buildings. The additional interval comes from site D. These counts describe this selection only.

Sources are City and County of Denver [building outlines](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [sidewalks](https://www.arcgis.com/home/item.html?id=bd48b3fabbf24ee9affff7f770881d64), [streets](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) and [landmark 24](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_HIST_LANDMARKSTRUCTURE_P/FeatureServer/69/335?f=pjson). The landmark identifies the former tramway power plant at 1416 Platte Street as REI.

## Reproduce offline

Use Python 3.10+ and Shapely 2.1+ with the [reviewed Platte Street extract](https://github.com/conspicious54/lohi/blob/80d3e41b25aad89411acd6e44de8d75449b1a937/Cloud/LoHi/Platte/Corridor.json). Choose a fresh output folder. Omit the final folder argument to check the packaged files alongside the scripts.

```sh
python3 -B study.py /path/to/Platte/Corridor.json --out rebuilt
python3 -B check.py /path/to/Platte/Corridor.json rebuilt
```
