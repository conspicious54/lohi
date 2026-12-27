"""Bake two district-placed towers, each with two alternative levels of detail."""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plans import REPUBLIC, TOWERS, perimeter

DATUM_FT = 5180
STONE, GLASS, VENT, BLEND = range(4)


def bands(tower, near):
    """Finish heights and materials. Each run stops at every roof change."""
    def windows(base, top, count):
        if not near:
            yield top, BLEND
            return
        pitch = (top - base) / count
        for row in range(count):
            yield base + (row + 0.60) * pitch, GLASS
            yield top if row == count - 1 else base + (row + 1) * pitch, STONE

    if tower is REPUBLIC:
        # Pale ledger bands, then one unusually tall rank below the parapet.
        yield 8.0, GLASS
        yield 9.2, STONE
        yield from windows(9.2, 74.5, 17)
        yield 78.4, STONE
        yield from windows(78.4, 144.4, 17)
        yield 148.3, STONE
        yield from windows(148.3, 209.3, 16)
        yield 215.9, GLASS
        yield 217.6, STONE
    else:
        # Two dark mechanical belts. The taller octagon ends in a solid cap.
        yield 7.2, GLASS
        yield 8.1, STONE
        yield from windows(8.1, 52.5, 11)
        yield 58.8, VENT
        yield from windows(58.8, 110.9, 13)
        yield from windows(110.9, 146.0, 9)
        yield 152.7, VENT
        yield from windows(152.7, 158.8, 2)
        yield from windows(158.8, 184.9, 6)
        yield from windows(184.9, 201.2, 4)
        yield 203.3, STONE
        yield 216.1, STONE


def facade(a, b, low, high):
    # Clockwise in Blender plan. The outside of this edge is to its left.
    return [(*a, low), (*a, high), (*b, high), (*b, low)]


def piers(a, b, low, high, republic):
    """Shallow fins model the grid without separate window objects."""
    length = math.dist(a, b)
    bays = max(1, round(length / (3.12 if republic else 6.15)))
    width = 0.84 if republic else 0.48
    dx, dy = ((b[i] - a[i]) / length for i in range(2))

    def front(t):
        return a[0] + t*dx + 0.07*dy, a[1] + t*dy - 0.07*dx

    for k in range(bays + 1):
        t = k * length / bays
        start, end = max(0, t-width/2), min(length, t+width/2)
        yield facade(front(start), front(end), low, high), STONE


def surfaces(tower, near):
    xy = tower.corners
    grade = (tower.ground_ft - DATUM_FT) * 0.3048
    for _, top, loop in tower.roofs:
        yield [(*xy[i], grade + top) for i in reversed(loop)], STONE
    yield [(*xy[i], grade) for i in perimeter(tower, 0)], STONE

    # Only expose the outer edges at each level. Recessed faces begin at
    # the roof they rise from, never at grade inside another volume.
    low = tier_base = 0
    heights = {top for _, top, _ in tower.roofs}
    for high, finish in bands(tower, near):
        loop = perimeter(tower, high)
        for i, j in zip(loop, loop[1:] + loop[:1]):
            a, b = xy[i], xy[j]
            yield facade(a, b, grade + low, grade + high), finish
            if near and high in heights:
                yield from piers(a, b, grade + tier_base, grade + high, tower is REPUBLIC)
            elif not near and tower is REPUBLIC and high == 215.9:
                yield from piers(a, b, grade + low, grade + high, True)
        if high in heights:
            tier_base = high
        low = high


def material(name, hex_rgb):
    def linear(v):
        return ((v / 255 + 0.055) / 1.055) ** 2.4

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    mat.diffuse_color = tuple(linear(c) for c in bytes.fromhex(hex_rgb)) + (1.0,)
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Roughness'].default_value = 0.72
    return mat


def bake(name, tower, near, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    vertices, faces, finishes = {}, [], []
    for points, finish in surfaces(tower, near):
        face = []
        for x, y, z in points:
            face.append(vertices.setdefault((x, -y, z), len(vertices)))
        faces.append(face)
        finishes.append(finish)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(list(vertices), [], faces)
    if mesh.validate():
        raise ValueError(f"Blender had to repair {name}")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    colors = (('E1D8C6', '435971', None, 'A8ACAE') if tower is REPUBLIC else
              ('CBA491', '424953', '292D36', '978880'))
    slots = {}
    for index in sorted(set(finishes)):
        label = ('stone', 'glass', 'louver', 'distant')[index]
        slots[index] = len(mesh.materials)
        mesh.materials.append(material(name + '_' + label, colors[index]))
    for poly, finish in zip(mesh.polygons, finishes):
        poly.material_index = slots[finish]

    expected = len(mesh.loop_triangles)
    assert expected < (5000 if near else 600)
    path = output / (name + ('_near' if near else '_far') + '.glb')
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True,
                              export_texcoords=False, export_cameras=False, export_lights=False)
    verify(path, expected, {tuple(v.co) for v in mesh.vertices})


def verify(path, expected, source):
    """Verify GLB triangle count, position, orientation, bounds and duplicate faces."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    obj, = bpy.context.scene.objects
    mesh = obj.data
    points = [tuple(obj.matrix_world @ v.co) for v in mesh.vertices]
    assert all(math.isfinite(c) for p in points for c in p)
    # Different materials and flat normals can split vertices at export.
    assert set(points) == source
    triangles = mesh.loop_triangles
    assert len(triangles) == expected
    seen = set()
    normals = mesh.corner_normals
    for tri in triangles:
        key = tuple(sorted(points[i] for i in tri.vertices))
        assert key not in seen and tri.area > 1e-5
        seen.add(key)
        for i in tri.loops:
            assert normals[i].vector.dot(tri.normal) > 0.99
    print(path.name, len(triangles), 'triangles,', len(mesh.materials), 'material slots')


if __name__ == '__main__':
    if not bpy.app.background or '--' not in sys.argv:
        raise SystemExit('Use a background Blender process and specify a fresh output folder.')
    destination, = sys.argv[sys.argv.index('--')+1:]
    output = Path(destination).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError('Use an empty output folder')
    for name, tower in TOWERS.items():
        for near in (True, False):
            bake(name, tower, near, output)
