# Commons Park tree replacement study

This layer replaces the 271 tree proxies in an isolated copy of the [Commons Park scene](../Commons/README.md). Each site remains independently editable at its original U,V position. **Use the Blender collection or the GLB once.** Hide the original tree collection before comparing them. The exports contain only trees and leave the paths, river, ground and park furnishings to the original scene.

The riverbank view contrasts open ponderosa boughs with upright cottonwoods. The meadow view includes the three-stem cottonwood at site 11920 and the looser crowns of the honey locusts. Both comparisons hold the camera, ground, light and render settings constant.

## Evidence and interpretation

- [Denver's historical tree inventory](https://www.arcgis.com/home/item.html?id=f90e355dd3874744a25c30fd2ddfd45b) matches the [Commons records](../Commons/Trees.json) on all 271 site IDs, species labels, coordinates, diameter classes and dates via the [Survey](../../Survey/README.md). Credit goes to the City and County of Denver. [Source terms](../Commons/Provenance.json) apply. Of these records, 252 date to 2014. The latest observation is from 2023.
- The extra [stem data](stems.json) gives 366 stems in total. Twenty-eight sites have multiple stems. Site 11883 is a chokecherry in the 24–30 class with nine stems. Its size class alone would give a misleading single trunk. The 18 generic cottonwood labels stay generic.
- [Tree forms](forms.py) group 29 labels into 12 silhouettes. Heights use a design reference per form, scaled by the diameter-class midpoint relative to 15 and an exponent of 0.49, with deterministic variation by site ID. We assume inches for trunk diameter, divide radius by the square root of stem count for an equal-area split and flare the base. Angles, forks, colours, sizes, crown reach and stem spacing are illustrative. No growth is extrapolated. Branch solids overlap at forks.
- Blender coordinates are `(U−220,335−V,height)` m. GLB coordinates are `(U−220,height,V−335)` m. Ground is flat at zero. Site IDs are stored as strings.

## Path review

The [audit](audit.json) evaluates actual exported triangles against 25 width-buffered routes and the flared end of 421. The low screen clips edges at 2.7 m above the display pavement and takes the convex hull below that plane. It can include empty spaces between limbs. The full-height screen projects individual faces. Any overlap at height may simply be shade.

| Tree measure | Original | First pass | Revised |
|---|---:|---:|---:|
| Sites projecting over a path at any height | 31 | 18 | 18 |
| Low envelopes touching a path | 1 | 1 | 0 |
| Low envelopes less than 1 m from a path | 3 | 8 | 5 |
| Tree triangles | 57,736 | 400,972 | 400,972 |

A vertical adjustment raised the intermediate branches at sites 11692, 12134 and 12140 by up to 0.8, 0.4 and 0.6 m respectively, holding roots and treetops fixed. The clipped route buffers cover 4,031.71 m². The original paths were buffered before clipping and snapped to a 2 mm grid, covering 4,032.08 m². A separate check against those triangulated surfaces confirmed the same overlap and proximity categories.

**Inspect sites 12107 on 224, 12214 on 233, 11989 on 131, and 11964 and 11915 on 420.** The smallest modeled low-envelope gap is 0.687 m. The flat study cannot establish current clearance, sightlines, wind motion, grade or collisions. Review the active scene and plan levels of detail before runtime use. The new layer has nearly seven times the original tree triangles.

## Reproduce

Run from this folder with Python 3.10+, NumPy, Shapely 2.1+ and Blender 4.3.2. The first three commands need only the checked-in sources and dependencies. The exported Blender file is a collection library. Append **Collection → Commons canopy**. The verifier checks positions, labels, mesh counts, normals, root disks and path proximity.

```sh
python3 -B test_canopy.py
blender -b --factory-startup --python-exit-code 1 -P build.py -- output
python3 -B verify.py output/Canopy.glb
```

For paired views and extra checks, rebuild the Survey and Commons in a separate working copy using the linked instructions. The following commands read the sibling scene and write the comparison to the output folder. The archived views use the optional [Open Image Denoise pass](../../Pipeline/finish.py) on each PNG before assembling the comparison.

```sh
python3 -B inventory.py ../../Survey
python3 -B verify.py ../Commons/Commons.glb --original --layers ../Commons/Layers.json
python3 -B verify.py output/Canopy.glb --layers ../Commons/Layers.json
blender -b --factory-startup --python-exit-code 1 -P build.py -- output --reuse --compare
python3 -B review.py output
```

To reproduce the intermediate screen, build in another output folder with `--no-lift` and verify that GLB with `--first-pass`.
