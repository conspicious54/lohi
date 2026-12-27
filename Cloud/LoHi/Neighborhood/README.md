# West 34th Avenue · LoHiAvanti

The two Blender views, interactive comparison, Blender scene and GLB are included in the full review archive.

**Staged exterior study.** The earlier project survey flagged one repeated residential template west of the completed 2208 and 2214 homes. The municipal outlines and parcel records place four addresses across three building forms there. The replacement reaches 6.65 m farther west and 7.94 m farther east than that template. The adjacent geometry needs checking before installation.

The [plan comparison](Review/FlatStudy/fit.json) gives an intersection-over-union of **41.1% for the old template and 91.0% for the study** against the same three city outlines. The proposed shells overlap 416.34 m² of the 431.54 m² reference. This is a fit measure against the source used to design the buildings. It does not assess appearance, occupancy, elevation, or playability. The comparison includes the front steps and clips Denver outline 50691 at the 2220 parcel boundary to exclude 2214. Run [fit.py](Review/fit.py) with NumPy and Shapely to reproduce it.

The interactive plan in the archive runs offline and includes both rendered views. Switch off **Old template** to compare the green model shells with Denver's gold outlines. The 2220 outline continues east through the existing 2214, which is excluded from this study.

## Evidence

The historical LoHi project records identify the stock site as `NorthwestHorizon:-370.37:-448.40`. Its recorded rectangular shell spans X −380.481 to −360.253 and Y −457.724 to −439.075 m. It was still listed as generic in the Vallejo survey. The later Yards notes explicitly deferred the silhouette west of 2214. Confirm it still exists before reusing any staged geometry.

[Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) and [Denver Parcels](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245) supply measured outlines, recorded heights and construction years. The [local source extract](Review/city.json) includes the query URLs. [City34.py](Review/City34.py) refreshes these selected fields and checks the returned IDs. Geographic coordinates use LoHi's origin 39.76018 N, 105.0093008 W and 111,320 m per degree with the longitude scale corrected by the cosine of that latitude.

