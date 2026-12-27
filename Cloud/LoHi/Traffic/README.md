# LoHi traffic · Umatilla at West 29th

[Download the interactive stop map](Umatilla.html). The map runs offline. Select a walker and a rate, then step through the numbered visits. The dots are game destinations. The approaches use project coordinates and the crosswalk is schematic. There is no engine footage or timestamp interpolation.

## What the final engine checks missed

Both walkers made the same four-stop trip twice in a row in each of the final 30 Hz and 60 Hz Umatilla tests. The two rates used the same stop sequences, so they provide one example per walker. The existing test requires at least three distinct stops, which both walkers achieved.

| Walker | Repeated sequence | Visits |
|---|---|---|
| 490 | Front → Bend → Shops → West 29th | 1–4 and 5–8 |
| 491 | Alma deck → Planters → Corner → Bend | 2–5 and 6–9, followed by Alma again |

The two Umatilla replays had 20 walks each, zero early entries, zero overlaps and no vehicles waiting at shutdown. Vehicle stops and releases varied together from 5 at 30 Hz to 3 at 60 Hz. Keep these safety checks. The records do not show whether alternative destinations were actually free.

The issue is specific to destination variety. [Final roster evidence](evidence/BRoster.txt) shows four visitors retaining car identity across 12 venue stops, five lot-group changes in eight transitions and no consecutive identical venues. The previous leasing stall was corrected in the integrated game. In [run A](evidence/ARoster.txt), the 31/31 verdict at frame 46,661 preceded a 60-second stall alarm for 283 at frame 50,280. The final 54,000-frame check in run B reduced the longest low-progress interval on foot from 92 to 35 seconds. The maximum for vehicles remained 35 seconds. Preserve the extended queue test even after a perfect roster verdict. [Little Raven](evidence/BRaven.txt) covers six drivers at one final frame and cannot establish their full trajectories.

## Cloud experiment

[UmatillaVariation.h](UmatillaVariation.h) is an isolated candidate for the next test build. It stores seven stop IDs in one unsigned field per walker. When the most recent three stops match the first three of the last four-stop sequence, it tries to avoid completing that sequence twice. It asks the existing selector and its existing callback to enforce side, hours, reservations, floor, sweep and overlap checks. It retains the predicted destination if every other fresh choice fails, and keeps the existing last-stop fallback. The proposed call site commits history only when a new destination is secured. Retry attempts cannot consume additional entries.

| C++ experiment | Baseline | Candidate |
|---|---:|---:|
| Arrivals in 24,000 two-person schedules per policy | 1,920,000 | 1,920,000 |
| Eight-visit windows containing two equal four-stop sequences | 24,061 | 16,941 |
| Reuse of the previous stop on the destination side | 379,871 | 379,902 |
| Failed first attempts followed by a retry | 6,418 | 6,418 |

The 29.6% reduction counts overlapping windows. This includes a tradeoff of 31 additional same-side reuses. The simulation held each schedule at a fixed hour and tested all 24 hours with 1,000 shared input seeds each. It used project route lengths, the earlier probe’s 132 and 149 cm/s speeds, six seconds of assumed signal delay, paired claims and occasional temporary obstructions. It processed the first 80 combined arrivals per pair. Post-mix inputs came from a seeded C++ generator. The cloud fixture substitutes an identity function for the project's unavailable random mixer. This is a synthetic stress test of the choice rule. It cannot predict the specific real-time crossing results, timing or available routes in Unreal.

A separate exhaustive check covered 5,836,800 combinations of relevant post-mix residues, eight clock regimes, direction, previous stop, prediction and every legal-stop availability subset. It checked that closed or wrong-side stops never reach the callback, no reservation is attempted twice, and the chooser preserves an available fallback. The candidate changed 345,600 decisions in this test matrix. [Raw results](tests/results.txt).

## Competing reservations and temporary closures

**Keep the variation in isolated testing.** It reduced repeated circuits under all three simulated loads. It did little for the longest waits. The selector still needs a separate fairness test before any in-game rollout. [Aggregate results](tests/coupled.json) · [C++ simulation](tests/coupled.cpp)

The arrows compare the original chooser with the variation. Repeats count overlapping eight-arrival windows where the same four destinations occur twice. Fallback means selecting the previous stop on that side because no different stop is available. A wait counts time from the first reservation attempt to a successful claim and excludes ordinary dwell and travel.

