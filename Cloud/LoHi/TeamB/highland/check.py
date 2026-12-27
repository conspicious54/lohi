"""Check registration, mesh integrity and passage in both saved files."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import placement as site


def probes():
    # Sample two 1.2 m wide paths around the Central anchor, then the spine.
    for side in (-1, 1):
        for i in range(81):
            x = -51 + .25*i
            y = side * 2.9 * min(1, max(0, (-x-33)/9))
            for offset in (-.6, 0, .6):
                yield x, y + offset, 0
    for i in range(249):
        x = -31 + .25*i
        for y in (-1.3, 0, 1.3):
            yield x, y, 0
    for i in range(24):
        for y in (.75, 1.85, 2.95):
            yield 31.5 + (i+.5)*.325, y, -.16*(i+1)
    # Walk the elevated loop, including the low passage under its own approach.
    for i in range(30):
        for y in (-2.75, -1.85, -.95):
            yield 31.5 + .25*i, y, -.35*i/30
    for i in range(321):
        a = math.radians(i)
        shift = 1.5*(1-math.cos(math.radians(1.5*min(120, max(0, i-180)))))
        for radius in (10.2, 11.4, 12.6):
            yield 39 + radius*math.sin(a) - shift, 9.55 - radius*math.cos(a), -.35 - 2.98*i/320
    lower = [(28.67, .817, -3.33), (30.5, -.94, -3.46), (32.5, -2.92, -3.6),
             (34.9, -4.7, -3.68), (37.3, -5.82, -3.77), (40, -6.42, -3.84)]
    for (x, y, z), (u, v, w) in zip(lower, lower[1:]):
        for i in range(1, 13):
            for d in (-.5, 0, .5):
                yield x+(u-x)*i/12+d, y+(v-y)*i/12+d, z+(w-z)*i/12
    # Both routes continue through the open plaza, around the splayed feet.
    for path in ([(39.5, 1.8), (48, .4), (57, -3), (75.5, -3)],
                 [(40.15, -6.42), (44, -7.55), (48, -7.55), (57, -3), (75.5, -3)]):
        for (x, y), (u, v) in zip(path, path[1:]):
            for i in range(41):
                for offset in (-.55, 0, .55):
                    yield x+(u-x)*i/40, y+(v-y)*i/40+offset, -3.84


def inspect(native):
    vertices, faces, owners, summary = [], [], [], {}
    for obj in bpy.context.scene.objects:
        assert obj.type == 'MESH' and obj.name.startswith('Highland '), obj.name
        mesh = obj.data
        assert mesh.materials and not mesh.validate(), obj.name
        if native:
            bm = bmesh.new()
            bm.from_mesh(mesh)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
            assert bm.calc_volume(signed=True) > 0, obj.name
            bm.free()
        offset = len(vertices)
        mesh.calc_loop_triangles()
        for vertex in mesh.vertices:
            x, y, z = obj.matrix_world @ vertex.co
            assert all(map(math.isfinite, (x, y, z)))
            vertices.append((*site.local(x, -y), z))
        for tri in mesh.loop_triangles:
            assert math.isfinite(tri.area) and tri.area > 1e-8, (obj.name, tri.area)
            faces.append(tuple(offset + i for i in tri.vertices))
            owners.append(obj.name)
        bounds = [(min(a), max(a)) for a in zip(*vertices[offset:])]
        summary[obj.name] = (len(mesh.loop_triangles), *bounds)
        if obj.name == 'Highland Central split and span':
            # Fixed control points test the placed slab even if the origin changes.
            corners = [Vector(obj.matrix_world @ v.co) for v in mesh.vertices]
            for point in ((3.777, -215.255, 0), (10.010, -208.762, 0)):
                assert min((p-Vector(point)).length for p in corners) < .004, point
            assert math.dist(bounds[0], (-48.9204, 31.5)) < .002
            for x in (-18.54, -.695):
                edges = [y for s, y, _ in vertices[offset:] if abs(s - x) < 1.1]
                assert edges and math.dist((min(edges), max(edges)), (-1.8288, 1.8288)) < .002
    assert len(summary) == 21 and 'Highland Central split and span' in summary
    assert summary['Highland Forked arch'][3][1] > 17
    assert summary['Highland Platte loop'][2][1] > 22
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    for n, (x, y, z) in enumerate(probes(), start=1):
        p, normal, index, _ = tree.ray_cast((x, y, z+2.1), (0, 0, -1), 2.2)
        if p is None or abs(p.z - z) > .035 or normal.z < .96:
            part = owners[index] if index is not None else 'no surface'
            raise ValueError(f'Passage at {x:.3f} {y:.3f} {z:.3f} hit {part} at {p}')
    print(f'PASS {len(summary)} meshes, {len(faces)} triangles, {n} route samples')
    return summary


if __name__ == '__main__':
    site.check()
    out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(out / 'highland.blend'), use_scripts=False)
    native = inspect(True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out / 'highland.glb'))
    gltf = inspect(False)
    assert gltf.keys() == native.keys()
    for name, (count, *bounds) in native.items():
        assert gltf[name][0] == count, name
        assert all(math.dist(a, b) < .002 for a, b in zip(bounds, gltf[name][1:])), name
    print('PASS native and reimported GLB per-part counts and world bounds')
