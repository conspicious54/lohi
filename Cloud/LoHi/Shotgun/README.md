# Shotgun Willie's • Glendale exterior study

**Staged only.** The Blender study shows the west canopy and faceted southern bay on a simplified context shell. This is an original architectural study. The fictional LoHi venue retains its own location and playable entrance. No real-world coordinate was assigned to the game, no live files were edited, and no collision or Unreal tests ran.

## Evidence

The [venue's visible About footer](https://www.shotgun-willies.com/about) lists 490 S Colorado Blvd, Glendale, CO 80246. The page's structured metadata says 492. [OpenStreetMap way 951220147](https://www.openstreetmap.org/way/951220147) names the venue at 490 and identifies two levels. Its adjacent [roof](https://www.openstreetmap.org/way/951757851) and [one-level projection](https://www.openstreetmap.org/way/951757852) support the footprint interpretation. Map cross-check © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

The geometry is based on Denver's [Building Outlines 2022](https://www.arcgis.com/home/item.html?id=04e5069b4cf843d2bfe15ad0d1c66e00). The city delineates roofprints from aerial imagery and reports height in feet. [Evidence.json](Evidence.json) includes the exact GIS query and local outlines. Retrieved 27 December 2026.

| City object | Roof height | Interpretation |
|---|---:|---|
| 2239739 | 15 ft / 4.57 m | Lower north volume |
| 2239740 | 17 ft / 5.18 m | West projection about 9.7 × 7.8 m and faceted south bay |
| 2239741 | 36 ft / 10.97 m | Tall south volume, with the eastern service offsets simplified in the study |

The roof geometry constrains massing. The brown and bronze palette, windows, lettering, parapets, lights, door and supports are design proposals. The paving and road are illustrative. Aerial outlines cannot establish entrance details, canopy headroom, exact wall placement or current finishes. Preserve existing project art wherever better evidence is available.

## Integration and tests

Use `shotgunExterior(kit, {canopy:true,bay:true})` with the project's StreetArt or RoomKit box API in a separate detail batch. Each part can be switched off. The local datum is the northwest corner of the high volume. X points east, Y south and Z up in metres. Fit the west wall at X 0 and check the existing doorway against Y 6.8. Confirm sidewalks, drive clearance and NPC paths before installation. No default placement or collision is included.

The default module provides the canopy and bay facade. The host supplies the underlying roof and building. **Keep study mode off in the game.** It creates solid display blocks, a closed doorway and model lettering for the preview.

```sh
node test.mjs > study.json
blender -b -t 3 --python-exit-code 1 -P render.py
```

The detail pass emitted 202 boxes, 2,424 triangles and 7,272 unindexed vertices through the project's StreetArt API. Tests checked deterministic output, independent toggles, finite positive dimensions, grade and the central canopy envelope. A clear band from local Y 4.0 to 9.6 below Z 4.2 is a design constraint only. The optional `python3 measure.py` command refreshes the municipal query.

## Independent geometry check

From Cloud/LoHi, install the pinned Three.js dependency. Give the bake a new folder. The files have a venue-local zero datum. Either use the combined detail for review or inspect its two parts separately. Never stack all three.

```sh
npm ci --prefix Bridge/Source --ignore-scripts
node Shotgun/bake.mjs out
python3 -B Pipeline/hall.py --strict out/Canopy.hall out/Bay.hall out/Details.hall
```

Before any game integration compare the current entrance, canopy supports and drop-off paths against the detail module. Preserve the working door collision and navigation. Run the original two-venue test as well as the extended Casa Bonita route. [Casa Bonita's lettering candidate](../Casa/README.md) targets a previous generator version. Check the current output for the eight reversed triangles before considering that patch.

The [revised south bay](Bay/README.md) follows all 28 segments of the mapped projection. The [shared venue guard](Guard/README.md) checks protected sections against an independently prepared baseline receipt. Neither study authorizes installing a new combined venue file.
