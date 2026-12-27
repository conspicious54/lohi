# City of Cuernavaca Park and the north bend

The study builds **4,435.330 m of pavement in nine separate components**. The first priority was the park circulation that the six reference rides leave out. Another 23 mapped links contribute 1,129.534 m of the total after trimming approaches. These include the 4417–4418 link to D-5, the interior return via 4432–4435 and east-side 4331–4421. The two banks stay separate.

| Where | Modeled connection or stop |
| --- | --- |
| Park loop | Preserve bank paths 4417–4419 and 4333–4424 through their respective shared endpoints. Stop the upper approaches before bridges 397 and 398. Omit 4332 entirely. The mapped 613.236 m reference loop requires the existing decks. |
| East bank | Connect 2873 and 2875 to 2874 only at the two surveyed transfers. At (1176.278, −283.843) the only walking surface is 2874b below 290. Both halves of 2876 stop before the deck. |
| Outfalls | Reserve polygons 422, 1367 and 1368. Stop each affected line half a path width plus 0.10 m before the polygon. Preserve the downstream survey clip at X 1822.812. |
| D-5 | The 12.823 m endpoint gap and both possible Rockmont curb pairs remain disconnected. Path 1818 also crosses N Inca Street 355467 outside every mapped bridge footprint. Hold a 6 m street buffer there plus the approach setback. The distant turnaround stays isolated. |

## Private rebuild

Run from this directory in the main repository's Python environment with **Shapely 2.1+**, NumPy and Pillow. Use the [survey](../../Survey/README.md) archive with `DistrictXY.json` and `Review.csv`. Set the shell variable `survey` to the archive directory to use those local files. If unset, these commands rebuild a temporary copy from live records, which can change. The [North extract](https://github.com/conspicious54/lohi/blob/b57ef7d5332ad14c2ae656072c00782a46bc1704/Cloud/LoHi/River/North/README.md) is pinned to the reviewed riverfront snapshot. Fetch that branch into the clone first if necessary.

```sh
work=$(mktemp -d)
if [ -z "${survey:-}" ]
then
    survey="$work/Survey"
    cp -R ../../Survey "$survey"
    (cd "$survey" && python3 -B fetch.py && python3 -B build.py)
fi
git show b57ef7d5332ad14c2ae656072c00782a46bc1704:Cloud/LoHi/River/North/North.json > "$work/North.json"
python3 -B build.py "$survey" "$work/North.json" "$work/dem.tif" "$work/mesh"
python3 -B verify.py "$survey" "$work/North.json" "$work/dem.tif" "$work/mesh"
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py -- "$work/mesh" "$work/views"
```

Use a new mesh folder for every run. The builder downloads the elevation tile if absent. Keep survey files, rasters, meshes, placement records and the four Blender views private. Only `Walk.hall` is a proposed walking surface. Banks, water, edge faces, ramp handrails and low planting are separate visual studies. This workflow performs no game import.

## What the checks establish

* The serialized HALL pavement has 5,798 triangles, 24 shared endpoint junctions and 49 continuous pieces. Triangle coverage matches the endpoint graph. The checker tests both directions with 9,477 center samples each way, plus both edges of every segment at intervals up to 0.5 m. The narrowest tested band is 2.3884 m, allowing 25 mm per side inside the recorded width.
* Peak sampled grade is 5.948%. The face gradients projected onto the nearest trail axes reach 5.919% lengthwise and 1.810% transversely. This is a fitted study. Smoothing and limiting grade adjust pavement vertices by up to 1.311 m from the DEM. Refit against game terrain at all junctions.
* Checks cover face area and winding, unsupported road and river crossings, and terrain intrusion using extrema on overlapping triangles. The minimum overlap separation is 15 mm. The projected rail and low vegetation triangles stay more than 0.20 m off the pavement.
* Six cottonwood candidates use the existing Grove0/1/2 variants. The private headerless `Cuernavaca.trees` rows contain variant, district X/Y/Z in centimetres, scale and yaw in degrees. `Cuernavaca-sites.json` maps one-based lines to inventory records and lists 191 holds. Display scale uses the historic diameter bin. Positions are grounded on exported bank faces. With a 0.24 m nominal trunk radius times scale, the minimum modeled pavement clearance is 5.056 m. No trees or bare trunks are baked into the HALL meshes or Blender views.

## Evidence and limits

The 27 December 2026 [City and County of Denver survey sources](../../Survey/README.md#sources-and-reproducibility) provide path centerlines, concrete widths, structure and street overlaps, park 273, screened inventory sites and habitat. Denver data is supplied as-is for planning and cartography. District X is east and Y south from (39.76018°, −105.0093008°). Blender reflects Y. The HALL output uses centimetres with Z up.

[USGS 3DEP](https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer) supplies a floating-point terrain tile sampled at roughly 2 m intervals. Subtract 1,570 m for the local display datum. The hydrographic margin follows the survey's USGS NHD polygon. Water level is a downstream-smoothed approximation from interior DEM samples. Denver habitat polygons 700–702 record silt/clay margins. Those polygons plus 699 and 1804 guide 2,069 low shrub and grass clusters. The cluster locations within each polygon are illustrative.

Denver classifies 2873, 2875 and 2876 as access ramps. The proposed handrail runs have a 0.923 m grip top and 46 mm diameter, informed by the [U.S. Access Board ramp guide](https://www.access-board.gov/ada/guides/chapter-4-ramps-and-curb-ramps/). The rail locations and finish are design choices. Neither a field survey nor accessibility certification is implied.

## Unreal checks still required

1. Compare against existing game coordinates and staged lane 8 before fitting Z. Protect sectors 12–15. Match the endpoints at 4419 and 4333 to the existing routes without changing central Commons.
2. Walk both directions with saving disabled. Sweep the actual capsule and camera through the ramp forks, bridge approaches, outfall stops and underpasses, including 604, 747, 776, 790, 791, 808 and 843. Check landing heights, crossfall, effective widths between rails, step limits, river-edge falls, collision and navmesh. Keep the lower route independent under 290.
3. Check the two Rockmont curb pairs and N Inca for road height, sightlines, traffic and crossing support. Keep all three disabled until verified. No navigation links should span missing decks or outfalls.
4. Reconcile inventory candidates with existing foliage by site and position. Refit ground heights and inspect actual crown and camera clearance. Use matching trunks only when their Grove assets are loaded. Check trunk collision separately and keep foliage collision and navigation disabled.
