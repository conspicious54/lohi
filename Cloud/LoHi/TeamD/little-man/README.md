# Little Man Ice Cream · 2620 16th Street

**Cloud exterior study of Denver building 38776. Hold for the integration coordinator.** The live inventory, terrain, existing kiosk art and collision are unavailable here. No installation is cleared. This source generates an isolated, walk-up milk can and a bounded portion of its queue plaza.

## Site and evidence

The [LoHi venue listing](https://www.milehighonthecheap.com/venue/little-man-ice-cream-at-lohi-aka-the-can/) gives the public address. Denver labels the host parcel **1575 Boulder St**. The nearly circular 17.40 m² outline and its position on the plaza identify the kiosk within that larger parcel. The target is just **38776**, with the other buildings excluded.

| Evidence | Use |
| --- | --- |
| [Denver Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) and [parcel polygons](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) | Center, 4.70 m nominal drum diameter, 30 ft height, 5,247 ft ground field, lot boundary and neighboring footprints. Only the largest exterior ring per ID is used. The Linger proxy fills its court and omits the smaller inset roof. |
| [Denver Street Centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1) | Street proximity check for 16th, W 30th and N Tejon. The two 10 m street strips visible in context are illustrative. |
| [May 2020 approach](https://www.denverpost.com/wp-content/uploads/2020/05/TDP-L-open-ice-cream-RJS-08823.jpg), [March 2020 service windows](https://www.denverpost.com/wp-content/uploads/2020/03/TDP-L-CORONAVIRUS-AAO-_7AO6094xxx.jpg) and [side view](https://www.denverpost.com/wp-content/uploads/2020/03/TDP-L-CORONAVIRUS-AAO-_7AO6053xxx.jpg), The Denver Post | Spun-metal silhouette, curved black type, red and cream scallops, steel ledges, queue chains, fencing and orange parasols. |
| [Linger gallery](https://www.atlasobscura.com/places/linger-eatuaries) and [Edible Beats rooftop](https://ediblebeats.com/wp-content/uploads/2024/07/linger-slide02-restaurant-exterior-signage-eatuaries.jpg) | Sign orientation relative to the brick wall, lid, handle and plaza string-light cues. |
| [USGS Colorado DRCOG 2020 lidar](https://usgs-lidar-public.s3.amazonaws.com/CO_DRCOG_2_2020/ept.json) | Independent indication of grade changes and approximate roof height. No terrain mesh or absolute elevation is baked. |

The [site excerpt](site.json) contains rounded, projected geometry and selected structural fields from the City and County of Denver. Denver supplies data as is, without warranty, at the user's risk and for non-engineering use. See the linked source terms. The [read-only online check](records.py) lists the exact layer names, filters and transforms. Its 2 mm tolerance checks rounding against the same source. It says nothing about real-world survey accuracy.

The lid, rolled collar, pressed handles, wrapped lettering, open serving bays, awnings, crew door and furnishings are original geometry. The lettering uses typeset DejaVu Serif. Photo references guide appearance only. Exact orientation, bay spacing, counter contents, flavor cards, equipment, furniture and paving limits are interpretations. The assumed sign faces 8° north of east. The five counter axes span −34° through 134° at 42° intervals. The crew door is closed. The public path ends at the counters.

## Placement and grade

Use the district reference 39.76018° N, 105.0093008° W, with 111,320 m per latitude degree and longitude scaled by the cosine of the reference latitude. The can center is approximately **39.75945608° N, 105.01107269° W**, or district **(−151.629, 80.587)** metres east and south.

- Blender local coordinates are east, north and up in metres. For point (x, y, z), district east is −151.629 + x and south is 80.587 − y. GLB uses local east, up, south. Establish the actual grade before converting to game centimetres.
- The study surface is z = 0 with 4 mm recesses at pavement joints. The base extends down 84 mm. The highest cap is at 9.144 m. The proposal spans district east −156.529 to −146.149 and south 71.537 to 86.047 m.
- A limited point sample from USGS EPT levels 7–11 had a maximum return of 1,608.526 m within 2.35 m of the center. In the northeast quadrant between radii 2.85 and 4.5 m, 73 returns had a lower quartile of 1,599.540 m. That suggests about 8.99 m of relief. The chosen height follows Denver's 30 ft field. Individual southeast edge returns fell below 1,599 m. Check the real steps, retaining edge and approach grade before fitting the flat slab. No accessible slope or sidewalk connection is established here.

## Reproduce in a fresh output directory

From the repository root, use Blender 4.3.2 with its glTF add-on, DejaVu Serif and Python 3.10+ with NumPy and Shapely 2. Supply `--font /path/to/DejaVuSerif.ttf` if the standard Linux font path is unavailable.

```sh
source_dir=Cloud/LoHi/TeamD/little-man
out="$(mktemp -d)/review"
blender -b -t 2 --factory-startup --python-exit-code 1 -P "$source_dir/study.py" -- "$out" --width 1024 --samples 8
python3 -B "$source_dir/audit.py" "$out/LittleMan.glb"
python3 -B "$source_dir/records.py"
```

Only the last command uses the network. The build refuses an existing destination. Use `--skip-renders` to run just the build and reload checks or `--views Approach Queue` for a subset. The output stays outside source control. The [pipeline finish tool](../../Pipeline/finish.py) with Pillow and oidn 0.2.1 can denoise each raw PNG to a different file.

The **before** view extrudes Denver's kiosk outline to 30 ft on a flat plane. It is a geometric reference, with no claim about current game quality. The **after** view swaps that one mass for the study. Both use identical lighting and cameras with separate neutral context. Approach and Queue use 1.64 m eye height. Overhead is north-up. The Blender file keeps the comparison mass hidden and the context separate. Only the eight proposal meshes and their base materials are in the GLB. Procedural surface wear is a Blender preview effect.

## Review results

- The proposal has **45,462 triangles**. [study.py](study.py) reopens both files and checks triangle counts. [audit.py](audit.py) reads the exported GLB directly, checking geometry counts, indices, finite coordinates, unit normals, nonzero area and winding against stored normals.
- The nominal drum base and Denver outline have **99.606% intersection over union**. This measures fit to the design input and excludes the plaza, overhangs and height.
- The convex hull of all proposal vertices stays **0.436 m** inside the parcel. Separation from the four adjacent plan outlines is 0.749 m to 1319124, 3.239 m to 38703, 3.019 m to 38625 and 7.580 m to 38961. The 16th Street centerline is 12.973 m away. Centerline distance cannot establish curb clearance.
- Five continuous route sweeps from the inside of the northeast gate to the counters use a 0.38 m radius and 2.20 m height. The minimum measured centerline clearance is 0.480 m. Each buffered route lies over exported pavement. The short crossing of the gate itself has 1.369 m obstacle clearance, with outside support untested. The check projects every overlapping non-pavement triangle in the height band, including vertical faces. A control path into the drum must fail clearance. This covers static geometry on a level pad and excludes engine collision, crowd behavior and accessibility certification.
- A separate probe verifies a clear 0.80 m wide opening at each bay from 1.36 to 1.89 m above the pad and 2.16 to 3.13 m from the center. Temporary fault tests correctly rejected an off-parcel mesh, unsupported route, queue barrier and closed window.

## Coordinator checks before any installation

1. Inspect the live inventory, current map ownership, completed landmarks and loaded instances. Stop if the kiosk or court is already finished or owned elsewhere. Do not remove generic scenery by a rectangular cut.
2. Check district transforms, terrain, grade breaks, possible steps, existing sidewalk, utility boxes, trees, lighting, neighboring walls and the two small eastern footprints. Resolve the southeast edge and preserve Linger and the adjacent commercial frontage.
3. On an isolated project copy, inspect two-sided fabric and lettering, material cost, lighting, LOD and simplified collision. Sweep the actual player capsule and test navigation, queues, approach, exit and overhead views in Unreal.
4. Compare matched engine views and replay the public route. Verify the Highland Bridge landing, roads, moving traffic and Line 28 remain unchanged. This study supplies no route edits, game asset replacements, map progress updates or deployment.