| Synthetic demand | Repeats per 1,000 windows | Fallbacks per 1,000 trips | Retry attempts | Waits ≥60 s | Longest wait |
|---|---:|---:|---:|---:|---:|
| Two walkers | 71.135 → 11.741 | 75.113 → 74.844 | 0 → 0 | 0 → 0 | 0 s |
| Walkers and guests | 27.455 → 14.922 | 176.676 → 177.163 | 40,647 → 40,680 | 541 → 539 | 176 s |
| Walkers, guests and closures | 42.435 → 18.047 | 112.620 → 112.937 | 183,545 → 183,614 | 12,002 → 11,991 | 228 s |

During closures the variation completed 164,632 trips, up from 164,393. It used the last-stop fallback 79 more times, admitted 15 fewer guests out of 393,216 requests and accumulated 543 more seconds of reservation wait. The number of waits lasting at least a minute increased in 275 paired runs, decreased in 296 and stayed equal in 2,501. The mixed results matter even though repeated windows fell 57.5% per 1,000.

The longest wait occurred under **both policies with seed 1725**. Starting at game hour 21, a walker requested the east side at second 1,003 and reserved a stop at second 1,231. Eight retries coincided with a temporary closure and eleven found no free eligible stop. Shops and the deck were outside opening hours throughout that wait. The next useful comparison is whether a waiting walker gets a fair chance when a destination reopens, while retaining guest access and protecting current reservations.

### How to interpret the simulation

Each demand level uses 3,072 paired schedules, with 128 starts at each of 24 game hours. The clock advances one game hour per 120 simulated seconds. Both walkers initially request the east side together. Each keeps their existing stop until departure and reserves their destination until their next departure. Each stop has one owner. Existing reservations survive later closures. At the same second, releases occur first, then visiting guests claim free stops and walkers take turns in a deterministic order. New guests request a stop every 17 seconds with another request at the same stop every 85 seconds. In the closure scenario six side-wide disruptions last 66–110 seconds each. These are chosen stress conditions.

The two policies share the same guest schedule, closure intervals and per-walker, per-visit random draws. The test uses the project's stop chooser and dwell function with surrogate post-mix inputs, the earlier probe's route lengths and speeds, and a fixed six-second signal delay. A denied walker waits 7–12 seconds and retries the same decision without advancing history. After 1,800 seconds the simulation stops admitting new demand and allows up to 600 seconds to finish pending trips. Every run finished with all claims released. Assertions check ownership, open hours when reserving, opposite-side selection, valid fallback, exactly one accepted reservation and unchanged history on failure. This experiment omits vehicle physics, collisions, actual player input and the real world's guest schedule. The modeled waits are separate from engine queue measurements.

## Reproduce

Run from this folder. The replay generator needs Python 3. The policy test requires a C++17 compiler. The diff dry run uses Git. The optional browser check uses Playwright and Chromium.

```sh
python3 -B replay.py
python3 -B test_replay.py
python3 -B test_policy.py
python3 -B compare_reservations.py
python3 -B tests/ui.py
```

The comparison checks every aggregate, paired count and longest-wait example against the reference JSON. Use `--write` only to refresh that reference after reviewing a change.

For newer Umatilla logs, pass their paths to `replay.py`. It writes `Umatilla.html` in the current directory. Use a separate output directory to keep this copy. Supply one run per file with `UmatillaStop` and `YieldSummary` lines. The viewer assumes the same seven IDs, spawn sides and pad coordinates. Keep the game's full log verifier for acceptance.

## Integration boundary

No changes were applied to the Mac, Unreal, saves or current source. The experimental diff generator reads a supplied project copy and writes a unified diff to standard output. It refuses to guess when the known header or call sites have changed. Its output format and guard were tested on reduced source fixtures. It has not been checked against the latest complete checkout.

```sh
python3 -B make_patch.py /path/to/LoHiAvanti > UmatillaTrial.patch
git -C /path/to/LoHiAvanti apply --check "$PWD/UmatillaTrial.patch"
```

For acceptance in an isolated build, compare identical baseline and trial starts. Rebuild the Unreal module with UHT because the added field changes the street-agent layout. Compare the daytime `-LoHiTraffic -LoHiYield -LoHiYieldRepeat -LoHiUmatillaStops -LoHiNoSave` run with its `-LoHiFlow60` counterpart. Check unchanged pads, identities, hours, shop access, directional crossing, no stranded walkers, balanced stops and releases, zero early entries or contact. Inspect the first ten stops and longer runs at several start hours. Verify regular traffic, evening closures and the full `-LoHiExpansion -LoHiCornerViews -LoHiRoster -LoHiQueueCheck -LoHiNoSave` run. No earlier traffic patches are needed for this experiment.

## Sources

The files in `evidence/` contain selected simulated traffic metrics from the ARoster, BRoster, BRaven, BYield30 and BYield60 tests, plus a stop chooser fixture. The stop coordinates and timing assumptions are from the project probe.
