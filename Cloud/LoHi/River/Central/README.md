# Central river • Confluence to Cuernavaca

**The east approach connects to the north study without a gap in the Denver centerlines.** From the east landing of pedestrian bridge 276, follow `east15` for 1,031.666 m and `north_east` for another 213.592 m to the start of path 4333. The 1,245.258 m route crosses Cherry Creek on bridge 302 and uses the mapped east trail and existing Commons connectors. It does not establish grade, clearance or in-game access.

## Transfers worth testing

| Location | Mapped evidence | How to handle it |
|---|---|---|
| 15th Street | Road bridge 399 overlaps 17.93 m of west trail 2869 and 18.65 m of east trail 1864. | Test both underpasses at game heights. A 57.88 m stretch of 2869 overlaps the USGS water polygon. Check the modeled shore before moving anything. |
| 16th Street | `bridge16` follows 2870 up to wood deck 1626, then 225, 227 and reversed 223 to the east through route. | Use this 218.71 m transfer. Do not jump from the deck to either trail where they cross in plan. The deck is coded 12 ft wide in the trail layer and 10.4 ft wide in the bridge layer. Confirm clear width between the game rails. |
| 19th Street | `bridge19` runs 61.04 m from the Commons end via 2872 and 6128. `ramp19` extends 56.90 m from the lower west route on 6127. | Their ends are 9.366 m apart. Keep the staged game ramp and test its actual bend. The dataset cannot confirm the missing connection or an at-grade turn from 2872 onto 2869. |

## West bank and handoffs

The west landing of bridge 276 connects to `approach` on 1857. Its nearest point to the start of 1856 is 0.046 m away. The separate `west15` run follows 1856 and 2869 for 819.461 m. At the north end another 0.144 m separates 2869 from 4334. The final `north_west` run covers 118.753 m to the start of 4419. These small offsets warrant a pavement check. They do not prove physical gaps. Neither seam is silently joined.

**Central.json** uses district XY metres, east and south. Minus signs reverse segment direction and suffixes identify portions of a city feature. The 36 line pieces preserve widths, surfaces and IDs. Eight independently connected routes include 1,301 targets sampled at 2 m intervals plus endpoints. All three review gaps are disabled. Five projected crossings are excluded as transfers. Twelve road crossings intersect structure polygons. No elevations were assumed or Unreal tests run.

Run `python3 -B check.py` here to verify the packaged routes and samples using standard Python. Keep the adjacent North and South extracts in place for the four endpoint checks.

To rebuild independently, use Shapely 2.1+ and the full survey archive containing `DistrictXY.json`. Run `python3 -B central.py /path/to/Survey --out Central.review.json` with a fresh output filename. The [river checks](../README.md) can compare the rebuild automatically.

Denver reference snapshot, 27 December 2026. [Trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) · [Bridge inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) · [Streets](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) · [USGS water](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). For cartographic reference only.
