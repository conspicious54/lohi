# Union Station from Wynkoop Street

An exterior study for the approach along 17th Street. The three arched Great Hall windows, two entrance portals, clock, curved **UNION STATION** sign and **TRAVEL BY TRAIN** marquee face southeast. A bronze canopy wraps around the central block toward the recessed rose-colored wings. All solids, letter strokes and materials are generated in Blender without downloaded models, fonts or textures.

## Build and verify

From this directory, use Blender 4.3.2 with its bundled glTF support. Choose a fresh output directory outside the checkout. Both commands work offline.

```sh
out="$(mktemp -d)/union-station"
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$out"
blender -b -t 2 --factory-startup --python-exit-code 1 -P verify.py -- "$out"
```

The first command creates `Wynkoop.blend` and uncompressed `Wynkoop.glb`. The second opens the saved scene, clears it, imports the GLB and checks both against public placement controls. Expect **8 mesh objects and 29,428 triangles** in each. Checks cover finite coordinates, nonzero triangle areas, contiguous closed native mesh edges, world bounds, counts by material, surface area and signed volume. Intersecting solids are intentional. Volume is a round-trip check only.

## Public controls and limits

[Denver Building Outlines](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) describes roof edges captured from 2022 aerial imagery. To repeat the measurements, query [layer 111](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/ArcGIS/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/query) for `BUILDING_I = 26442`, requesting `OBJECTID,BLDG_HEIGH,GROUND_ELE`, geometry and output SR 4326. The building ID spans multiple structures. Use the following records for this elevation. Denver provides these data as-is for planning. See the dataset terms before reuse.

| OBJECTID | Use in this study | Height from BLDG_HEIGH |
| --- | --- | --- |
| 2232568 | Central block, 16.48 m recessed center edge, projecting portals | 78 ft / 23.77 m |
| 2232569 | Upper roof, about 26.7 × 36.6 m | 97 ft / 29.57 m |
| 2232563, 2232564 | Returns to the wings | 63 ft / 19.20 m |
| 2232566, 2232567 | Wings set back about 22 m, outer ends 155.84 m apart along the frontage | 71 ft / 21.64 m |
| 2232562 | Canopy plan, about 46.7 m across the front and 6.93 m forward | 30 ft / 9.14 m for this roof record |

The canopy record groups several surfaces. The modeled fascia sits near 6.5 m with attachments near 9.6 m, estimated from photos. **Z = 0 is a provisional plaza level.** The recorded 5,180 ft ground reference has no confirmed conversion to game terrain.

The midpoint of two vertices of 2232568 sets the common pivot. In the [Survey district frame](../../Survey/README.md#coordinate-convention), it is **(797.911, 795.319) m**. In Blender, all parts share location (797.911, −795.319, 0) m with a +45.277° Z rotation. Local +X runs northeast, −Y faces Wynkoop. Blender's GLB export uses the standard Y-up conversion. Preserve the object transforms and apply district placement only once.

Ten other roof and canopy corners in `verify.py` check world XY after each import. The largest tested plan residual is 0.16 m. This measures fit to selected GIS vertices. Field accuracy remains unknown. The junction of [Denver street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) 350808, 362320 and 366955 provides a separate orientation check. It lies 28.87 m from the pivot, about 0.31 m off the facade normal.

[Denver Architecture Foundation](https://denverarchitecture.org/site/union-station/) describes the 1914 center, original wings, decorative program and 17th Street alignment. Its overall 880 ft description and the [station history](https://www.denverunionstation.com/about/our-history/)’s 500 ft figure for the original depot differ in scope. This study follows the mapped roof sections above. The [front view](https://commons.wikimedia.org/wiki/File:Denver_union_station.jpg) and [roof view](https://commons.wikimedia.org/wiki/File:Denver_Union_Station_Panorama,_July_2014.jpg) informed proportions only. Window spacing, dormer counts, clock and lettering sizes, stonework and colors are artistic estimates.

## Integration priorities

1. Check the skyline and marquee from the project's 17th Street approach. Confirm wing limits and remove any overlap with existing building shells before placement.
2. Reconcile plaza elevation, entry thresholds, canopy clearance and pedestrian routes against current game geometry. The doors and glass are solid visual stand-ins.
3. Review material response and sign brightness under actual game lighting. Interior, track-side details, plaza furniture, collision and navigation are outside this facade study.
