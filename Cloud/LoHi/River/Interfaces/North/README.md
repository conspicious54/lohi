# Northern handoffs at 19th Street

**Hold both connections.** The [Central routes](../../Central/README.md) and [North extract](../../North/README.md) meet at their two named junctions. The exported Commons and Cuernavaca pavement meshes do not touch. The missing lengths below refer only to these two exports. Existing game geometry requires a separate inventory.

| Route | What the exported surfaces cover | Next geometry check |
| --- | --- | --- |
| East | The [Commons](../../Commons/README.md) cut at U 420 leaves 20.462 m of 424 uncovered before the 19th Street landing. Another 213.592 m on 2871, 4329 and 4330 brings the missing total to 234.054 m. | Fit the full diagonal Commons boundary. A flat continuation at its center leaves 1.190 m² missing and double-covers 1.206 m². At 4330 → 4333 the two surveyed widths match at 3.6576 m. Share the actual Cuernavaca cap vertices after refitting grade. |
| West | From ramp toe 6127, the two exports omit 193.938 m along 2869a and 4334, excluding their separate 0.1444 m survey break. Cuernavaca already covers 1.518 m of 4334 and all 79.239 m of 4417. | Fit at 4334 → 4417. Preserve branch 4418. Trim the polygon to the fork and taper the approach from 3.6576 to 3.048 m. Stopping at first centerline contact misses 1.618 m². Extending to the fork center overlaps 3.935 m². Rebuilding 4417 would duplicate 241.451 m². |

Keep the 4417 → 4419 junction inside Cuernavaca. The last 5.100 m of 4419 stop short of the survey endpoint at reserved outfall 422. Keep the upper crossing over 398 separate. At 19th, hold the 9.366 m break between 6127 and 6128. The plan crossing between 2872 and lower trail 2869 cannot establish a vertical transfer. The staged [Ramp19](../../Ramp19/README.md) bike anchors differ from city ramp and east landing positions by 162.19 and 160.75 m in the survey frame. Preserve the existing game alignment.

## Vertical controls

[Summary.json](Summary.json) compares the serialized HALL triangles with their own USGS tile and nearest GroundReview bare-earth stations. Team C stores district centimetres relative to 1,570 m. The reported heights restore that offset. Commons uses a flat 0.042 m display lift. Central supplies no Z. No game vertical registration or step height follows from these values.

| Start of next 10 m | Team C surface | Team C terrain | GroundReview | Mean grade | Peak absolute along / across |
| --- | ---: | ---: | ---: | ---: | ---: |
| East 4333 | 1574.186 m | 1574.188 m | 1574.186 m | +0.80% | 1.86% / 0.03% |
| West 4417 | 1577.868 m | 1577.823 m | 1577.834 m | −1.30% | 5.01% / 1.04% |
| West 4419 | 1574.330 m | 1574.351 m | 1574.366 m | −0.65% | 2.64% / 0.02% |

GroundReview marks 4333 and 4419 as near structures. The 4417 station lies 0.070 m from the junction. Terrain can pass under a bridge. The checker resolves actual crossed triangle gradients along each trail chord. Width sections at 0.1, 1, 2, 5 and 10 m include any joined fork pavement. They do not establish clearance. Test both directions, slopes, decks, rails and collision in the staged game before enabling access.

## Reproduce offline

Use Python 3.10+, NumPy, Pillow, Shapely 2.1+ and Matplotlib for the optional figure. Run from Cloud/LoHi/River/Interfaces/North in a review copy. Set the variables below to local file paths. Inputs are the rebuilt Commons.glb, the reviewed Cuernavaca Walk.hall, its 675 × 437 floating-point 3DEP TIFF, GroundReview/Ground.csv and the archived Survey directory. The script reads these inputs without executing either team's generators. It updates Summary.json and writes North.png locally.

```sh
python3 -B handoff.py ../.. "$COMMONS_GLB" "$WALK_HALL" "$DEM_TIFF" "$GROUND_CSV" --district "$SURVEY/DistrictXY.json" --plot
```

The district check compares 12 line geometries and width attributes from the archived [Denver survey](../../../Survey/README.md). The GLB check uses only Paved walks and Natural surface 229. The HALL reader requires one 35-byte vertex section. Both pavement tests union projected triangles, allowing less than 0.001 m² total face-area excess in each export. The rectangular extension and centerline-trim comparisons are hypothetical stress tests. No new pavement, replay or navigation geometry is generated.
