# Centennial Gardens and the east bank

This study connects the South Platte trail to the mapped Centennial Gardens walks at both ends of the park. The 103 line pieces span 2,910.267 m, counting each piece once. The first additions to the [South routes](https://github.com/conspicious54/lohi/blob/b57ef7d5332ad14c2ae656072c00782a46bc1704/Cloud/LoHi/River/South/README.md) are the garden entrances, both park loops and the second approach to the 1st Street ramp. Compare the existing game paths before replacing anything.

| Walk | Length | What to inspect |
| --- | ---: | --- |
| East bank via 3544b | 1,484.034 m | Starts at district (39.690, 695.916) and ends before deck 707 at (−589.795, 1928.841) |
| East bank via 3544c | 1,493.298 m | Water-side alternative between the two shared junctions |
| Gardens | 379.221 m | From 918 via 916, 840 and the formal garden to 385, 1706 and 469 at the 914/473 seam |
| Parterre | 274.350 m | Crusher fines loop from 385 through both planting beds |
| North entrance | 43.289 m | 916 and 915 form a second route around 917 |
| North and south ramp approaches | 29.235 and 29.074 m | 3543 and 3545 each meet 3542, which ends short of 1st Street |

## What stays disconnected

- No deck, river crossing or road connection is generated. The pavement clears the mapped bridge polygons by 0.617 m at 276 and 0.420 m at 707. On 3544f the cut is 0.5 m before the first intersection with 707 to allow for the trail width and skew. These are review margins. The 4.257 m offset between the tip of 3542 and the 1st Street reference line is preserved.
- Speer 277 and 278 and I-25 polygon 610 overlap the trail in plan only. The road lines inside those polygons, including 1st Street, create no walking junctions. Keep 6524 and the entire crossing at 707 out of this mesh.
- The tiny 912 garden circle and its approaches 842 and 911 remain on hold. Their tips miss the circle by about 4 mm in the rounded data. The model also excludes street-side 839 and 841 and makes no links past free ends 1699, 1705 or 2056.

## Geometry and evidence

Use the [Denver survey frame](../../Survey/README.md) in metres with X east, Y south and Z up. The review HALL files store centimetres in this frame. Blender flips Y. Z is relative to 1,580 m in the USGS raster, independent of game heights. The terrain uses a [3DEP](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer) floating-point export on a 1 m project grid. The grid step describes resampling. The source accuracy varies. The pavement surface fits a Gaussian average of cells sampled along the paths (32 m standard deviation). This smooths heights across adjacent paths, including the two 3544 branches. Against the raster, the directional center probes on individual pieces differed by 0.490 m RMS and up to 1.636 m.

- **Walk.hall** is a closed 160 mm study slab with the [city trail](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) widths. Its 25 concrete and 78 crusher fines pieces share one triangulated top. Triangle centers select the surface color at junctions.
- **Bank.hall** follows the [park outlines](https://www.arcgis.com/home/item.html?id=e752556524024fbfac700b35f33c0f2c) and [NHD river edge](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). A shoulder fits the walk and blends into the raster over 5 m. A narrow tinted water strip, sand and individual stones are visual context. The [2018 habitat inventory](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd) informs prairie and lawn colors at 684–686, willow and rabbitbrush on 1033–1035, and the 1788–1789 grass bank. Sand is recorded at 1034 and 1789. The extent of the beach and positions of the smaller plants and stones are illustrative.
- **Plants.hall** includes low grasses, shrubs and shoreline stones only. The Blender study deliberately omits trees. The game supplies its own Grove0, Grove1 and Grove2 cottonwood foliage.
- **Rail.hall** tests four removable 10 m rails outside the two approach branches. The 0.90 m rail axis and 42 mm tube draw on the [U.S. Access Board ramp guide](https://www.access-board.gov/ada/guides/chapter-4-ramps-and-curb-ramps/). Presence, placement and finish are design hypotheses. No accessibility certification is implied.

The [bridge inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915) and [street lines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) supply exclusions and underpass checks. See the [source terms](../../Survey/Source/) for the City and County of Denver and USGS data. This is a game study for visual comparison only.

## Grove candidate review

The [Denver inventory](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b) supplies 159 screened historical sites inside the study. **Centennial.trees** proposes only 37 Eastern cottonwoods. The headerless rows contain `groveIndex,x_cm,y_cm,z_cm,scale,yaw_degrees`. The index is 0–2, the Z coordinate samples the local study bank and the scale is illustrative height in metres divided by ten. Variant, 9–14 m height and yaw are deterministic display choices. **Centennial.sites.json** records site IDs and species, one-based candidate row numbers and 122 held records for other species. Keep these review outputs private.

The checker verifies unique sites and XY positions against the inventory, roots against the exported terrain within 1 mm, and trunk setback with a 0.24 m radius per scale unit. The closest estimated trunk edge lies 1.777 m from the walk. Before using any instances, deduplicate against the game by ID and position, refit Z to the actual ground and check canopy, sightline and camera clearance. Load only matched trunks with their real Grove crowns. Leave foliage collision and navigation off and test collision on the matched trunks. No instance import or trunk generation runs here.

## Rebuild outside the checkout

Use Python 3.12, Shapely 2.1+ with GEOS 3.10+, NumPy 2 and Pillow. Tested with Shapely 2.2.0, NumPy 2.3.5, Pillow 13 and Blender 4.3.2. Run from this directory with the riverfront ref fetched. The example copies the survey tools into a fresh private directory. If available, substitute the archived survey containing DistrictXY.json and ReviewXY.json. The network fetches are for public reference layers. New source revisions can change inventory IDs, terrain or geometry, so review differences before updating checks.

```sh
work=$(mktemp -d)
cp -R ../../Survey "$work/Survey"
(cd "$work/Survey" && python3 -B fetch.py && python3 -B build.py)
git show b57ef7d5332ad14c2ae656072c00782a46bc1704:Cloud/LoHi/River/South/South.json > "$work/South.json"
python3 -B build.py "$work/Survey" "$work/South.json" "$work/dem.tiff" "$work/East"
python3 -B check.py "$work/Survey" "$work/South.json" "$work/dem.tiff" "$work/East"
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py -- "$work/East"
```

The builder downloads the DEM only if absent and requires a new output directory. The reviewed TIFF had SHA-256 `c5bd431c70ba2d5ff064d436ac8479a1bdc410db5d1a40388996cda70c0311fc`. Keep all generated meshes, source extracts and the three Blender views private.

## Checks and engine handoff

The checker reads back the float32 HALL geometry. It found 6,036 top triangles covering 8,507.723 m² with 31 openings, matching the 31 independent graph cycles. It tested 103 pieces and seven walks in both directions at 0.4 m intervals with a final partial step and a 30 mm inset at open cuts. All 33,558 height probes hit. The steepest face and steepest sampled grade were 1.8611%. Width envelopes fit within a 9 mm rounding allowance. The through route is at least 2.4384 m wide and the narrowest garden walks are 0.9144 m wide.

For a 0.35 m radius probe, stop the center about 0.35 m before five open cuts. The last bend of 1699 needs about 0.58 m of turnback. The closest rail geometry lies about 0.17 m from the pavement. The checker rejects any projected overlap of props with the walk. It checks that terrain supports the whole slab and compares every overlapping triangle pair. The minimum recess beneath the walk is 55 mm. These are offline design checks.

In a disposable Unreal test map, with saving disabled for replays, check the following before integration.

1. Compare current path IDs, surfaces and transforms. Fit actual terrain and bridge landing heights and check the 3544 branches separately. Preserve their separation and all held connections.
2. Walk both directions with the game capsule, checking each junction, curb, camera, rail return, foot contact and terrain seam. Inspect the narrow paths and 1699 turnback. Recheck crossfall, slopes, headroom and line of sight beneath Speer and I-25, including the wall inventory overlap at 486 near Confluence.
3. Check collision and navigation against the existing geometry, including the 1st Street ramp and both deck limits. Exclude the visual water strip from navigation. Verify no curb, road, deck or water shortcut appears after navigation rebuild.
