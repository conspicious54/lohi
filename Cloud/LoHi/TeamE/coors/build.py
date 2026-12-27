"""Build and round-trip two mutually exclusive Coors Field exterior studies in Blender."""

import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

FT = 0.3048
EAVE = 129 * FT
# Linear colors. Trusses and the shadowed space behind the brick piers share a slot.
COLORS = {
    "brick": (0.33, 0.105, 0.064),
    "steel": (0.035, 0.069, 0.080),
    "stone": (0.59, 0.45, 0.33),
    "zinc": (0.30, 0.39, 0.43),
    "glass": (0.113, 0.184, 0.199),
}
vertices, faces = [], []


def world(u, v, z):
    """Commons metres to baked Blender position. Denver building 33132 grade is 5180 ft."""
    return (0.402 + math.sqrt(0.5) * (u + v), -205.975 - math.sqrt(0.5) * (v - u), z)


def loft(rings, colors):
    """Close a series of cross-sections, with optional material per longitudinal face."""
    n = len(rings[0])
    if isinstance(colors, str):
        colors = [colors] * n
    assert len(colors) == n
    start = len(vertices)
    for ring in rings:
        assert len(ring) == n
        vertices.extend(world(*point) for point in ring)
    faces.append((list(range(start + n - 1, start - 1, -1)), colors[0]))
    for i in range(1, len(rings)):
        a = start + n * (i - 1)
        for j, color in enumerate(colors):
            b = a + (j + 1) % n
            faces.append(([a + j, b, b + n, a + j + n], color))
    faces.append((list(range(len(vertices) - n, len(vertices))), colors[0]))


def sweep(path, profile, colors):
    """Miter a vertical section along the path. Offsets are positive to the left in UV."""
    points = [Vector(p) for p in path]
    tangents = [(b - a).normalized() for a, b in zip(points, points[1:])]
    rings = []
    for point, a, b in zip(points, [tangents[0]] + tangents, tangents + [tangents[-1]]):
        miter = (a + b) / (1 + a.dot(b))
        left = Vector((-miter.y, miter.x))
        rings.append([(*point + left * w, h) for w, h in profile])
    loft(rings, colors)


def bar(a, b, width, bottom, top, color):
    r = width / 2
    sweep([a, b], [(-r, bottom), (r, bottom), (r, top), (-r, top)], color)


def post(p, size, bottom, top, color="steel"):
    u, v = p
    bar((u - size / 2, v), (u + size / 2, v), size, bottom, top, color)


# Paired outer walls and inner shadows. The left-field stands toe inward towards the
# rail yard. The right-field return ends well short of the low center-field pavilion.
WALL = [
    ((632, 1031), (692, 1015)), ((632, 1055), (677, 1057)),
    ((632, 1115), (667, 1117)), ((632, 1150), (666, 1140)),
    ((632, 1176), (673, 1150)), ((635, 1194), (680, 1157)),
    ((644, 1204), (691, 1162)), ((661, 1205), (704, 1160)),
    ((812, 1206), (806, 1161)), ((823, 1207), (812, 1159)),
    ((844, 1209), (822, 1150)), ((844, 1172), (825, 1148)),
    ((861, 1159), (826, 1146)), ((861, 1128), (826, 1128)),
    ((861, 1126), (817, 1126)),
    ((861, 1093), (817, 1093)), ((861, 1091), (826, 1091)),
    ((861, 1042), (826, 1042)),
]
# Top plane of OBJECTID 2302948. The narrow shade strip tips toward the open field.
CANOPY = [
    (664, 1015), (651, 1052), (640, 1114), (640, 1126),
    (642, 1138), (646, 1149), (652, 1160), (659, 1169),
    (669, 1177), (679, 1183), (691, 1187), (703, 1188),
    (817, 1188), (849, 1153), (849, 1042),
]


