# 1416 Platte Street · Denver Tramway Power Plant

This exterior study compares the earlier [Platte Street massing](../README.md) with a more detailed interpretation of the 1901 powerhouse, now home to REI. The two Blender views isolate the building on level ground for later comparison with Unreal.

## Evidence and interpretation

- [Denver landmark 24](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_HIST_LANDMARKSTRUCTURE_P/FeatureServer/69/335?f=pjson) identifies the former power plant and REI. The model keeps the [city outline](https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/2259806?f=pjson), including the wider street wing and projecting returns. The recorded 64 ft height is a control for the top of the study. The wall-to-roof split at 14.4 m is an estimate.
- The [Denver Architecture Foundation’s 2025 tour photo](https://denverarchitecture.org/event/design-meets-the-outdoors-the-rei-flagship-building-through-time/) shows brick walls, paired arched windows, radial fanlight bars, high half-round lights and a pitched roof with overhead glazing. These features inform the long hall. The camera shows the inside, so external trim depth, masonry colors, glazing proportions, bay counts and the positions of doors and louvers are design interpretations.
- [Esri World Imagery at the site](https://www.arcgis.com/apps/mapviewer/index.html?center=-105.00947,39.75536&level=19&basemap=satellite) shows two distinct roof zones, dark side bands and six narrow rectangular features along the lighter central portion. The six features are modeled as roof lights. Their precise height, function, pitch and spacing need confirmation. The model contains original procedural geometry and flat materials. It contains no downloaded photography or imagery.

## Access and integration

The first trial reduced the nearest sidewalk axis separation from 0.762 m to 0.482 m at the corner pier. Compressing applied relief on the street wall to 3.5% of its modeled depth leaves 0.752 m. [The access check](Access.json) projects all 4,499 exported triangles reaching below 2.4 m against the 67 mapped walk axes. The 0.75 m threshold is a design choice. Accessibility and actual clearance remain unverified. Check clear walk width, openings and sightlines against the current grade and game routes. Thin street-facing relief should be baked into materials for distance viewing to control flicker.

Blender uses Commons U, −V, Z in metres. Use this in place of the earlier 28964 study solid for comparison. Superimposing both would create duplicate walls. The closed footprint body is separate from visual geometry. The glazing, roof skins, trim and sills are decorative surfaces. They are unsuitable for navigation or collision. The two narrow returns have simplified flat tops. No terrain adjustment, interior, signage, live collision or gameplay changes were made.

## Rebuild

Run `python3 build.py` in the parent folder, then run the following here. Use Blender 4.3.2 and Python with Shapely 2.1 or later.

```sh
blender -b -t 2 --factory-startup --python-exit-code 1 -P make.py
blender -b -t 2 --factory-startup --python-exit-code 1 -P check.py
python3 clearance.py
```

The generated Powerhouse.glb holds the detailed building alone. [Reload validation](Reload.json) found 18 mesh groups, 29,860 triangles, a 4,774.968 m² footprint and a 19.506 m maximum. The two camera pairs use identical transforms, framing, context and lighting within each pair. [Matched.json](Matched.json) records the checked matrices. HallBefore.png and HallAfter.png show the long wall. PortalBefore.png and PortalAfter.png show the street wing. All are 1,600 × 930.
