# 15th Street across the South Platte

The full review archive includes five renders, the editable Blender scene and a GLB export. To generate them from source, see the [render instructions](../Pipeline/README.md).

The [City and County of Denver inventory](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/ArcGIS/rest/services/ODC_TRANS_BRIDGE_A/FeatureServer/129/399?f=pjson) identifies D-02-PR-070A, built in 1975. The recorded width of 60.8 ft converts to 18.532 m, matching the model within 2 mm. The recorded length of 202 ft converts to 61.570 m. The game uses 105 m with approach bays over both existing paths. The city street centerline runs about one metre downstream. See the measured overlay in the full archive and [station samples](../Survey/Bridge15.json). Moving the model to the city outline would remove the current clearance above the two game trails.

The bundle contains a cloud reconstruction of the project’s Bridge15 review modules. It includes eight girders, 10 columns, 152 rail posts, four approach lamps, 12 portal fixtures, marked lanes and the Little Raven connection. Its 37 western tie points are from the project's printed sample, rounded to 0.1 mm. The project format stores metre coordinates as float32 centimetres. The StreetArt adapter supports the primitives used here. It is a subset of the original authoring tools. The terrain, plantings, ambient lighting, water, path edges and mountains in Blender are a separate illustrative scene. They are excluded from the GLB. No live Unreal source or installed file was included in the reconstruction.

## Verification

Two bakes produced the same bytes. [Native mesh inspection](geometry.json) found 4,077 road, 27,329 structure, 784 lighting and 22,426 decorative triangles, matching the Mac handoff counts. All 54,616 passed attribute, index, area and first-corner normal checks. Matching counts do not establish an exact match with the active game. Current road ends, terrain, entries, moved trees and neighboring assets still require comparison against the latest StreetData. The game-ready stage on the Mac handles those joins and relocations. Do not install these partial road and bridge meshes on top of that stage.

Local Blender coordinates are (U + 146.85, 345.74045 − V, Z + 19.20) metres. GLB uses glTF's Y-up convention. The source [profile](Source/profile.mjs) and [generator](Source/Generate.mjs) preserve the local ramp, road and wall design. The original project authors used [historic Denver photography](https://www.flickr.com/photos/dplwesternhistory/4032026189) and the [Confluence Park connection report](https://denverite.com/2017/05/18/end-confluence-park-cluster-finally-sight/). Girders, railings and colors remain interpretations.

The model follows the Bridge15 riverfront handoff. See [the pipeline instructions](../Pipeline/README.md) for regeneration.
