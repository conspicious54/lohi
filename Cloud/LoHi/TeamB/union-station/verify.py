"""Offline checks on both exported scenes, independent of the generator."""
from collections import Counter
from math import cos, dist, isclose, isfinite, radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

# Denver roofprint corners, independent of the center edge used by build.py.
# Columns are object name, longitude, latitude, allowed model residual in metres.
CORNERS = (
    ("Great Hall", -105.00010265, 39.75291591, 0.03),
    ("Great Hall", -104.99982234, 39.75313349, 0.03),
    ("Returns", -105.00019639, 39.75287860, 0.04),
    ("Returns", -104.99977514, 39.75320594, 0.04),
    ("Southwest wing", -105.00082079, 39.75265855, 0.02),
    ("Northeast wing", -104.99954105, 39.75365452, 0.02),
    ("Hall roof", -104.99989856, 39.75314563, 0.09),
    ("Hall roof", -105.00011929, 39.75297555, 0.09),
    ("Canopy", -105.00011261, 39.75284161, 0.20),
    ("Canopy", -104.99972828, 39.75313992, 0.20),
)
HEIGHT_FT = {"Great Hall": 78, "Returns": 63, "Southwest wing": 71,
             "Northeast wing": 71, "Hall roof": 97}


def district(lon, lat):
    return Vector(((lon + 105.0093008)*111320*cos(radians(39.76018)),
                   (39.76018-lat)*111320))


def check_placement(world):
    residuals = []
    for name, lon, lat, allowance in CORNERS:
        pt = district(lon, lat)
        error = min(dist((p.x, -p.y), pt) for p in world[name])
        assert error < allowance, (name, error, allowance)
        residuals.append(round(error, 3))
    print("Roof edge and canopy XY residuals (m)", residuals)
    for name, feet in HEIGHT_FT.items():
        z = feet*0.3048
        assert sum(abs(p.z-z) < 0.001 for p in world[name]) >= 4, name
        assert max(p.z for p in world[name]) <= z + 0.001, name

    # The clock and marquee should both face the 17th/Wynkoop junction.
    corner = district(-104.99973445, 39.75285502)
    origin = Vector((797.91078, 795.31906))
    street = corner - origin
    assert abs(street.length - 28.87) < 0.01
    for name in ("Clock", "Station sign", "Canopy"):
        obj = bpy.data.objects[name]
        front = obj.matrix_world.to_3x3() @ Vector((0, -1, 0))
        facing = Vector((front.x, -front.y))
        assert facing.dot(street.normalized()) > 0.999, name
        assert abs(facing.cross(street)) < 0.32
        offsets = [Vector((p.x, -p.y)) - origin for p in world[name]]
        if name == "Canopy":
            # The canopy projects about 7 m toward the junction.
            reach = max(point.dot(facing) for point in offsets)
            assert abs(street.length - reach - 21.85) < 0.02
        else:
            assert max(abs(point.cross(facing)) for point in offsets) < 10.1, name


def inspect(native):
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    assert set(scene.objects.keys()) == set(HEIGHT_FT) | {"Canopy", "Clock", "Station sign"}
    world, summary = {}, {}
    for obj in scene.objects:
        assert obj.type == "MESH"
        mesh = obj.data
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        assert points and all(isfinite(c) for p in points for c in p), obj.name
        world[obj.name] = points
        mesh.calc_loop_triangles()
        assert all(value > 0 for value in obj.scale)
        counts = Counter()
        area = 0.0
        for tri in mesh.loop_triangles:
            assert tri.area > 1e-8, (obj.name, tri.index, tri.area)
            counts[mesh.materials[tri.material_index].name] += 1
            area += tri.area
        bm = bmesh.new()
        bm.from_mesh(mesh)
        if native:
            # Each original solid is closed. GLB splits vertices at normal seams.
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
        volume = bm.calc_volume(signed=True)
        bm.free()
        assert area > 0 and volume > 0, obj.name
        bounds = [f(axis) for axis in zip(*points) for f in (min, max)]
        summary[obj.name] = counts, area, volume, bounds

    assert summary["Station sign"][0]["Vermilion"] > 0
    assert summary["Clock"][0]["Opal"] > 0
    assert summary["Great Hall"][0]["Sky glass"] > 0
    assert max(v.z for v in world["Station sign"]) > max(v.z for v in world["Clock"])
    check_placement(world)
    total = sum(sum(row[0].values()) for row in summary.values())
    print("Verified", len(summary), "parts and", total, "triangles")
    return summary


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(out / "Wynkoop.blend"), use_scripts=False)
    native = inspect(True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out / "Wynkoop.glb"))
    imported = inspect(False)
    for name, (counts, area, volume, bounds) in native.items():
        counts2, area2, volume2, bounds2 = imported[name]
        assert counts == counts2, (name, counts, counts2)
        assert isclose(area, area2, rel_tol=1e-5), name
        assert isclose(volume, volume2, rel_tol=1e-5), name
        assert dist(bounds, bounds2) < 0.001, name
    print("Wynkoop Blender and GLB checks passed")
