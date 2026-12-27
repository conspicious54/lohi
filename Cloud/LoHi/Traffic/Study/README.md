# Umatilla destination limits

**Keep the selector experimental.** In the [paired simulation](../tests/coupled.cpp), the original variation reduced repeated circuits but admitted 15 fewer guests in 393,216 synthetic requests during closures. Limiting extra occupancy did not reliably recover admissions. A larger test also found more waits of at least a minute.

## Confirmation under closures

Each policy faced the same 12,288 schedules with 1,572,864 guest requests in total. The 10 s limit matched the variation on all reported measures.

| Policy | Guests admitted | Repeats per 1,000 windows | Walker trips | Waits ≥60 s | Longest wait |
|---|---:|---:|---:|---:|---:|
| Original chooser | 380,436 | 43.876 | 657,582 | 47,677 | 225 s |
| Variation or selected 10 s limit | 380,423 | 19.153 | 658,218 | 47,908 | 216 s |
| Exploratory 5 s limit | 380,372 | 23.414 | 658,359 | 47,930 | 216 s |
| Exploratory 0 s limit | 380,308 | 25.562 | 658,384 | 47,918 | 216 s |

Compared with the original chooser, the variation admitted 13 fewer guests. The approximate paired 95% interval spanned −0.0261 to +0.0240 guests per schedule. Long waits rose by 231, from 72.50 to 72.78 per 1,000 trips. The interval for additional long waits per schedule was +0.0068 to +0.0308. The 0 s rule gained 42 admissions over the variation during development but lost 115 on confirmation.

## Method and limits

- Two walkers compete for stops during 30 minutes with 128 guest requests and six temporary closures. Each policy receives matching schedules. Separate controls remove closures and then guests. Pending trips get up to 600 s to finish.
- A repeat occurs when four arrivals immediately recur in order within a rolling eight-arrival window. Waits measure retries before reservation and exclude travel and dwell.
- The [trial rule](gate.inc) compares available choices using travel time plus the destination dwell midpoint. It uses the original chooser if the variation exceeds the extra time limit. The model assumes read-only availability checks and synthetic random keys. Real reservation callbacks may have side effects. These results cannot establish engine performance or collision safety.
- Seeds 0–3,071 tested −5 to 30 s in 5 s steps. Eligible rules retained ≥85% of the reduction in repeats, maintained baseline trip count and increased neither long-wait count nor worst wait. Admissions ranked first, then repeat reduction, then smaller limits.
- Seeds 3,072–15,359 tested the selected rule and controls. The 0 and 5 s comparisons were exploratory additions. Intervals use the mean paired difference ±1.96 standard errors across schedules, without adjustment for multiple comparisons.

## Reproduce

From this folder, use Python 3.10+ and a C++17 compiler. The first command checks the saved [aggregates](results.json) and parent controls. The second builds a temporary copy of the parent simulation with reservation assertions enabled and compares all results. Only an explicit `--write` on the second command refreshes the aggregates.

```sh
python3 -B verify.py
python3 -B sweep.py
```