def stands(near):
    rings = []
    for outside, inside in WALL:
        if near:
            rings.append([
                (*outside, 0), (*outside, 12), (*outside, 12.6),
                (*outside, 21.4), (*outside, 22.0), (*outside, 24.0),
                (*inside, 20.7), (*inside, 0),
            ])
        else:
            rings.append([(*outside, 0), (*outside, 24), (*inside, 20.7), (*inside, 0)])
    loft(rings, ["brick", "stone", "glass", "stone", "brick", "steel", "steel", "brick"]
         if near else ["brick", "steel", "steel", "brick"])

    path = CANOPY if near else [CANOPY[i] for i in (0, 1, 2, 5, 7, 9, 11, 12, 13, 14)]
    # Follow the raised edge and leave light through the open frame under it.
    sweep(path, [(0, 36.7), (-8.5, 38.3), (-8.5, EAVE), (0, 37.9)],
          ["steel", "zinc", "zinc", "steel"])
    if near:
        sweep(path, [(-1, 23), (-1, 32.4), (-6, 32.4), (-20, 22), (-20, 20)],
              ["steel", "glass", "steel", "glass", "steel"])
        # Exposed frame at the top concourse.
        for a, b in zip(path, path[1:]):
            p, q = Vector(a), Vector(b)
            count = max(1, round((q - p).length / 10.5))
            for i in range(count):
                post(p.lerp(q, (i + 0.5) / count), 1.18, 22.5, 37.3)
        for (a, _), (b, _) in zip(WALL, WALL[1:]):
            p, q = Vector(a), Vector(b)
            count = max(1, round((q - p).length / 6.1))
            for i in range(count):
                post(p.lerp(q, (i + 0.5) / count), 1.6, 0.2, 24.6, "brick")
    else:
        sweep(path, [(-1, 22), (-1, 37.3), (-16, 22)], "steel")


def gatehouses(near):
    # Barrel vaults terminate the Wynkoop and Blake elevations.
    for a, b in [((628, 1012), (647, 1012)), ((734, 1192), (734, 1211))]:
        count = 8 if near else 3
        arc = [(6.5 * math.cos(i * math.pi / count), 30 + 5 * math.sin(i * math.pi / count))
               for i in range(count + 1)]
        sweep([a, b], [(-6.5, 0), (6.5, 0)] + arc, ["brick", "brick"] + ["zinc"] * count + ["brick"])
        if near:
            for sign in (-1, 1):
                normal = (Vector(b) - Vector(a)).normalized()
                delta = Vector((-normal.y, normal.x)) * (8.7 * sign)
                bar(Vector(a) + delta, Vector(b) + delta, 4.7, 0.1, 30.7, "brick")
                bar(Vector(a) + delta, Vector(b) + delta, 5, 29, 29.7, "stone")
    if not near:
        return
    # The home-plate clock projects from the rounded entrance at 20th and Blake.
    gate = [(630, 1163), (630, 1181), (632, 1191), (637, 1199),
            (645, 1204), (655, 1206), (676, 1206)]
    sweep(gate, [(-9, 0.1), (1.4, 0.1), (1.4, 14.5), (1.4, 15.2),
                 (1.4, 23), (1.4, 24), (1.4, 28), (-9, 28)],
          ["brick", "brick", "stone", "glass", "stone", "brick", "zinc", "brick"])
    for p in gate:
        post(p, 3.6, 0.25, 28.9, "brick")
    # Shallow entrance bays cast in front of the masonry base.
    for u, v0, v1 in [(631.9, 1032, 1109), (631.9, 1125, 1163), (861.1, 1054, 1158)]:
        bar((u, v0), (u, v1), 0.45, 7.7, 11.8, "steel")
    bar((668, 1205.6), (811, 1206.6), 0.5, 7.7, 11.8, "steel")
    post((637, 1199), 5.1, 0.3, 32.3, "brick")
    post((637, 1199), 5.5, 32.3, 32.9, "steel")
    post((637, 1199), 0.35, 32.9, 39.4)
    face = [(2 * math.cos(i * math.pi / 8), 30 + 2 * math.sin(i * math.pi / 8)) for i in range(16)]
    sweep([(634.5, 1201.5), (635.6, 1200.4)], face, "stone")
    for u, v, h in [(632, 1117, 28), (857, 1047, 30.5), (857, 1098, 30.5),
                    (857, 1164, 30.5), (812, 1202, 28), (759, 1202, 28), (709, 1202, 28)]:
        post((u, v), 11, 0.3, h, "brick")
        post((u, v), 11.4, h - 1.1, h - 0.5, "stone")
    # Right-field terrace below the canopy.
    for i in (0, 1):
        u = 836 - 5 * i
        bar((u, 1043), (u, 1112), 5.2, 21.5, 30.5 - 3.7 * i, "glass")
        bar((u, 1042), (u, 1113), 5.6, 30.5 - 3.7 * i, 31.2 - 3.7 * i, "zinc")


