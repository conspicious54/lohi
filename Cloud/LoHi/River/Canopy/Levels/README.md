# Commons Park tree levels of detail

[Near](../README.md) is the existing detailed layer. The reducer creates two alternative GLBs for the same 271 historical sites. **Select one mesh per site.** Each GLB contains only trees. Retain the vertex colours when importing and use the same Commons transform as the detailed layer.

| Whole layer | Triangles | Reduction | Materials | Primitives | Median silhouette overlap |
|---|---:|---:|---:|---:|---:|
| Near | 400,972 | — | 60 | 1,355 | Reference |
| Middle | 158,780 | 60.40% | 1 | 271 | 97.42% |
| Far | 47,994 | 88.03% | 1 | 271 | 90.53% |

## Trail 420 sightline

The [matched camera](views.py) uses a 27 mm lens and a 1600 × 900 frame. The [example selector](sightline.py) uses Near at a projected box height of at least 450 pixels and Middle from 180 pixels. Smaller trees use Far. The frame includes 26 candidate trees by conservative box testing. At those thresholds, eight use Near, thirteen Middle and five Far. The mixed render also uses Far outside the camera for shadow casting.

| Candidate trees in frame | Triangles | Primitives |
|---|---:|---:|
| All Near | 38,848 | 130 |
| Mixed | 20,396 | 58 |
| All Middle | 15,008 | 26 |
| All Far | 5,208 | 26 |

Primitives estimate draw calls if each primitive is submitted once. Visibility, batching, shadow passes and renderer choices affect actual counts. Loading all three sets increases memory use. These thresholds demonstrate one view. Profile in the engine and check transitions during motion before choosing switching distances or hysteresis.

## What survives

- The [reducer](reduce.py) welds the detailed positions to recover individual solids. It preserves stem bases and central branches, groups foliage by spatial proximity and samples directional extrema to construct convex hulls. Extra vertical separation preserves conifer tiers. Honey locusts retain additional crown groups. A single shared material reads linear `COLOR_0` from the original tree palette. No terrain or routes are included.
- The [checks](audit.json) compare GLB origins, species metadata, every ground triangle across 366 stem bases and all six bounds of each tree. They also test normals, indices, colours and 1,084 silhouette masks per level. The masks rasterize each tree at 124 pixels tall from four side directions 45° apart. Overlap is intersection over union against Near. The fifth percentile was 95.51% for Middle and 85.20% for Far. Interior gaps, sparse twigs and colour transitions can still change. In particular, Far simplifies pine tiers and merges crown lobes.
- The [parent path screen](../verify.py) clips low geometry at 2.7 m above the flat pavement. All three levels have zero low hull contacts and the same five sites within 1 m of a path. The smallest gap is 0.687 m at site 12107 by path 224. The largest decrease elsewhere is 0.613 m at 11760 on Far. Full-height path projections include 18 trees for Near and Middle and 17 for Far. Cottonwood 12233 loses its projected overhang on Far. Use the detailed trees for placement review and retest clearance in the active scene.
- Historical inventory, proxy geometry and [source terms](../../Commons/Provenance.json) carry over from the [parent study](../README.md). This pass changes no game assets or runtime settings.

## Reproduce

Use Python 3.10+ with NumPy, Shapely 2.1+, Pillow and SciPy. The recorded run used Python 3.12, SciPy 1.17.0, NumPy 2.3.5, Pillow 13 and Blender 4.3.2. Run from this folder. The first test needs only the checked-in source and Python dependencies. The reducer and renderer require fresh destination folders.

```sh
python3 -B test_levels.py
blender -b --factory-startup --python-exit-code 1 -P ../build.py -- detailed
python3 -B reduce.py detailed/Canopy.glb levels
python3 -B validate.py detailed/Canopy.glb levels
python3 -B sightline.py detailed/Canopy.glb levels
```

The view comparison also needs the [Commons scene](../../Commons/README.md). The archived PNGs use the optional [denoising pass](../../../Pipeline/finish.py) before the gallery is generated. The gallery embeds all four PNGs and can be opened offline.

```sh
blender -b --factory-startup --python-exit-code 1 -P views.py -- ../../Commons/Commons.blend detailed/Canopy.glb levels frames
python3 -B review.py detailed/Canopy.glb levels frames
```
