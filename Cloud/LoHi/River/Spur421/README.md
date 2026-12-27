# Commons Park path 421

The simplest connection would remove a real feature. Denver’s [ParkArt plan](https://www.denvergov.org/media/gis/WebDocs/Parks/ParkArt_Commons%20Park.pdf) shows a narrow walk curling into a wider paved end across grass from another path. The [city trail inventory](https://www.arcgis.com/home/item.html?id=8f9ab04f80024198aa74457014d803bd) places the end of 421 about 10.35 m from the center of 233. Turn pedestrians back along 421 here. Do not route them across the grass.

## Reconstructing the pad

The reference is Denver’s 2021 ParkArt sheet exported in May 2022. The four geographic viewport points map latitude and longitude to sheet coordinates. Fitting an affine transform in local metres puts the endpoint at approximately (635,473) on a 1380-pixel-wide rendering. Check orientation with the 16th Street bridge and the fork of walks 420, 421 and 422. The origin is top left. A hand trace of the flared shape, transformed to Commons U,V, is stored as pad421 in [the route file](../Commons/Routes.json). The polygon covers 61.09 m² including overlap with the approach. In this model the closest pavement edges remain 2.63 m apart. Survey age, line weights, manual tracing and horizontal alignment limit the accuracy of that estimate.

## Test the pavement independently

Use Python 3.10+, NumPy and Shapely 2.1+. Give the generator an unused output directory. The thin solid is encoded in the project's clockwise HALL convention with float32 centimetres. The surface uses a flat zero datum, a 110 mm illustrative depth and a five-foot nominal width. Checks cover the gap, 380 path samples, face orientation after conversion, area and closed edges.

```sh
python3 -B bake.py out
python3 -B ../../Pipeline/hall.py --strict out/Spur421.hall
```

This is an isolated bake of the same path and pad that are already in the Commons model. Select one representation. Match terrain, joins, trees and walking height in the actual game before using it. No production file is installed.
