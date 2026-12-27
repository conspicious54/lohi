# LoHiAvanti • South Platte field atlas

Build the atlas using the instructions below or use the full review archive. Open **Atlas.html** in a browser for an offline map. Drag, zoom and select a tree, trail or vegetation polygon. Choose **Confluence & 15th** to overlay the game deck and city bridge. The CSV button exports only visible trees that match the filters. Focus areas move the camera. Use **Tagged Commons Park only** for the park's inventory, independent of adjacent streets in the viewport.

## What the survey changes

Commons Park has distinct stands. The Denver inventory supports a band of ponderosas through the interior, oaks and honey locusts on the east side, and several cottonwood groups near the water. Using the same silhouette throughout the park would obscure that pattern. Among 674 qualifying Commons records, common-name groups include 202 oaks, 135 pines, 118 cottonwoods and 83 honey locusts. These are historical observations. **600 of the 674 were inventoried in 2014.** Dates and diameter classes refer to the inventory, with no growth extrapolation.

The first four places worth comparing to existing game trees are below. Enter the site ID into the atlas search. Counts include the anchor and use the exact species label within 30 m among Commons review points. Each anchor maximizes this count for its label, with ties resolved in source order.

| Species label | Site ID | Nearby records | District X, Y (m) | Commons U, V (m) |
|---|---:|---:|---|---|
| Pine, Ponderosa | 12182 | 22 | 353.911, 414.157 | 102.762, 397.176 |
| Cottonwood | 12077 | 18 | 256.290, 567.869 | −74.958, 436.838 |
| Oak, Bur | 11695 | 7 | 443.636, 216.484 | 305.983, 320.845 |
| Honey Locust | 11675 | 7 | 516.558, 157.758 | 399.072, 330.883 |

The 2018 Denver landscape survey identifies boulders and riprap on Commons bank polygons 1225 and 1226. The first lists rubber rabbitbrush, the second coyote willow. Compare the Ponderosa and Kentucky bluegrass combination in polygon 709 with smooth brome in 708 and 1228. Vegetation types are recorded across a polygon and do not establish exact stem positions.

## 15th Street

The city lists bridge D-02-PR-070A, built in 1975, as 202 ft long by 60.8 ft wide (61.57 × 18.53 m). The recovered project profile uses a 105 × 18.53 m constant-width deck between Commons V 296 and 401. Its U axis is −146.85. At 106 one-metre samples Denver's street line lies 0.98–1.04 m in the positive U direction. The city polygon cuts the game axis at V 309.116 and 370.587. The game spans another 13.12 m toward Platte and 30.41 m toward Little Raven. The two extensions are measured along the polygon intersection, so the total differs slightly from the published length difference.

Denver's paths 2869 and 1864 intersect the game axis at V 314.08 and 359.50. The USGS water polygon intersects V 315.69–341.16 and the design's central bent is at V 345.74. The game has independently positioned trails and water. Preserve the model's underpasses and test the actual game surfaces before making any alignment changes. This comparison covers only the horizontal layout. See **Bridge15.json** for the measurements and **Bridge15.png** for the map.

## Files and placement limits

- **Trees.csv** contains 14,027 unique qualifying sites, including records on streets and in adjacent neighborhoods. **Commons.csv** contains 674 of them, selected by inventory location. **Review.csv** and **ReviewXY.json** contain 1,769 candidates for checking against the scene, including 382 tagged Commons. All are historic references. No records have been inserted into game assets.
- **DistrictXY.json** stores each retained feature as properties and a geometry pair comprising the geometry type and nested coordinates. Layers contain 596 paths, 121 habitat features, 32 parks, 1,594 street centerlines, 164 bridge and retaining wall records and 4 water features. **Source** contains the original queried fields in WGS84 GeoJSON and the attribution, terms, URLs, timestamps, field domains and counts for each dataset.
- **GroundXY.json** contains 202 screened polygon fragments including 72 tagged Commons. The first ring is the exterior. Remaining rings are holes. The land ID links each part to the source record. Percent coverage of individual vegetation layers can add above 100%.
- **Masks** contains two 4096 × 4096 RGB PNG reference textures. Red is grass, green is shrub and blue is forb cover, scaled from 0–100% into 0–255. A black pixel can be an unsurveyed area or a cutout. Use linear sampling with sRGB disabled and clamp outside the grid to zero. With district XY in metres, map to an upper-left texture origin by subtracting the grid minimum and dividing by its span. Commons uses (XY − [−128, −160]) / 1024 at 0.25 m per pixel. Corridor uses (XY − [−1792, −1408]) / 4096 at 1 m per pixel. Reverse the vertical texture coordinate if the material uses a bottom-left origin. Samples use pixel centers and channel-wise maxima for overlaps. The sample spacing does not establish survey accuracy. **Masks/Grids.json** defines both extents.
- **Summary.json** lists inventory and exclusion counts. **Atlas.png** shows the initial desktop view. The atlas omits basemap tiles and building geometry. Blank areas do not imply vacant land.

