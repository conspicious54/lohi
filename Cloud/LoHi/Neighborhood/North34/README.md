# West 34th Avenue north frontage

Nine closed building shells extend the [West34 study](../README.md) across the street between N Wyandot and N Vallejo. They cover **1,964.51 m²** with recorded heights from **4.27 to 16.76 m**. Building 51691 retains the full curve of its bay. The smallest gap between outlines is **0.261 m**, between 51673 and 51674. Inspect that seam against the current game geometry before attempting placement.

![North frontage and previously studied outlines](Plan.svg)

## Evidence and choices

- [Denver Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) supplies the [38-record extract](outlines.json), including the public query URL. The [Survey clip](context.json) contains seven [street centerlines](../../Survey/Source/Streets_metadata.json) and twelve [2015 tree observations](../../Survey/Source/Trees_metadata.json). Credit goes to the City and County of Denver. The data is provided as is for reference. It is unsuitable for engineering use.
- [Selection](block.py) checks unique IDs and the three prior records against [city.json](../Review/city.json). It excludes 50629, 50689 and 50691, then selects whole outlines between the intersections whose southern edge lies 8–22 m north of the 34th Avenue centerline. The city footprints in orange include all of 50691, which the earlier model only partially used. No current Unreal inventory was available to check additional duplicates.
- Blender uses east, north and up in metres. GLB uses east, up and south. For GLB coordinates `(x,y,z)`, district XY is `(x−370,z−457)`. Ground offsets are `(GROUND_ELE−5300) × 0.3048` m. Building height is `BLDG_HEIGH × 0.3048` m. The 5,300 ft reference preserves local elevation differences and has no verified relationship to game terrain.
- Flat roofs, storey counts, colours, recessed windows and closed doors are interpretations. The GLB contains only the nine shells. The stepped base, street, markings and tree forms appear only in the render. Verify current site conditions, grade, collision, sidewalk routes and visibility in-engine before integration.

## Reproduce offline

Run from this folder with Python 3.10+, NumPy and Shapely 2 from the [project requirements](../../requirements.txt). Blender 4.3.2 was used for export and reload. Omit `--render` for geometry only.

```sh
python3 -B test_north.py
python3 -B verify.py
python3 -B plan.py > review.svg
blender -b --factory-startup --python-exit-code 1 -P build.py -- output --render
python3 -B verify.py --glb output/North34.glb
blender -b --factory-startup --python-exit-code 1 -P reimport.py -- output/North34.glb
```

The [audit](audit.json) records **203 outline vertices** and **22,228 triangles**. The verifier reads GLB positions, normals, indices and IDs independently, checks paired edges and signed volume, and compares both caps with the projected outlines. Each cap must preserve every vertex rounded to a millimetre and differ by less than 0.001 m². These tolerances measure serialization error. Survey accuracy is independent. Blender reload checks each shell for intersections between triangles without shared vertices. The regression suite also rejects duplicate or changed prior records, missing or reversed triangles and shifted geometry.

The optional [denoising pass](../../Pipeline/finish.py) uses Open Image Denoise on the raw Cycles PNG. To refresh the public extracts separately, first regenerate the [Survey files](../../Survey/README.md), then run `python3 -B source.py ../.. new-snapshot`. This one network step uses the original [City34 projection](../Review/City34.py) and writes to a new directory for comparison.
