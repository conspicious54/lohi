# Local LoHi trail inputs

Open one original file at a time. The parser reads text in memory, discards unneeded fields, and returns route IDs, labels, kinds, XY points and a verification flag. It never evaluates the file, opens embedded links or loads the atlas image. The route files stay on the computer using the viewer.

| Input file | Returned lines | Source coordinates |
|---|---|---|
| `Review/LoHi/PlatteAtlas.html` | Walks, park lines and any bike rows in the embedded `routes` array. Review lines are excluded. | District XY metres |
| `Content/StreetData/PlatteWalks.json` | Walks from the in-game map | Commons U and bank-relative D |
| `Content/StreetData/Commons.paths` | Numbered park paths | District XYZ, integer centimetres |
| `Source/LoHiAvanti/BikeLanes.inl` | Bike lane groups | Commons U, V and height in metres |
| `Review/LoHi/ReachRide/Platte*Walk.txt`, `PlatteFlowFinal.txt`, `PlatteFlowCross.txt` | Named walking targets, retaining return legs | District XYZ metres |

Choose **BikeLanes.inl** for bicycle geometry. The current parser does not import separate ride reports, raw logs or replay screenshots. A lane identifies a corridor. It does not identify a particular ride or prove completion.

District X increases eastward and Y southward. For HUD offsets the bank equation is `V = 333 - 0.257 * max(-160, U) + D`. The projection is `X = 0.402 + (U+V)/√2` and `Y = 205.975 + (V−U)/√2`. Heights are validated when supplied and omitted from this plan view. A projected intersection can be a bridge over another path. Only a literal `verified: true` in an imported atlas row carries over. This is an atlas annotation. Other rows have no verification supplied to the viewer.

## Developer check

`parseGameFile(filename, text)` returns an array of `{id,name,kind,p,verified}` records. Kinds are `walk`, `park`, `bike` and `target`. Use plain text for labels. The parser rejects malformed input and throws an error when no game routes remain. Size limits are 32 MiB for HTML, 4 MiB for other inputs, 4,096 routes and 200,000 retained points. Coordinates must be finite within ±4,096 metres. Run `node --test test_intake.js` for synthetic checks. No project files are bundled here.
