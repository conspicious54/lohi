# Commons Park · from 16th toward 19th

[Route geometry](Routes.json) · [Recorded mesh checks](MeshChecks.json) · [Build the endpoint](../Spur421/README.md)

The north reach study covers Commons U 21–420 m. **Keep the end of path 421 separate from 233.** Denver's [ParkArt plan](https://www.denvergov.org/media/gis/WebDocs/Parks/ParkArt_Commons%20Park.pdf) shows a flared turnaround. The centerlines end 10.35 m apart. Adding the approximate 61.09 m² pad, including its overlap with the approach, still leaves 2.63 m to the edge of 233. This model includes that pad. Do not place a second copy on it.

## What the geometry contains

- 25 Denver path records totaling 1,714.67 m in the crop, with 15 junctions. Widths use Denver's 3, 5, 6, 8, 10 and 16 ft attributes. Path 229 is natural surface. The joined footprint includes 4,032.08 m² of walking surface.
- 271 separately editable tree objects linked by site ID to the screened inventory. They include 99 ponderosa pines, 57 oaks, 33 cottonwoods and 31 honey locusts. Survey dates range from 2014 to 2023. Crown sizes, colors and tree heights are illustrative.
- The river follows the USGS plan outline. Denver habitat polygons informed the grass, willow and rabbitbrush zones. The narrow ground tie to the water, riprap positions, pavement joints, water effects and plinth are visual aids.

[Checks.json](Checks.json) reports 14,627 center and near-edge probes in the geometric layout. [MeshChecks.json](MeshChecks.json) independently checks the GLB, including all 271 tree origins, 116,203 triangles and 3,435 centerline probes. The viewer follows [1,734 route targets](WalkTargets.csv) over 2,060.15 m including returns. All five horizontal traces fit the exported mesh. The narrowest lateral margin is 0.41 m on 419. The browser layout and all route selectors passed at 390 and 1050 px.

## Integration boundary

This is a flat study. The game may already include portions of these paths, especially toward Little Raven. Check the active path and tree inventories before selecting replacements. Use [Routes.json](Routes.json) and [Trees.json](Trees.json) as comparison coordinates. Preserve existing entrances, bridge approaches and traffic. Match local heights at every join and check actual pedestrian and bike clearance in Unreal. The CSV omits Z intentionally. **No live assets were changed or replayed.**

Blender uses (U − 220, 335 − V, display height). The GLB uses (U − 220, display height, V − 335). All units are metres. District X = 0.402 + (U + V)/√2 and Y = 205.975 + (V − U)/√2. The 42 mm pavement lift and 700 mm channel drop are display offsets only.

## Rebuild

The full archive includes the layers for an offline Blender rebuild. In the source repository first [rebuild the survey](../../Survey/README.md) and generate the layers with the first command. Use a fresh working copy because the generators replace their own outputs. The first command recomputes the layers from the archived LoHiCloud Survey. Python checks use NumPy and Shapely 2.1 or later.

```sh
python3 build.py /path/to/Survey
blender -b -t 2 --python-exit-code 1 -P render.py
python3 verify.py --export
blender -b Commons.blend -P project.py
python3 viewer.py
```

The render writes Raw.png and RawDetail.png. The archived Commons.png and Spur421.png were finished with Open Image Denoise. To update the viewer with a new image, save that view as Commons.png before running viewer.py.

Sources include City and County of Denver [trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd), [trees](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b), [habitats](https://www.arcgis.com/home/item.html?id=21e0b05bf43f4121a765cedf76a1d1bd), [parks](https://www.arcgis.com/home/item.html?id=e752556524024fbfac700b35f33c0f2c), the 2021 ParkArt map and [USGS hydrography](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7). [Source terms](Provenance.json) apply. These records are historical references for a game scene.
