# South Platte walking sections

Four independent sections cover 41 trail segments. The two banks meet at the stadium. The shared continuation belongs to the Gulch section. Each segment appears once even where multiple reference routes use it. The samples are reference coordinates in district metres, with X east and Y south. All elevations are unknown.

| Area | Work boundary | Segments | Horizontal m | Samples both ways |
| --- | --- | ---: | ---: | ---: |
| fishback | Fishback and Gates Crescent to the end of 5714d | 11 | 1,547.39 | 1,578 |
| centennial | East bank, both forks, First Street and the approach via 3544f | 14 | 1,811.50 | 1,854 |
| cuernavaca | Park loop and the north bend including the 2874a approach | 11 | 1,369.57 | 1,402 |
| gulch | Shared 5714c, 5714b and 5714a, Colfax and the 5713 spur | 5 | 943.20 | 960 |

## Rebuild a section

Use Python 3.10+ with Shapely 2.1+. Use the North and South JSON extracts in the [pinned review](https://github.com/conspicious54/lohi/tree/b57ef7d5332ad14c2ae656072c00782a46bc1704/Cloud/LoHi/River). Set RIVER to the directory containing those two folders. Choose a fresh output directory. The scripts verify both input digests, all four allocations and the common stadium endpoint.

```sh
python3 -B sections.py "$RIVER" fishback output
python3 -B check.py "$RIVER" output
```

Segments.json provides the surveyed polyline, the city trail identifier, reported width and surface, overlapping structures and available road checks. Overlaps include touches and different elevations. Walk.csv samples each segment from each end with at most two metres between stations. Distance resets at every segment. Follow the segment keys. Concatenating the rows as a single path would invent crossings between branches.

## Modeling handoff

Use a separate branch named `team-c/<area>` from main, with original source under `Cloud/LoHi/TeamC/<area>/`. Use the packets as independent review targets. Preserve gaps and leave bridge decks and underpasses separate. Check approach height, both pavement edges, waterline, grade, width and turning clearance in both directions. No Z coordinates, clearance approvals or in-engine passes are supplied.
