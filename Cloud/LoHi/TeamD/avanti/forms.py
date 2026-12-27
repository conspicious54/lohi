"""Small mesh builder. Group related details by construction system for export."""

from math import ceil

import bpy
from mathutils import Vector

# sRGB design colours. No texture files or downloaded art.
PALETTE = dict(
    iron="283338",
    rim="506574",
    zinc="84949b",
    soot="182024",
    navy="293b48",
    black="121a21",
    steel="456177",
    glass="304957",
    sky="527284",
    gleam="8198a0",
    shade="24343e",
    warm="94552c",
    amber="ffb754",
    lamp="ffde99",
    canvas="f6f2dc",
    cream="e8e1cf",
    chalk="dad4bd",
    wash="bda996",
    brick="884a3b",
    clay="a6573e",
    fired="663832",
    ochre="b07853",
    wood="8d5132",
    cedar="a46039",
    board="75432b",
    oak="ad7047",
    beam="573524",
    seat="956340",
    red="ad392f",
    blue="346286",
    leaf="657541",
    sage="98a663",
    bud="db7645",
    concrete="b9b5a9",
    joint="827c72",
    tar="4a5259",
    stucco="d4cdc0",
    paving="b6afa2",
    curb="c6c1b1",
    lawn="808457",
    block="a29a8f",
    road="636465",
    base="918878",
    paper="ded2bc",
    graphite="333333",
)


def material(key):
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    node = m.node_tree.nodes.get("Principled BSDF")
    col = tuple(
        (int(c, 16) / 255) ** 2.2 for c in (PALETTE[key][i : i + 2] for i in (0, 2, 4))
    ) + (1.0,)
    node.inputs["Base Color"].default_value = col
    m.diffuse_color = col
    glazing = key in ("glass", "shade", "sky", "gleam")
    node.inputs["Roughness"].default_value = 0.22 if glazing else 0.74
    if glazing or key in ("zinc", "steel", "iron", "rim"):
        node.inputs["Metallic"].default_value = 0.40
    if key in ("amber", "lamp"):
        node.inputs["Emission Color"].default_value = col
        node.inputs["Emission Strength"].default_value = 3.0
    return m


class Parts:
    def __init__(self):
        self.batches = {}
        self.use("Frame")

    def use(self, group):
        self.batch = self.batches.setdefault(group, ([], [], []))

    def solid(self, mat, rim, offset):
        # Base winding points towards the opposite cap.
        verts, faces, mats = self.batch
        start = len(verts)
        delta = Vector(offset)
        cap = [Vector(v) for v in rim]
        n = len(cap)
        verts.extend(cap)
        verts.extend(v + delta for v in cap)
        a = list(range(start, start + n))
        faces.extend((a[::-1], [i + n for i in a]))
        for i, j in zip(a, a[1:] + a[:1]):
            faces.append((i, j, j + n, i + n))
        mats.extend([mat] * (n + 2))

    def slab(self, mat, ring, bottom, top):
        assert top > bottom
        if sum(a * d - b * c for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1])) < 0:
            ring = ring[::-1]
        self.solid(mat, [(x, y, bottom) for x, y in ring], (0, 0, top - bottom))

    def box(self, mat, x, X, y, Y, z, Z):
        assert X > x and Y > y and Z > z, (mat, x, X, y, Y, z, Z)
        self.solid(mat, [(x, y, z), (X, y, z), (X, Y, z), (x, Y, z)], (0, 0, Z - z))

    def bar(self, mat, a, b, width, depth=None):
        d = Vector(b) - Vector(a)
        assert d.length > 0.0001
        u = d.cross(
            Vector((0, 0, 1)) if abs(d.normalized().z) < 0.98 else Vector((1, 0, 0))
        )
        v = d.cross(u).normalized() * ((depth or width) / 2)
        u.normalize()
        u *= width / 2
        p = Vector(a)
        self.solid(mat, [p - u - v, p + u - v, p + u + v, p - u + v], d)

    def railing(self, a, b, mesh=True):
        p, d = Vector(a), Vector(b) - Vector(a)
        up = Vector((0, 0, 1))
        steps = ceil(d.xy.length / 1.64)
        for i in range(steps + 1):
            q = p + d * (i / steps)
            self.bar("rim", q, q + up * 1.07, 0.054)
        for h in (0.09, 1.07):
            self.bar("zinc", p + h * up, p + d + h * up, 0.061)
        if mesh:
            for i in range(1, 8):
                h = 0.09 + 0.1225 * i
                self.bar("rim", p + h * up, p + d + h * up, 0.012)
            for i in range(1, steps * 12):
                if i % 12:
                    q = p + d * (i / (steps * 12))
                    self.bar("rim", q + up * 0.09, q + up * 1.07, 0.012)

    def finish(self, collection):
        result = []
        for name, (v, f, keys) in self.batches.items():
            if not v:
                continue
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(v, [], f)
            slots = list(dict.fromkeys(keys))
            for key in slots:
                mesh.materials.append(material(key))
            mesh.polygons.foreach_set("material_index", [slots.index(k) for k in keys])
            assert not mesh.validate(), name
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            collection.objects.link(obj)
            result.append(obj)
        return result