### Screening rules

These are conservative review choices. They are independent of the project's collision settings. The source envelope query returned 17,192 records. An exact geometry clip to longitude −105.026 through −104.988 and latitude 39.738 through 39.771 retained 17,011. The filter keeps records rated Excellent, Good, Fair, Poor or Very Poor and excludes labels beginning with an underscore or ResCon. This drops dead trees, unresolved sites, vacant plots, stumps and placeholders. Commons had 720 raw records, with 33 vacant or stump records and 13 dead ones excluded.

A point is held if outside a city park, within 3 m of USGS water, within 2 m of a mapped trail edge, within 2 m of another qualifying tree, rated Poor or Very Poor, or in a street buffer. Street buffers extend 5 m from local centerlines, 7 m from collectors and 10 m from arterials. Trail width uses the recorded feet, defaulting to 12 ft when missing. Reasons can overlap. Habitat patches use the same water, path and street exclusions, a 0.5 m inset of the park and habitat intersection, 1.6 m around qualifying in-park tree bases, and a 12 m² minimum area. Their source polygons must have nonzero grass, shrub or forb cover.

**Review does not establish clearance.** Reconcile nearby game trees by location, check building footprints and bridge structures, sample the game terrain at the intended level, and exclude moving routes, walkable areas, rails, stairs and sightlines. Use these points to identify substitutions before adding trees. The screen has no building, elevation or game geometry tests. No Z values were guessed.

### Coordinate convention

The project origin is latitude 39.76018, longitude −105.0093008. District X increases east and Y increases south. Units are metres. The project uses this approximation from Tools/LoHiGaps.py and the Commons frame from the project generators. Unreal world distances use centimetres where the active tool expects them.

```text
x = (lon + 105.0093008) × 111320 × cos(39.76018°)
y = (39.76018 − lat) × 111320
u = (x − 0.402 − y + 205.975) / √2
v = (x − 0.402 + y − 205.975) / √2
```

Coordinates retain millimetre precision for numerical round trips. Real-world GPS error, map generalization and game adjustments may be much larger. Use the district coordinates for world-space tools and U,V for a kit framed at [0.402, 205.975, 0, −45°].

## Sources and reproducibility

Archived 27 December 2026. City and County of Denver GIS is provided as-is for planning and cartography. Full dataset terms are preserved in Source. Do not use this for engineering. Public references are linked below.

[Tree inventory](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b) · [Trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) · [DPR landscape typology](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd) · [Parks](https://www.arcgis.com/home/item.html?id=e752556524024fbfac700b35f33c0f2c) · [Street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) · [Denver bridges and retaining walls](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) · [USGS NHD Waterbodies and Areas](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7)

From this folder, the archived data rebuild uses Python 3.12, Shapely 2.2, NumPy 2.3 and Pillow 13. The optional browser test uses Playwright and installed Chromium. The atlas itself has no dependencies. The test loads the saved HTML into the browser, checks desktop and mobile layouts, map filters, record selection and CSV export, and inspects the city path and bridge overlay. The numerical checks independently verify XY and UV round trips, valid polygon topology and exclusion rules with a 2 mm rounding allowance.

```sh
python3 build.py
python3 masks.py
python3 verify.py
python3 check_map.py
```

To refresh in a working copy, run `python3 fetch.py` before building. That replaces the archived source extracts. Source counts and feature IDs can change, so update snapshot assertions and review the alignment and notes after a refresh.
