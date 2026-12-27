# Platte Street and the Denver Tramway Power Plant

Download [the standalone street plan](Street.html) and open it in a browser. Select any roof or use the outline menu. The plan connects four city street records into **917.48 m of Platte Street**, running northeast to the right. It shows 37 component outlines grouped under 30 building identifiers, including three courtyard openings and 67 sidewalk and crossing records. The 45 m selection distance is measured to the nearest building edge. It also includes structures overlapping the REI parcel by more than 20 m². Records include small structures and multiple sections of the same building.

## What is known at 1416 Platte Street

Denver [landmark 24](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_HIST_LANDMARKSTRUCTURE_P/FeatureServer/69/335?f=pjson) identifies the Denver Tramway Power Plant as REI, built in 1901 and designated by ordinance in 1972. Its mapped point lies inside building 28964. The [Denver Architecture Foundation](https://denverarchitecture.org/event/design-meets-the-outdoors-the-rei-flagship-building-through-time/) confirms that the former streetcar power plant houses REI and that the turbine room contains a climbing pinnacle.

The [city outline](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/2259806?f=pjson) covers 4,774.97 m² at a reported height of 64 ft (19.51 m). The overlap with the address parcel is 4,676.92 m² (97.95%). The building layer's residential label conflicts with the landmark and site descriptions. The study uses the landmark for identity and the outline for geometry. The parcel boundary does not truncate the structure.

The render shows a proposed brick finish, industrial glazing, frame spacing and doors for scale. Roof profiles, details and opening positions require field or photographic verification. The GLB contains plain analytical building solids only. The render's 12 m road and 1.1 m walk bands are graphic conventions. Neither sets actual width.

## Integration checks

- At 15th Street the city axis crosses Commons U −146.85 near V 148.24. Reconcile the game intersection and both approaches with the bridge and current street model before fitting any façade.
- A mapped walk axis is only 0.762 m from REI. Sidewalk 791612 touches building 41460 at the northeastern end. No mapped walk axis runs through an outline for a positive distance. These are centerline checks only. Verify entrances, accessible width, clearance, grade, traffic visibility and both directions of travel in the game. Avoid projecting steps or awnings into either flagged location.
- City geometry is from the [2022 building survey](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00), [parcels](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_PARCELS_A/FeatureServer/245), [street centerlines](https://www.arcgis.com/home/item.html?id=8174a75527d0464fa49d24be32646bb1), [sidewalks](https://www.arcgis.com/home/item.html?id=bd48b3fabbf24ee9affff7f770881d64) and the landmark record. Check redevelopment, duplicate components and individual setback changes before replacing anything. The study includes no installed Unreal assets.
- [Corridor.json](Corridor.json) preserves selected public fields, source query URLs and district XY metres east and south. The plan uses the [Commons transform](../Survey/README.md). Blender coordinates after GLB reimport are (U, −V, Z) in metres. Each shell starts at Z 0 on a flat comparison datum. Sample actual local grade before using the model. The recorded ground elevation is kept separately.

## Reproduce

Run in this folder with Python 3.10+, Shapely 2.1 or later and Blender 4.3.2. The shipped survey is sufficient for the build. To check for later city changes, run `python3 fetch.py` in a copy and compare its results with the archived data before accepting an update.

```sh
python3 build.py
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py
blender -b --factory-startup --python-exit-code 1 -P check_export.py
```

The build checks connected street geometry, footprint validity, overlaps, sidewalk contacts and roof coverage. Blender validates closed consistently oriented shells and volume before exporting Platte.glb. The separate reload verified 37 solids, 3,064 triangles, every height and every top area. See [the measured results](Checks.json). The local Powerhouse.png preview and GLB are generated outputs.
