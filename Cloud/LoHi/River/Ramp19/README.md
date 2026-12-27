# 19th Street bicycle ramp

**Test the restart after the square turn first.** The recovered no-save pilot accepts a stop less than 26 cm from the corner. With wheels 54 cm from the center and a 64 cm lane radius, a rider can stop legally and then have the rear wheel outside the lane when pedaling resumes. This is a reproducible geometric risk in the staged test logic. A live failure has not been established.

[Inspect test cases](restart.csv) · [Open all computed results](results.json)

## Reproduction in Commons coordinates

The corner is U 289, V 194.45. The following examples begin 21.6 cm from it. Both have their center and both wheels inside the lane on arrival. Restart with a 3 cm step aimed directly at the next recorded anchor.

| Direction | Stopped U, V (m) | Next anchor U, V (m) | Rear distance from lane line | Over the 64 cm limit |
|---|---|---|---:|---:|
| West to east | 288.88, 194.27 | 289, 197 | 68.95 cm | 4.95 cm |
| East to west | 289.18, 194.57 | 283.5, 194.45 | 68.99 cm | 4.99 cm |

At the corner itself, rear distance is 51 cm for that step. For either offset above, a 12 cm step also passes the planar check. Small first movements are the case to reproduce. The original free-ride park ends at U 283, so the pivot needs the extended lane enabled.

## Candidate for an isolated replay build

[ShiftAim.inl](ShiftAim.inl) moves the **replay pilot’s target** 18 cm inward on both axes to U 288.82, V 194.63. It preserves the actual lane, 26 cm stopping tolerance, 18 cm brake buffer, original target distance, floor queries and collision rules. A smaller acceptance radius alone risks braking before the pilot reaches its target. The change steers future stops toward the inside of the bend. It cannot rescue a bike already stopped at an outside position, and does not change manual gameplay.

For the recovered version of `CycleReachCheck`, include this fragment inside first-frame setup immediately **after** calculating `TargetLength` from the original course. Confirm the current course includes the 19th Street route in each direction and its adjacent anchors before using it. No sector number is assumed. The fragment requires both `-LoHiNoSave` and `-LoHi19InsideAim`. It guards the pivot by location, height and adjacent directions. A newly resampled course may skip the guard. Check the resulting course target before comparing runs.

| First step | Baseline outside, each direction | Shifted target outside, each direction |
|---|---:|---:|
| 1 mm | 378 / 1,527 | 0 / 2,109 |
| 3 cm | 284 / 1,527 | 0 / 2,109 |
| 6 cm | 195 / 1,527 | 0 / 2,109 |
| 12 cm | 51 / 1,527 | 0 / 2,109 |

These are counts for the nominal heading on a 1 cm grid inside each aim point’s 26 cm acceptance disk. The disks move with the target. The baseline excludes 582 of 2,109 positions where at least one wheel already lies outside on arrival. All shifted arrival positions pass. Including heading errors of −4°, 0° and +4° produced zero misses in 50,616 shifted cases. The same error is applied to arrival and departure. The grid is a stress test and does not estimate the frequency of actual stops.

## What to verify in the game

1. Run the original and shifted no-save pilots at 30 and 60 Hz, both directions. Check approach, full stop, turn, first 12 cm and successful dismount. Keep the unchanged course-length check. Record first stride, steering, velocity, center, wheel positions, and which bound or collision test returns false. Check the two offset cases above separately from ordinary pilot runs.
2. Verify the west fork at U 230, V 218.415, the ramp toe around U 234–236 and the return to the walking line by U 244. Review exposed rail height after the reported 309 mm maximum rise over old targets and vegetation on the through trail near U 249. The staged static lateral variation of 76 mm leaves 14 mm against its 90 mm test threshold.
3. At U 289, V 202.882, the interpolated upper and lower surfaces differ by about 2.96 m. Verify both levels separately and reject an accidental transfer between deck and underpass. This difference is between surface anchors and excludes deck thickness. Continue to the east join at U 289, V 279.720.

## Evidence and limits

- [Game inputs](game19.json) contain the 47 matching outward pedestrian targets from PlatteFlowFinal and PlatteFlowCross, two west-bank height anchors, candidate bicycle waypoints and the reported Ramp19Ride static summary. The older PlatteFlowWalk trace has a different alignment. The upper walking climb from U 256 to 283.5 averages 6.61%. The full 148.30 m pedestrian trace differs from the reported 149.6 m staged ride. The reported 2,303 ride stations, 86 mm wheel split, 6 mm center step and other static results were not rerun against game meshes here.
- The restart model uses the two recorded centerline legs beside the shared pivot and the recovered cycle-lane projection, bicycle geometry and pilot rules. It checks horizontal position at arrival and after one stride. Actual fitted bicycle samples, elevation tolerance, steering dynamics, rails, world collision, other lane coverage and the latest engine code still require a no-save replay. No production files changed.
- [Denver inputs](city19.json) come from the City and County of Denver [trails](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) and [bridge inventory](https://www.arcgis.com/home/item.html?id=3baa7e654681491e9612d7e398ad9915). See the embedded source metadata and use constraints. District XY uses east and south in metres. The pedestrian bridge is 393, separate from road bridge 394. Ramp 6127 is 56.90 m long in plan and 10 ft wide. Its endpoint and the head of deck line 6128 are 9.37 m apart in the layer. The lines provide no elevations. The gap does not establish a physical break. Never infer a rideable junction from a shared XY point alone.
- Converting the game’s ramp toe and east join with the survey transform places them about 162 m and 161 m from the corresponding Denver features. Use the game coordinates for the replay. Do not snap the game ramp onto the city alignment.

## Rebuild offline

Run from this folder with Python 3 and a C++17 compiler. The six Python tests cover source geometry, restart cases, guard bounds and the shifted sweep. The C++ test uses identity coordinates and substitutes for the Unreal types, covering both directions, flags and unintended matches in 32 cases. Unreal compilation and physical replay are pending.

```sh
python3 -B check.py
python3 -B test_check.py -v
c++ -std=c++17 -Wall -Wextra -Werror test_aim.cpp -o test_aim
./test_aim
```

The optional `python3 -B plot.py` recreates the image with Matplotlib. `python3 -B extract.py /path/to/Survey` rebuilds the city subset from the survey files and clips through-trail 2869 to its local section. Neither is needed to run the tests.
