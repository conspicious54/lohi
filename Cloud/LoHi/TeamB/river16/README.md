# 16th Street over the South Platte

The identifying view is from Commons Park toward Highland. Two curved white masts open outward at staggered triangular overlooks. Three stays fan in each direction from each mast. The timber path runs straight through, with the supports and railings outside the central walk. The two landings are separate meshes so a coordinator can retain existing park and promenade geometry.

## Rebuild and check

Run from this folder with Blender 4.3.2 and its bundled glTF exporter. The build takes a **new** output directory. No external models, images, downloads or add-ons are required.

```sh
work=$(mktemp -d)
python3 -B river16_site.py
blender -b -t 2 --factory-startup --python-exit-code 1 -P build.py -- "$work/model"
blender -b -t 2 --factory-startup --python-exit-code 1 -P check.py -- "$work/model"
```

The checker reopens `river16.blend`, clears the scene and imports `river16.glb`. Both yielded **9 meshes and 33,564 triangles**. It checks finite coordinates, triangle area, native edge topology, component counts, placement and world bounds after import. Its 2 mm comparison tolerance measures export fidelity only. The model contains intersecting solid parts at joints.

Each version also passed 1,179 downward rays from 2.2 m over the landings, walk and both overlooks. These sample a 2.8 m wide route and two 0.8 m side paths. Hits in the 6 mm board joints may reach the backing 50 mm below deck. Thirty additional rays check hypothetical spaces below the bridge at the two mapped trail crossings, from Z −4.0 to −0.70 m. These are geometry probes, independent of terrain, collision and navigation.

## Placement evidence

[Denver bridge 503](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/ArcGIS/rest/services/ODC_TRANS_BRIDGE_A/FeatureServer/129/503?f=pjson), D-02-PR-068, records 2003 and **242 × 10.4 ft**. The end-edge midpoints are 74.204 m apart in the [project district frame](../../Survey/README.md#coordinate-convention). Centering the recorded 73.762 m span on that axis leaves 0.221 m at each end. The [325 ft figure on Wikipedia](https://en.wikipedia.org/wiki/Platte_River_Bridge) exceeds both the city footprint and the mapped wood path. Its endpoints are unclear.

| Control | District X east, Y south (m) |
| --- | --- |
| Northwest deck end | 190.423, 396.220 |
| Southeast deck end | 242.455, 448.503 |

Blender world axes are east, **north**, up in metres. Local X follows the deck southeast at Blender yaw −45.138°, local Y points northeast. GLB uses glTF Y up. Z = 0 is the assumed flat finished deck. Neither elevation nor crown was surveyed.

- [Denver Trails and Sidewalks](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) describes 1626 as a 12 ft wood path. Its ends are 0.122 and 0.146 m across the model axis and 1.605 and 1.215 m northwest along it from the corresponding deck ends. The design assigns the inventory width of 3.170 m to timber and the trail width of 3.658 m to the deck including margins. The datasets do not define identical width conventions.
- The northwest landing flares to the 30 ft width of 16th Street Promenade 3446 at station −10 m. The other landing narrows to the 10 ft width of path 225 at station 80.794 m. The seats, lamps, paving bands and transitions are design choices.
- Measured from the northwest deck end, trail 2869 crosses at 12.519 m, [USGS NHD](https://www.arcgis.com/home/item.html?id=6a3599fc36c145e796b2d647f4532fb7) feature 7153282 spans stations 16.758–50.323 m and path 226 crosses at 63.134 m. The paired piers sit within that mapped water interval.
- [Public photographs looking northwest](https://commons.wikimedia.org/wiki/File:PlatteRiverBridge.JPG) and [from river level](https://commons.wikimedia.org/wiki/File:Platte_River_Bridge,_downstream.jpg) inform the silhouette, stays, girder tubes and flared piers. The [bridge outline](https://www.openstreetmap.org/way/462371463) (© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL) helps locate the staggered overlooks. Heights including the 12.59 m mast tips, member sizes, anchor spacing, lookout shapes and finishes are estimates. All mesh geometry is procedural.

`river16_site.py` contains the WGS84 control points used for offline checks. To refresh the references, run the commands below from this folder and inspect the IDs above in `$data/Source/`.

```sh
fetch="$PWD/../../Survey/fetch.py"
data=$(mktemp -d)
(cd "$data" && python3 -B "$fetch" Bridges Trails Water)
```

Denver data is provided as-is for planning. See the [city terms](../../Survey/Source/Bridges_metadata.json). This study is unsuitable for engineering.

## Integration priorities

1. Check both path ties and deck grade against the active terrain. Replace or omit `River16_Promenade` and `River16_Commons` where they duplicate existing paths. Verify pier and abutment contact, trail and flood clearances and access to the ramp.
2. Preserve the open overlook entries and through-route. Test a continuous collision surface over the board joints, rail containment, navigation and sightlines to Highland in the game. No live game checks or installation were performed.
