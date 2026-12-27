# Casa Bonita entrance and lettering

[Lettering patch](lettering.patch) · [Blender render instructions](../Pipeline/README.md)

This study reproduces the project’s recorded Arrival generator edits in the project frame. The new work here covers mesh inspection, a lettering correction, a GLB export and Cycles renders. The studio pavement, wall returns, dark doorway backing and lighting help read the façade. The game has its own floor, doors, placement and lighting. The full interior and live show are outside this study.

## Eight reversed triangles

The two curved words have thin serif triangles. In the reference bake eight faced away from their stored normals after bending and storing coordinates in float32 centimetres. The [proposed fix](lettering.patch) checks signed orientation after packing and swaps the last two corners of the affected triangles. All positions, normals, UVs and colors move together. The packed vertices are preserved. The patch touches only the label emitter in Tools/CasaBonita/Arrival.mjs.

[Before](geometry.json) and [after](fix.json) both contain 976 shell, 8,076 luminous and 34,533 detail triangles. The corrected 43,585 faces have zero opposing first-corner normals or degenerate faces. The [regression test](check.py) confirmed that only the eight corner orders changed and both other sections stayed byte-identical. The patch applied cleanly to the recovered version. It has not been applied to the active Unreal project. This is a geometry correction. Its visible effect at normal gameplay distance may be very small.

## Review in the current project

Use a clean review branch and run `git apply --check Cloud/LoHi/Casa/lettering.patch` before considering it. If the check fails, compare the current module and rerun the audit. Regenerate the complete venue using the project's own tooling. Compare the signs in daylight and after dark and preserve the door and fountain routes. Never install the isolated entrance by itself as PlatteNights.

The Mac reference log uses the [Society of Architectural Historians](https://sah-archipedia.org/buildings/CO-01-JF27), [Jefferson County history](https://www.jeffco.us/DocumentCenter/View/48201/Historically-Jeffco-2024-PDF#page=80), [2023 reopening coverage](https://diningout.com/denver/casa-bonita-rising-from-the-ashes-reinvigorated-diningout/) and [a 2024 view of the fountain](https://commons.wikimedia.org/wiki/File:Casa_Bonita_(Lakewood,_Colorado)_entrance_and_fountain.jpg). Published tower heights vary from 82 to 85 feet. The model reaches 25.66 m above the room floor. The smaller fountain is offset to the right to preserve the project sidewalk. Local Blender coordinates are (−20 − U, V − 158, Z + 14.22) metres.
