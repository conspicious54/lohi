"""Reopen both exports in Blender, independent of the generator and network."""
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Denver GIS WGS84 control points. The street approach is along Commons U ~7 m.
# Each railroad pair brackets the crossing at U=7. OID 51 is one corridor line.
RAILS = {
    292: ((-105.00393121, 39.75474676), (-105.00420892, 39.75432860)),
    708: ((-105.00387791, 39.75473899), (-105.00414937, 39.75432560)),
    465: ((-105.00406107, 39.75436366), (-105.00391546, 39.75458507)),
    51: ((-105.00426937, 39.75376423), (-105.00345387, 39.75499574)),
}
CORNERS = [(-105.00432070, 39.75436544), (-105.00393902, 39.75414490),
           (-105.00376325, 39.75431541), (-105.00411419, 39.75464768)]


def world(lon, lat):
    return Vector(((lon + 105.0093008)*111320*math.cos(math.radians(39.76018)),
                   (lat - 39.76018)*111320))


def local(p):
    east, south = p[0] - 0.402, -p[1] - 205.975
    return ((east+south)/math.sqrt(2) - 625, (east-south)/math.sqrt(2))


def crossing(p, q):
    x, y = local(world(*p))
    dx, dy = local(world(*q))
    assert min(y, dy) < 7 < max(y, dy)
    return x + (7-y)*(dx-x)/(dy-y)


def probe(x, y, z, direction):
    origin = (0.402 + (625+x+y)/math.sqrt(2), -205.975 - (625+x-y)/math.sqrt(2), z)
    graph = bpy.context.evaluated_depsgraph_get()
    hit, pt, _, _, obj, _ = bpy.context.scene.ray_cast(graph, origin, direction, distance=15)
    assert hit, (x, y, z, direction)
    return pt.z, obj.name


def inspect():
    bpy.context.view_layer.update()
    objects = bpy.context.scene.objects
    assert len(objects) == 13 and all(o.type == "MESH" for o in objects)
    stats = {}
    for obj in objects:
        mesh = obj.data
        assert not mesh.validate(), obj.name
        mesh.calc_loop_triangles()
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        assert all(math.isfinite(c) for p in points for c in p)
        triangles = mesh.loop_triangles
        assert triangles and min(t.area for t in triangles) > 1e-8, obj.name
        bbox = tuple(f(axis) for axis in zip(*points) for f in (min, max))
        stats[obj.name] = (len(triangles), sum(t.area for t in triangles), bbox)

    # Compare actual beam ends against four GIS controls. The radius is 0.36 m.
    beams = objects["Fan grillage"]
    beam_points = [Vector(p).xy for p in {tuple(beams.matrix_world @ v.co) for v in beams.data.vertices}]
    for corner in CORNERS:
        nearby = [p for p in beam_points if (p-world(*corner)).length < 0.5]
        assert len(nearby) == 24
        assert (sum(nearby, Vector((0, 0)))/24 - world(*corner)).length < 0.10

    # Sample model space vertically at each independent track crossing.
    for oid, segment in RAILS.items():
        x = crossing(*segment)
        z, component = probe(x, 7, 0.01, (0, 0, 1))
        assert 6.65 < z < 7.5 and component in {"Carpet", "Fan grillage"}
        print(f"  rail OID {oid}, V {625+x:.3f} m, underside Z {z:.3f} m")
    # Leave the central stair handrails between the two test lanes.
    for y in (5.5, 8.5):
        for x in range(-17, 28):
            z, component = probe(x, y, 9.8, (0, 0, -1))
            assert abs(z-7.62) < 0.001 and component in {"Carpet", "Park steps", "City steps"}
        for direction, start, count in ((-1, -18, 46), (1, 28, 43)):
            levels = []
            for i in range(210):
                x = start + direction*(i+0.5)*0.1
                z, _ = probe(x, y, 10, (0, 0, -1))
                if not levels or abs(levels[-1]-z) > 0.01:
                    levels.append(z)
            assert len(levels) == count and abs(levels[-1]) < 0.01, levels
            assert all(0.14 < a-b < 0.2 for a, b in zip(levels, levels[1:]))

    # Boardwalk links and second descent to the northeast plaza.
    for x, y in ((-15, -4.6), (28.5, -0.5)):
        z, component = probe(x, y, 10, (0, 0, -1))
        assert component.endswith("boardwalk") and abs(z-7.62) < 0.001
    for y, level in ((10.1, 21), (14, 11), (18.5, 0)):
        z, component = probe(38.3, y, 10, (0, 0, -1))
        assert component == "City steps" and abs(z-7.62*level/43) < 0.001

    # Recover cable rings at the foot from the long edges of each tube.
    for name, expected, radius in (("Twenty stays", 20, 0.0325), ("Five backstays", 5, 0.055)):
        mesh = objects[name].data
        edges = set()
        for edge in mesh.edges:
            a, b = sorted([mesh.vertices[i].co for i in edge.vertices], key=lambda p: p.z)
            if b.z - a.z > 20:
                edges.add(tuple(round(c, 5) for c in a))
        assert len(edges) == expected*10, name
        for v in edges:
            ring = [Vector(w) for w in edges if math.dist(v, w) < 0.15]
            assert len(ring) == 10
            center = sum(ring, Vector((0, 0, 0))) / 10
            assert all(abs((p-center).length-radius) < 0.0001 for p in ring)
    mast = objects["Spar and socket"]
    tip = [mast.matrix_world @ v.co for v in mast.data.vertices if v.co.z > 60]
    center = sum(tip, Vector((0, 0, 0))) / len(tip)
    assert abs(center.z-60.96) < 0.001 and math.dist(local(center), (36.5, -11)) < 0.001
    return stats


root = Path(sys.argv[sys.argv.index("--")+1]).resolve()
glb = root / "Millennium.glb"
with glb.open("rb") as stream:
    magic, version, length, size, kind = struct.unpack("<4sIII4s", stream.read(20))
    assert (magic, version, length, kind) == (b"glTF", 2, glb.stat().st_size, b"JSON")
    data = json.loads(stream.read(size))
    assert not data.get("images") and all("uri" not in b for b in data["buffers"])

bpy.ops.wm.open_mainfile(filepath=str(root / "Millennium.blend"), load_ui=False)
native = inspect()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb))
loaded = inspect()
assert native.keys() == loaded.keys()
for name, (count, area, bounds) in native.items():
    n, a, b = loaded[name]
    assert n == count and math.isclose(area, a, rel_tol=0.00001), name
    assert math.dist(bounds, b) < 0.001, name
print("Millennium passed both imports.", len(native), "meshes,",
      sum(x[0] for x in native.values()), "triangles")
