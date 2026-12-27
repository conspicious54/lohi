# Shotgun Willie’s · south bay

After rendering, open **Compare.html** beside the four PNGs. The left side uses the previous six-segment study. The right side uses the revised projection. Both views are Blender comparisons. No changes were made to the installed game or shared venue file.

## Measured and proposed

[Denver’s 2022 building outlines](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00) supply roof object 2239740. The earlier exterior study sampled six chords. This version follows the 29 stored points around the southern edge, totaling 22.328 m across 28 segments. The densified Hausdorff distance from the old polyline to this reference was 0.191 m. The revised control points agree with the source by construction. The GLB round-trip error below 0.001 mm concerns numeric fidelity only.

The city roof record gives 17 feet (5.1816 m). Its outline does not establish wall locations, doorway sizes or finishes. The proposed glazing setback, twenty bays, bronze mullions, screen fins, ribbed frieze, lights, colors and soffit are interpretations. The 377 retained boxes include the canopy and a closed illustrative backdrop. Use the detached bay without those boxes. The canopy light and paving exist in the Blender preview only.

## Use and limits

The generator uses the existing venue frame in metres, X east, Y south and Z up. Blender mirrors Y when displaying it. The detached GLB contains 16 groups and 7,792 triangles. The separate HALL preview uses a single geometric section and flat vertex colors. Emission is visible only in the rendered study and GLB. Treat both exports as alternative previews of the same geometry.

All new geometry stays south of Y 10.315 m. This preserves the study’s clear central canopy band of Y 4.0 to 9.6. It does not prove clearance on the actual site. Confirm the western return, fascia joins and roof-to-wall interface after fitting to the active game. Check spacing, terrain, door operation, sightlines, any nearby route and both venues in Unreal. The study includes neither placement nor collision.

Never replace the complete shared PlatteNights asset with the detached section. Confirm the protected club streams against the private approved receipt before future Casa changes. No such comparison was run here.

## Reproduce in an isolated copy

Set `SHOTGUN` to the absolute path of the parent Shotgun folder containing ShotgunExterior.mjs and Evidence.json. Use Node.js 22+, Shapely 2, Blender 4.3.2 and NumPy. Run from this study folder.

```sh
node prepare.mjs "$SHOTGUN"
python3 audit.py "$SHOTGUN"
blender -b -t 2 --factory-startup --python-exit-code 1 -P render.py
blender -b -t 1 --factory-startup --python-exit-code 1 -P reload.py
python3 -B "$SHOTGUN/../Pipeline/hall.py" --strict SouthBay.hall
```

Fit.json records the polyline comparison. Reload.json records the independent GLB import and mesh checks. Cameras.json records the matched transforms and lens values. HallCheck.json contains the diagnostic HALL audit. The reader reported zero opposing normals and zero degenerate faces.
