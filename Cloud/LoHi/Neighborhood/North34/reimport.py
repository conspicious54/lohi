"""Reload the Blender GLB and check the triangle count and possible self-intersections."""
import json
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree

path = Path(sys.argv[sys.argv.index("--") + 1])
audit = json.loads(Path(__file__).with_name("audit.json").read_text())
expected = {f'North34_{row["id"]}': row["triangles"] for row in audit["buildings"]}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
if {o.name for o in bpy.context.scene.objects} != set(expected):
    raise ValueError("Wrong object names after reload")
for obj in bpy.context.scene.objects:
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [tuple(v.co) for v in mesh.vertices]
    tri = [tuple(t.vertices) for t in mesh.loop_triangles]
    if len(tri) != expected[obj.name]:
        raise ValueError(f"Wrong triangle count for {obj.name}")
    tree = BVHTree.FromPolygons(coords, tri, all_triangles=True)
    # Shared coordinates include the seams introduced by separate material slots.
    for a, b in tree.overlap(tree):
        if a < b and not ({coords[i] for i in tri[a]} & {coords[i] for i in tri[b]}):
            raise ValueError(f"Check triangle pair {a}, {b} on {obj.name}")
print(f"Reloaded {len(expected)} shells and {sum(expected.values())} triangles")
