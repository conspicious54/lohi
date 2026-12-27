# Cuernavaca and the north bend

Use **North.svg** for the plan and **North.json** for project-space centerlines. The most useful next tests are the two bridge transfers and Rockmont Drive. All distances below are measurements of mapped geometry. This pack makes no game edits. The 2D checks cannot verify grades, deck clearances, current access or Unreal collision.

## Keep the staged crossing separate

The staged downstream riding extension already reserves lane 8 and sectors 12–15. It reported four simulated rides at 30 and 60 fps and a minimum margin of 9 cm. Preserve that candidate and test both directions under and over the bridge before adding another lane. A sample at Commons UV (623.000, 206.473) converts to district XY (586.928, −88.554). Its Z is −10.190 m, about 4 m above the nearby lane 0 samples. Even the closest city deck polygon, #398, is 26.74 m away in plan. That sample alone cannot identify the matching bridge. The map shows just this one staged sample.

## Three decisions for walking and riding

1. **Keep the park loop continuous.** The 613.24 m GIS loop joins 4419, 4423, 4425, 4428, reversed 4333 and 4332. Bridges 397 and 398 each have a listed width of 11 ft. Their paths 4428 and 4332 are 10 ft wide. Use the narrower path corridor when checking wheel edge margins. Treat listed widths as reference dimensions only.
2. **Preserve two levels at bridge 290.** The 871.73 m north-bend route uses 4428, reversed 4424, part of 2874, 2873, 2876 and 2878. Bridge 290 measures 188 × 10.4 ft. Path 2876 overlaps its polygon for 57.21 m. The overlap with 2874 at (1176.278, −283.843) falls inside this polygon. The graph keeps the lines separate there. Use 2873 or 2875 to reach the bridge. The eastbound path continues beyond the plan. Its endpoint at X 1822.812 is the survey clip boundary.
3. **Leave D-5 split at Rockmont Drive.** The gap from path 4444 to 1817 measures 12.82 m across street 339472. Curb ramps 116500 and 116569 bracket an 11.57 m crossing, and 116453 and 116498 form a second possible pair 10.45 m apart. Current sidewalk records 786803 and 789471 end at the southern ramps. No ramp pair proves a marked or protected crossing. Check the game road, curb transitions, sightlines and traffic before enabling either connector. North of Rockmont, paths 1817 and 1818 join exactly and run another 722.37 m to a mapped turnaround. The extract supplies no onward path from that endpoint.

## Data and checks

District coordinates are metres, X east and Y south. The origin is (39.76018°, −105.0093008°). Each line retains the city object ID, width, surface and full XY geometry. Suffixes a–c split 2874 at the actual branches. A minus sign in a route sequence reverses a segment. Six routes include 2,008 XY targets spaced at most 2 m apart, including shared paths and endpoints. They are inputs for terrain fitting. Obtain Z and check rideable widths in the live model before replay.

From this directory run `python3 north.py /path/to/Survey` with Shapely 2, then `python3 check.py` using standard Python. The generator reads the archived DistrictXY.json. Rebuilds check bridge overlap, the Rockmont intersection, endpoint continuity and route lengths. Both crossing candidates remain disabled.

Denver GIS snapshot, 27 December 2026. [Trails and sidewalks](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) · [Bridge structures](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) · [Street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) · [Parks](https://www.arcgis.com/home/item.html?id=e752556524024fbfac700b35f33c0f2c) · [USGS water](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). Supplemental point checks used [2022 curb ramps](https://www.arcgis.com/home/item.html?id=7a286f9cd36f41e382696db4eeffebc2) and [current sidewalks](https://www.arcgis.com/home/item.html?id=bd48b3fabbf24ee9affff7f770881d64). Planning reference only.
