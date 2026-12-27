# Fishback and Gates Crescent

The missing park connections add **1,020.899 m** to the west-bank study. Denver's surveyed trail network is the horizontal reference. Compare these paths against the live game before adding anything.

| Reach | Walking surface | Keep open |
| --- | --- | --- |
| Fishback | 24 extra pieces, 361.701 m. Enter at 4881, return via 4781 or descend the river spur on 4774. | Leave 4886 and 4888 separate. No extension past the tip of 4774. |
| Gates Crescent | 16 extra pieces, 659.199 m. Link 7418 meets the interiors of 908 and 1029 within 0.6 mm in the rounded coordinates. Walk from 907 via 906, 905 and 932 to 3615. Return to the river trail via 205 or 3612. | Do not link 1045 or 3614 to the river trail at their free ends. |
| South Platte trail | Follow the first eleven entries of the [South west route](https://github.com/conspicious54/lohi/blob/b57ef7d5332ad14c2ae656072c00782a46bc1704/Cloud/LoHi/River/South/README.md) from the west landing of 276 to the stadium junction. | Split 2864 at the outfall. Its centerline intersects bridge 423 for 7.553 m. Leave another 0.60 m per end, for an 8.753 m hold. Do not add decks or transfers onto 276 or 707. |

The two pavement components contain 52 pieces and nine interior openings. The trail under Speer 277/278 and the I-25 corridor at 610 follows the mapped bank with no street junction. The 0.91 m uncertainty at the water end of 276 belongs to 6524, which is excluded. At the south end, the final 2 m of 5714d meet the Gulch section normal to (−1.888, 6.903). The four exported points across the 3.048 m cut matched Gulch exactly, centered on (−634.361, 1916.090, 0).

## Inputs and interpretation

[Denver survey](../../Survey/README.md) district X is east and Y south, in metres from (39.76018°, −105.0093008°). Z is up. Blender reflects Y. The HALL reader expects positions in centimetres. See the [source terms](../../Survey/Source/) for City and County of Denver data provided as is for planning and cartography. This is a game study.

- [Denver trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) give the concrete widths of 6–12 ft. The generator unions the pavement before triangulation and checks the [structure outlines](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915), [street lines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) and [USGS water](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). Only `Walk.hall` is a candidate walking surface.
- [USGS 3DEP](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer) supplies terrain on a nominal 1 m project grid. Use the stadium sample, 1,583.6213 m, as the local zero. A constrained least-squares fit penalizes cross slopes more than longitudinal grades. Within 14 m of 276 and 5 m of the hold at 423, nearby trail estimates of 1,581.4 m and 1,580.25 m replace questionable bare-earth readings. The first landing differs from the raw raster by up to about 3.9 m. Fit that end in game. The last 5 m at the stadium are level.
- [2018 habitat](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd) patches 729 and 1796 record coyote willow on sand, silt and clay. Patch 747 records willow and smooth brome on silt and clay. Low clumps, grasses and tint within the mapped habitat are illustrative. `Ground.hall` follows the shore, including a silt face. `WaterReference.hall` is display context only.
- `Rails.hall` tests three removable downhill rails along the graded approaches on 4774, 1029 and 3613. A 42 mm tube at 0.89 m uses the [Access Board guide](https://www.access-board.gov/ada/guides/chapter-4-ramps-and-curb-ramps/) for scale. Rail locations, design and ramp profiles are estimates. No field verification or accessibility certification is implied.

## Tree placement

The private build uses historical [inventory sites](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b) inside [park polygons](https://www.arcgis.com/home/item.html?id=e752556524024fbfac700b35f33c0f2c) 2882 and 27572 with additional setbacks. It generates no canopy meshes or bare trunks.

`Fishback.trees` contains 27 candidate cottonwoods for the existing Grove0, Grove1 and Grove2 assets. Each headerless line holds variant, X/Y/Z in centimetres, uniform scale and yaw in degrees. Scale uses the historic diameter class as a visual estimate. The ground triangle under each rounded XY provides Z. `Sites.json` records the zero-based row, inventory ID, species, diameter bin and XY. Another 178 screened sites have a null row pending a suitable species match. The 0.24 m trunk radius times scale is a clearance estimate. Use a matched trunk only with its loaded canopy, preserving trunk collision and disabling collision and navigation on foliage.

## Private rebuild

Run here with Python 3.12, NumPy 2, Pillow, Shapely 2.1+, SciPy, OSQP 1.1 and Blender 4.3.2. The reviewed build used Shapely 2.2.0, SciPy 1.17.0 and OSQP 1.1.3. Use a fresh output directory outside version control. The riverfront commit must be present in the clone.

```sh
python3 -m pip install 'numpy>=2,<3' pillow 'shapely>=2.1,<3' scipy 'osqp>=1.1,<2'
work=$(mktemp -d)
cp -R ../../Survey "$work/Survey"
(cd "$work/Survey" && python3 -B fetch.py && python3 -B build.py)
git show b57ef7d5332ad14c2ae656072c00782a46bc1704:Cloud/LoHi/River/South/South.json > "$work/South.json"
python3 -B build.py "$work/Survey" "$work/South.json" "$work/ground.tif" "$work/West" --download-dem
python3 -B build.py "$work/Survey" "$work/South.json" "$work/ground.tif" "$work/West" --check-only
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py -- "$work/West"
```

For offline use, supply the archived survey with DistrictXY.json and Review.csv, reuse the TIFF and omit the fetch and download steps. Live records can change. The reviewed TIFF SHA-256 is `c0e305a117df45e425298fb80c7d8fae6410ac517e2e4a8710bce05f5704f1a6`. Keep bakes, rasters, placements and all three renders private.

## Checks and Unreal handoff

The checker read back 5,587 walk triangles covering 6,543.478 m². Both directions passed 20,636 height probes across 2,559.534 m of paths, plus 176 directed turns at 35 junctions. Probes are at most 0.25 m apart with 5 mm endpoint insets. A centered clearance circle measured at least 1.824 m diameter away from open ends, allowing 18 mm loss from the recorded width. Peak face grades projected along and across the nearest local trail chord were 4.9002% and 1.8000%. The steepest unrestricted face gradient was 5.156%.

The pavement cleared mapped water by 0.346 m, modeled rails by 0.301 m and low vegetation by 0.674 m. The nearest candidate trunk envelope was 4.121 m away. The tests cover exported geometry and leave overhead clearance to the engine.

1. Reconcile existing lanes and terrain, then trace the west landing, outfall approaches, tight turns and both sides of the stadium seam. Recheck the water edge under I-25. Never use the display datum directly as game Z.
2. Walk each connection both ways with the actual capsule and camera. Test the narrow ramp edges, crossfall, headroom, drops, collision and navigation. Check overhead geometry at 277, 278 and 610. Keep outfall 423, missing decks and unverified transfers disconnected.
3. Deduplicate placements against current foliage. Refit each trunk and canopy together, then check actual Grove overhang, sightlines, navigation and trunk collision. Run in a disposable map with saving disabled.
