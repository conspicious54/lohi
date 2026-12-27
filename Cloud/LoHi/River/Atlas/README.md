# South Platte route atlas

Run the following from this directory with Python 3.10+, Shapely 2.1+ and Node 20+. Use a new output filename. The compact build uses the study routes, the Commons tree inventory, deck and ramp anchors available in this branch.

```sh
node test_intake.js
node test_compare.js
python3 -B build.py --out Trails.html
```

For the complete background, supply a matching [Denver survey](../../Survey/README.md) folder containing DistrictXY.json with `--survey <folder>`. Add `--street <path-to-Corridor.json>` from the separate Platte Street branch for mapped building outlines. The two background options are independent.

Open the resulting HTML locally. Choose one of 27 routes in four regions. Drag to pan, zoom with the wheel or buttons, reverse direction, and use the slider to follow a distance along the line. The seven field checks distinguish endpoint separations from overlaps or offsets. Their markers do not join paths. The route lengths include repeated segments and are unsuitable for estimating total unique network length.

The optional [local comparison](intake.md) keeps a single file in memory. The viewer samples the survey at evenly spaced midpoints no more than 2 m apart and measures horizontal distance to the nearest imported segment. It reports the portion within 3 m and can jump to contiguous runs of unmatched samples. A route above a trail, including a bridge, can match in this view. Neither a match nor an imported annotation proves the route is usable in Unreal. Clear the overlay to release the imported lines. No network requests or data storage are required.