def outfield(near):
    # Low plinth, then the stepped transition into the Rockpile. Keep the bowl void open.
    outline = [
        ((635, 1020), (655, 1028)), ((633, 998), (665, 1016)),
        ((661, 998), (686, 1016)), ((662, 984), (693, 1005)),
        ((692, 984), (705, 999)), ((693, 975), (720, 995)),
        ((813, 975), (790, 995)), ((831, 990), (808, 1011)),
        ((846, 1006), (830, 1032)), ((850, 1043), (830, 1042)),
    ]
    loft([[(*a, 0.15), (*a, 11.7), (*b, 7.7), (*b, 0.15)] for a, b in outline],
         ["brick", "zinc", "steel", "brick"])
    sweep([(809, 977), (831, 992), (849, 1018)],
          [(17, 7), (17, 13), (0, 25.6), (0, 7)], ["brick", "steel", "brick", "brick"])
    if near:
        for u, v in [(809, 977), (850, 1018)]:
            post((u, v), 10, 0, 25.7, "brick")
            post((u, v), 10.5, 24.1, 26.2, "zinc")
        bar((698, 975), (803, 975), 0.45, 4, 8.9, "steel")
        for u in range(699, 805, 7):
            post((u, 975), 1.5, 0.3, 12.3, "brick")
        bar((704, 974), (803, 974), 1.5, 9.2, 9.9, "stone")

    # West-facing steel back of the left-field board. No artwork, wordmarks or graphics.
    ridge = [(750, 30), (754, 31), (758, 33.5), (762, 32.8), (768, 35),
             (774, 33.4), (777, 34), (783, 32), (789, 30)]
    if not near:
        ridge = ridge[::4]
    loft([[(u, 979, 11), (u, 983, 11), (u, 983, h), (u, 979, h)] for u, h in ridge], "steel")
    if near:
        for u, h in ridge:
            post((u, 978.6), 1.1, 10.8, h, "glass")
        for h in (15, 20, 25, 29):
            bar((750, 978.1), (789, 978.1), 0.85, h, h + 0.7, "glass")
        bar((750, 982), (789, 982), 3, 11.2, 29.5, "glass")
    bar((762, 984), (776, 984), 3, 52.3, 55.5, "steel")
    for u in (763, 775):
        bar((u, 982), (u, 985), 1.4, 10.4, 52.4, "steel")