| Address | Evidence | Interpretation in this model |
|---|---|---|
| 2220 | The [townhome listing](https://www.zillow.com/homedetails/2220-W-34th-Ave-Denver-CO-80211/67456305_zpid/) describes an attached one-car garage. Denver records a 2005 home. Shape 50691, 31 ft, also covers 2214. | A two-story west portion at the parcel split, recessed entry and one closed garage door. The garage side, trim colors and roof are estimates. |
| 2232 | [Public records](https://www.redfin.com/CO/Denver/2232-W-34th-Ave-80211/home/34075221) identify 1½ stories and brick walls. Denver records 1891, shape 50689, 24 ft. | A steep gable over a west projection, two divided windows, porch posts and corbels. The city footprint informs the projection. The porch, openings and paint are inferred. |
| 2240 and 2242 | Denver records both homes in 2012, shape 50629, 32 ft. The [2242 listing](https://www.redfin.com/CO/Denver/2242-W-34th-Ave-80211/home/54582079) describes a duplex with large windows and a detached garage. [2240](https://www.zillow.com/homedetails/2240-W-34th-Ave-Denver-CO-80211/121236550_zpid/) is a townhome. | Two staggered residential fronts share one wall. Upper glazing, wood slats, roofline and cladding are design choices. The rear garage and garden are outside this pass. |

These are interpreted façades based on public records. No exact street elevation, current alley use or driveway alignment was established. The Blender lawn, sidewalk, road and two trees are presentation context. The GLB contains the buildings, steps, porch fixtures and low planting only. The doors and garage are closed. No interiors, traffic routes or private access were added.

## What ran in the cloud

- [West34Infill.mjs](Tools/West34Infill.mjs) produces independent exterior meshes using the project's RoomKit API. [BakeWest34Infill.mjs](Tools/BakeWest34Infill.mjs) serializes the shell, light and detail sections. It writes to Review only and refuses to overwrite a prior bake.
- Two independent flat studies produced byte-identical HALL files. The cloud run used the recorded RoomKit serialization and a compatible Three.js geometry adapter. The Mac's complete StreetArt implementation and current terrain are unavailable here.
- [Binary checks](Review/FlatStudy/study-audit.json) counted **19,412 triangles** split among 344 shell, 60 light and 19,008 decorative triangles. All indices, normals and attributes passed. There were zero reversed or degenerate faces. The reloaded GLB had the same triangle count.
- [Stair checks](Review/FlatStudy/entries.json) sampled the shell at intervals of 1 cm or less, along the middle and 29 cm either side. All 2,238 points between the outer tread and four front landings had support. The largest rise was 14.14 cm rounded up. These checks exclude the street connection, obstacle sweeps and engine movement. A separate synthetic terrain test with a 2.6% eastward descent passed 2,517 stair samples and exercised the riser count adjustment. The staging command also refused an already revised survey ID and a second write over the same output.
- Blender 4.3.2 rendered both views in Cycles. Open Image Denoise was applied after rendering. The street overview preceded tiny geometry adjustments to separate overlapping gable and wall surfaces by 11–25 mm. The porch detail and 3D files include those adjustments. The Blender scene uses local east, north and up from district point (−370, −457, 0). The GLB uses east, up and south about that same point. The interactive plan passed layer and layout tests at 390 and 1070 pixels wide.

## Handoff to the LoHi integration lead

**Keep the flat study files out of Content.** All files in [FlatStudy](Review/FlatStudy/bounds.json) use zero as the ground datum. The study has no connection to the live session. The steps below are for an isolated copy with an up-to-date overhead survey.

1. Confirm the stock ID in `Review/LoHi/MapQueue.csv` and inspect the current northwest shell. Copy the two staged JavaScript files into that copy's Tools directory alongside RoomKit and LyleGround. From the project root, run `node Tools/BakeWest34Infill.mjs`. It uses the NorthwestHorizon grade at the end of the measured profile and writes a new `Review/West34Candidate` directory with three bakes, a bounds file and nine camera poses. Verify the latest road, tree and pavement elevations independently.
2. Set `KIT` to the unpacked LoHiCloud path. With Python and NumPy available, run the following checks against the staged geometry and relevant, already transformed district HALL files. Include all nearby road, canopy, brick and façade assets from the loaded inventory. The following example covers only two inputs.

```sh
python3 "$KIT/Pipeline/hall.py" --strict Review/West34Candidate/*.hall
python3 "$KIT/Neighborhood/Review/check_entries.py" Review/West34Candidate
python3 "$KIT/Neighborhood/Review/check_clearance.py" Review/West34Candidate --against \
  Content/StreetData/NorthwestHorizon.hall Content/StreetData/North33.hall
```

3. The clearance report tests triangle bounding boxes above 48 cm against each proposed envelope. Exit code 2 identifies potential conflicts, including the expected old template. The scanner was checked against the study itself. It cannot detect low obstacles, instance transforms, ground mismatch or street clearance. Inspect the seam by 2214, the west flank of 2242, the garage approach and the north sidewalk. Resolve the old template through its source generator or the existing grade replacement workflow. Avoid broad rectangular deletions.
4. The integration entry point is `west34(a, ground, ['2232','2220','pair'])` with a world-space RoomKit and a district terrain sampler. Each ID can be baked separately. Call it before serializing the chosen host, after resolving the existing shell and terrain joins. Keep the current route and tree owners. The routine leaves the detail layer selected.
5. Compare the generated cameras before and after in Unreal, replay the public sidewalk, test the four approaches and retest nearby vehicles. Keep the item open on the survey until the installed scene passes its scan and replay. No Unreal playback, source replacement or MapProgress update was performed in this cloud run.

For an independent preview, `node Tools/BakeWest34Infill.mjs --study` writes flat geometry under `Review/West34Study` in an isolated project. The packaged bakes also work directly. From the kit root, `blender -b -t 1 --python-exit-code 1 -P Neighborhood/Review/render.py -- Neighborhood/Review/FlatStudy Rendered` regenerates both raw views and the 3D exports. Use [finish.py](../Pipeline/finish.py) with separate input and output PNGs for the denoising pass. The optional command `python3 -B Neighborhood/Review/Plan.py > review.html` rebuilds the offline review page using NumPy and Shapely.
