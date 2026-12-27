"""Reopen both exports, including the glTF axis conversion, and probe the meshes."""

from pathlib import Path
import math
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import river16_site as site

# Independent rounded district measurements, not copied from Blender transforms.
START = Vector((190.423, -396.220, 0))
END = Vector((242.455, -448.503, 0))
AXIS = (END - START).normalized()
TO_LOCAL = Matrix((AXIS, (-AXIS.y, AXIS.x, 0), (0, 0, 1)))
PARTS = {"Timber", "Pan", "Guardrails", "GuideLights", "Masts", "Stays",
         "Piers", "Promenade", "Commons"}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def near(actual, expected, tolerance=0.002):
    require(math.dist(actual, expected) < tolerance, f"Expected {expected}, got {actual}")


def inspect(native):
    vertices, faces, stats = [], [], {}
    for obj in bpy.context.scene.objects:
        name = obj.name.removeprefix("River16_")
        require(obj.type == "MESH" and name in PARTS and name not in stats, obj.name)
        mesh = obj.data
        require(not mesh.validate() and len(mesh.materials), f"Invalid mesh or no material on {name}")
        if native:
            # glTF can split shared vertices on hard normals and material edges.
            bm = bmesh.new()
            bm.from_mesh(mesh)
            require(all(e.is_manifold and e.is_contiguous for e in bm.edges), name)
            require(bm.calc_volume(signed=True) > 0, name)
            bm.free()
        mesh.calc_loop_triangles()
        require(all(t.area > 1e-8 and math.isfinite(t.area) for t in mesh.loop_triangles), name)
        points = [TO_LOCAL @ (obj.matrix_world @ v.co - START) for v in mesh.vertices]
        require(all(math.isfinite(v) for p in points for v in p), name)
        # Check both approach width and position at the actual join, independently
        # of the deck bounds. The short railing returns do not reach either mouth.
        if name in ("Commons", "Promenade"):
            end, center, half = ((80.794, 0.205, 1.524) if name == "Commons"
                                 else (-10, 0.039, 4.572))
            mouth = [p.y for p in points if abs(p.x - end) < 0.002 and abs(p.z) < 0.001]
            require(mouth, f"Missing approach join on {name}")
            near((min(mouth), max(mouth)), (center - half, center + half))
        low = tuple(min(d) for d in zip(*points))
        high = tuple(max(d) for d in zip(*points))
        stats[name] = (len(mesh.loop_triangles), low, high)
        index = len(vertices)
        vertices.extend(points)
        faces.extend(tuple(index + i for i in t.vertices) for t in mesh.loop_triangles)
    require(set(stats) == PARTS, f"Parts found {list(stats)}")
    near(stats["Timber"][1], (0.003, -1.585, -0.05))
    near(stats["Timber"][2], (73.759, 1.585, 0))
    near(stats["Masts"][2], (35.9, 5.825, 12.59), 0.01)
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)

    walk_probes = path_probes = 0

    def check_step(x, y):
        nonlocal walk_probes
        walk_probes += 1
        # First hit from head height should be an upward-facing walking surface.
        hit, normal, _, _ = tree.ray_cast((x, y, 2.2), (0, 0, -1), 2.27)
        require(hit is not None and -0.051 <= hit.z <= 0.001 and normal.z > 0.99,
                f"Blocked or missing walking surface at {x}, {y} ({hit})")

    for i in range(365):
        x = -9.95 + i * 0.249
        center = 0.205 * max(0, x - 73.762) / 7.032
        for y in (-1.40, 0, 1.40):
            check_step(x, center + y)
    for side, station in [(-1, 33.9), (1, 34.6)]:
        for dx in (-0.4, 0, 0.4):
            for i in range(1, 15):
                check_step(station + dx, side * 0.25 * i)
    # Hypothetical horizontal screens below the girders, not terrain clearance.
    for x in (12.519, 63.134):
        for dx in (-1.22, 0, 1.22):
            for y in range(-2, 3):
                path_probes += 1
                hit = tree.ray_cast((x + dx, y, -4), (0, 0, 1), 3.30)[0]
                require(hit is None, f"Obstruction in path screen at {hit}")
    print(f"Verified {len(stats)} meshes, {len(faces)} triangles, {walk_probes} walk and {path_probes} path probes")
    return stats


site.check_site()
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(out / "river16.blend"), use_scripts=False)
views = [area.spaces.active for area in bpy.context.screen.areas if area.type == "VIEW_3D"]
require(views and views[0].shading.color_type == "MATERIAL", "Missing material viewport")
near(views[0].region_3d.view_location, (START + END)/2 + Vector((0, 0, 2)))
source = inspect(True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out / "river16.glb"))
imported = inspect(False)
for part, (count, low, high) in source.items():
    require(imported[part][0] == count, f"Triangle count changed for {part}")
    near(imported[part][1], low)
    near(imported[part][2], high)
print("BLEND and GLB component bounds agree to 2 mm.")
