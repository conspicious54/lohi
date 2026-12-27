# South Platte • the two banks

**The mapped loop closes over 3,143.502 m.** From Confluence it follows the Fishback and Gates Crescent side to the stadium, crosses the Broncos pedestrian bridge, returns via the Elitch Gardens and Centennial side and closes over pedestrian bridge 276. Every segment meets the next at the exported XY coordinates. These are 2D routes for fitting and testing. No game collision, level, bike handling, legal access or current path condition has been verified.

## Choose the ride

| Route in South.json | Distance | Use |
|---|---:|---|
| west | 2,123.299 m | Fishback and Gates Crescent to the southern survey limit |
| east | 2,172.026 m | Centennial, east bank and stadium crossing to the same endpoint |
| east_outer | 2,181.290 m | Second mapped branch of feature 3544 |
| loop | 3,143.502 m | Both banks, two river crossings, no repeated link |
| gulch | 2,336.634 m | West bank to the Lakewood Gulch trail branch |
| long_south | 2,454.623 m | Longer east approach via the alternate branch to Lakewood Gulch |
| colfax_access | 459.313 m | Approach to ramp 1585 from the stadium |
| first_street | 29.235 m | Spur from the east path to 1st Street |

Routes share links. The two main southbound runs meet at (−634.361, 1916.090) and share 575.912 m beyond the stadium. Both trail endpoints at Y 2469.078 are clipped by the survey boundary. There is no evidence here of a dead end. The west and east through runs use 8–12 ft concrete trails.

## Checks for the game

- **Underpasses.** Both banks overlap both Speer spans 277 and 278. At I-25, unlabelled bridge polygon 610 overlaps 71.22 m on the west and 72.65 m on the east. The shared southern trail overlaps the Colfax and Auraria road corridor at 587 and Lower Colfax bridge 230. All 16 street intersections have a structure polygon in plan. Do not add road junctions based on these overlaps. Check rider and camera clearance at the actual elevations.
- **Bridge approaches.** At Confluence, USGS water extends 0.91 m beyond deck polygon 276 along the city centerline. Inspect the west bank before making a terrain cut. At bridge 707 the water crossing falls entirely within the deck polygon. Test both directions at both landings. The loop turns about 91° at its Confluence seam. The east run turns about 90° at the stadium. The 135° turn onto the Colfax ramp is especially tight.
- **No gap filling.** Ramp tips are 10.72 m and 4.26 m from the mapped Colfax and 1st Street road centerlines respectively. Those are offsets to a reference line. They do not establish a missing pavement length. All three entries in `gaps` are disabled review markers.

## Reproduce

Run `python3 -B check.py` here to verify the packaged routes using standard Python. To rebuild independently, use Shapely 2.1+ and the full survey archive containing `DistrictXY.json`. Run `python3 -B south.py /path/to/Survey --out South.review.json` with a fresh output filename. The [river checks](../README.md) can compare the rebuild automatically.

South.json uses project metres, X east and Y south. The 33 line pieces retain source IDs, widths and surfaces. Letter suffixes split multipart geometry and branch points. A leading minus in a route sequence reverses a line. The 7,462 targets sample every 2 m plus the endpoint. Both ends of bridge 276 use projected junctions within 0.5 mm of the source paths after coordinate rounding. Turn flags compare 4 m chords and are independent of terrain. The checker reconstructs each sequence in both directions and recomputes target positions.

Archived 27 December 2026. [Denver trails and sidewalks](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) · [Denver bridge inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) · [Street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) · [USGS water polygons](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). For cartographic reference only.
