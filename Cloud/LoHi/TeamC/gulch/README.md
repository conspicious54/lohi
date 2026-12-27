# Lakewood Gulch and the south trail

**The park path joins the Gulch trail.** Denver path 5715 meets 5713 exactly at (−961.242, 2397.642). This adds a 110.314 m park walk missing from the South route set. The model includes that fork, the junction with 5714 at (−768.642, 2360.359), both southern survey clips, and the approach to Colfax on ramp 1585. No connection is inferred at the far end of 5715.

The [South extract](https://github.com/conspicious54/lohi/tree/b57ef7d5332ad14c2ae656072c00782a46bc1704/Cloud/LoHi/River/South) supplies reversed 5714c, b and a from the stadium, plus reversed 5713 and 1585. [District XY](../../Survey/README.md) uses east and south in metres. The north edge is 3.048 m wide, perpendicular to (−1.888, 6.903), centred at (−634.361, 1916.090, 0) for Fishback. Blender negates Y. HALL encodes centimetres.

## Where the walk stops

| Location | Treatment |
| --- | --- |
| Outfall 485 and Gulch 31 | Omit both pedestrian decks. Their mapped centreline overlaps are 3.849 m and 15.815 m. |
| Unclassified 740 and 742 | Hold 12.891 m and 14.598 m of overlap on 5714a and 5713 respectively. |
| West Colfax and Auraria 587, Lower Colfax 230 | Retain the mapped trail beneath the road corridors. No connection to roads. Vertical clearance is unknown. |
| Colfax tip | Stop at (−739.408, 2269.845). The 10.717 m to the street centreline is a reference distance. |
| South edge | Both centreline clips at Y 2469.078 remain open for future mapping. |

All four deck or uncertain masks have a further 0.20 m plan buffer. The five resulting components are intentional. Keep navigation links across the cuts disabled.

## Fit and evidence

The City and County of Denver [trails and sidewalks](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) give concrete widths of 10 ft for the trails and 8 ft for ramp 1585. The [structure inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) and [street lines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) identify crossing conflicts. Use the [source terms](../../Survey/Source/) for this cartographic study. Denver data is provided as is, for use at the user's risk, and excludes engineering use.

* On 28.99 m of the unadjusted 5714 centreline, a full-width walk would intersect the [USGS water polygon](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). The proposed walk eases west by up to 2.15 m with a shared ramp toe at (−746.012, 2314.093). Three affected lines are simplified within 42 mm. The remaining 0.239 m minimum shore margin needs inspection in game.
* The [USGS 3DEP terrain](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer) informed fitted grade controls in `geometry.py`. The local datum subtracts 1583.62 m. Underpasses, short level junctions, the ramp's 2.98 m rise, the shore face and the visual water level are design approximations. The two 0.9 m high rail centrelines with 46 mm grips use the [Access Board ramp guide](https://www.access-board.gov/ada/guides/chapter-4-ramps-and-curb-ramps/) for scale. Placement is illustrative. There is no claim of observed rail hardware or accessibility compliance.
* The 2018 [landscape survey](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd) supplies native prairie 871, willow and grass banks 872–873 and unarmoured channel 874. The channel is shown in earth tones, with sand and silt margins. The [tree inventory](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b) supplies 26 screened sites. Groundcover positions and sizes are illustrative.

## Grove placement review

The private build produces three small files alongside the study. The renders show only grasses and low willow clumps. Review the trees with LoHi’s existing Grove0, Grove1 and Grove2 foliage in Unreal.

* `Gulch.trees` has 11 headerless cottonwood candidates. Rows contain a Grove index from 0 to 2, district X/Y/Z in centimetres, a uniform scale equal to illustrative height in metres divided by 10, and yaw in degrees. The variant, scale and rotation are deterministic design choices. Z comes from the exported bank triangle at the inventory point.
* `GulchSites.csv` links each one-based row to a Denver site ID and species. Hold site 41021 at the survey limit and the 14 other hardwoods pending species matches.
* `GulchTrunks.csv` pairs those same 11 rows with optional collision centres and a review radius of 24 cm times scale. The closest trunk footprint clears concrete by 2.175 m. This file supplies review data only. Enable a matched trunk only with its loaded Grove instance. Keep foliage collision and navigation disabled.

## Private rebuild and checks

Run here with Python 3.10+, NumPy, Pillow, Shapely 2.1+ with GEOS 3.10+, and Blender 4.3. Use a fresh private folder outside version control. Only `Concrete.hall` is a walking candidate. All other meshes are visual studies.

```sh
out=$(mktemp -d)
python3 -B build.py "$out/review"
python3 -B check.py "$out/review"
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py -- "$out/review"
```

The offline default uses a simple shoulder falloff. For the terrain review, use the same checks and render on the following folder. The optional TIFF affects setting and plant bases only. The service can change.

```sh
curl -fsS 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?bbox=-105.0220,39.7375,-105.0160,39.7434&bboxSR=4326&size=515,657&imageSR=4326&format=tiff&pixelType=F32&interpolation=RSP_BilinearInterpolation&adjustAspectRatio=false&f=image' -o "$out/dem.tif"
python3 -B build.py "$out/terrain" --dem "$out/dem.tif"
python3 -B check.py "$out/terrain"
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py -- "$out/terrain"
```

To compare the compact input against the 27 December 2026 snapshot, run `python3 -B extract.py /path/to/Survey /path/to/South.json "$out/compare.json"` and `cmp reach.json "$out/compare.json"`. The survey needs DistrictXY.json and ReviewXY.json. A refreshed district may differ.

Both builds passed with 2,151 walk triangles covering 3,014.681 m². Across 1,004.173 m of unique centreline, 8,062 bidirectional height probes at intervals up to 0.25 m found no internal gaps. All 18 directed turns at the three junctions passed. The maximum face grade was 8.191%. At 1,929 transverse sections, probes 10 mm inside each edge measured a maximum cross slope of 1.476%. Minimum centred clear diameters were 3.040 m on the trails and 2.434 m on the ramp. Width checks exclude 2.3 m around cuts and endpoints, extended to 4 m at the oblique south clip on 5713. The checker compares the full baked footprint, checks shared vertex heights, and projects all rail and plant triangles onto the plane. Their minimum offsets from the walk were 0.173 m and 0.699 m. The headroom test covers only objects in this study.

## Remaining Unreal checks

1. Compare active trail IDs, terrain and inventory trees before selecting replacements. Align district coordinates and refit Z to the game. Check both edges and cross slope at the stadium seam and the shifted ramp toe.
2. Walk every branch both ways with actual capsule collision and camera. Test the tight ramp return, grip clearances, the steep park spur, bank drop and transitions between concrete and terrain. Check navigation and bike sweeps separately.
3. Deduplicate the 11 placements against existing instances and rerun ground traces for trunks and foliage together. Check the actual Grove canopies against the walk, structures, sight lines and camera. Review trunk collision in both directions.
4. Probe headroom and supports beneath both Colfax corridors and inspect all four masked approaches. Keep held transfers, street links and cut ends disconnected pending verified elevations and collision. No Unreal assets or bridge structures are included.