def brace(a, b, size=0.26):
    """Thin diagonal steel between two 3D points in the rack plane."""
    v = (Vector(b) - Vector(a)).normalized()
    side = Vector((-v.y, v.x, 0)).normalized() * (size / 2)
    up = v.cross(side)
    loft([[Vector(end) + i * side + j * up for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
          for end in (a, b)], "steel")


def lighting(near):
    if near:
        for i in range(3):
            a = 34 + i * 6.1
            brace((763, 984, a), (775, 984, a + 6.1), 0.45)
            brace((775, 984, a), (763, 984, a + 6.1), 0.45)
        for u in (763, 775):
            brace((u, 984, 46), (u + (5 if u == 763 else -5), 984, 52.5), 0.38)
    for a, b, n in [((652, 1053), (641.5, 1115), 6), ((703, 1187), (766.5, 1187), 6),
                    ((847, 1053), (847, 1093), 4)]:
        p, q = Vector(a), Vector(b)
        along = (q - p).normalized()
        bar(p, q, 2.5, 50.5, 53.5, "steel")
        count = n if near else (3 if n == 6 else 2)
        for i in range(count):
            inset = along * (1.2 if near else 0.9)
            center = (p + inset).lerp(q - inset, i / (count - 1))
            if near:
                for offset in (-0.85, 0.85):
                    post(center + along * offset, 0.59, 36.4, 50.8)
                for j in range(3):
                    delta = along * (0.85 if j % 2 == 0 else -0.85)
                    brace((*center + delta, 38 + 4.25 * j), (*center - delta, 42.25 + 4.25 * j))
            else:
                post(center, 1.8, 36.4, 50.8)
        if near:
            for i in range(n - 1):
                start = p.lerp(q, i / (n - 1)) + along * 0.8
                end = p.lerp(q, (i + 1) / (n - 1)) - along * 0.8
                bar(start, end, 2.7, 51, 52.9, "zinc")


def make(near):
    vertices.clear()
    faces.clear()
    stands(near)
    gatehouses(near)
    outfield(near)
    lighting(near)

    name = "coors_near" if near else "coors_far"
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], [face for face, _ in faces])
    slots = sorted({color for _, color in faces})
    for key in slots:
        mat = bpy.data.materials.new("Coors_" + key)
        mat.diffuse_color = (*COLORS[key], 1)
        mesh.materials.append(mat)
    for poly, (_, key) in zip(mesh.polygons, faces):
        poly.material_index = slots.index(key)
    if mesh.validate():
        raise ValueError(f"Blender repaired the {name} source mesh")
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    assert all(e.is_contiguous for e in bm.edges)
    assert all(f.calc_area() > 0.001 for f in bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    bpy.context.collection.objects.link(bpy.data.objects.new(name, mesh))
    return name, len(mesh.polygons), len(slots)


def verify(path, count, slots):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    obj, = bpy.context.scene.objects
    mesh = obj.data
    assert len(mesh.polygons) == count and len(mesh.materials) == slots
    assert all(len(p.vertices) == 3 and p.area > 0.001 for p in mesh.polygons)
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    assert all(math.isfinite(c) for p in points for c in p)
    assert abs(min(p.z for p in points)) < 0.001
    assert abs(max(p.z for p in points) - 55.5) < 0.001
    assert all(1120 < p.x < 1480 and -650 < p.y < -260 for p in points)
    assert any((p - Vector(world(664, 1015, 37.9))).length < 0.002 for p in points)
    assert any(abs(p.z - EAVE) < 0.002 for p in points)
    # Recast from the city datum through the actual imported surface. Both
    # distance variants must preserve the opening, cantilever and all four racks.
    def roof(u, v):
        hit, point, _, _ = obj.ray_cast(Vector(world(u, v, 80)), (0, 0, -1))
        return point.z if hit else None

    assert roof(750, 1090) is None
    assert 38 < roof(782, 1182) < 39.4
    for u, v, top in [(769, 984, 55.5), (647, 1083, 53.5),
                      (735, 1187, 53.5), (847, 1074, 53.5)]:
        assert abs(roof(u, v) - top) < 0.002
    print(f"{path.name}: {count} triangles, {slots} slots, {path.stat().st_size} bytes")


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if any(folder.iterdir()):
        raise SystemExit("Choose an empty output directory.")
    for detail in (True, False):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        model, triangles, materials = make(detail)
        assert triangles <= (5000 if detail else 600)
        assert materials <= (5 if detail else 3)
        path = folder / (model + ".glb")
        bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_yup=True,
                                  export_animations=False, export_extras=False, export_texcoords=False)
        verify(path, triangles, materials)
