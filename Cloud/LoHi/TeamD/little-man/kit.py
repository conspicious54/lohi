"""Small mesh primitives in local east, north, up metres. Requires Blender 4.3."""

import math
from math import cos, sin, tau

import bpy
from mathutils import Vector

Z = Vector((0, 0, 1))


def radial(angle):
    return Vector((cos(angle), sin(angle), 0))


def frame(angle, centre=(0, 0, 0)):
    """Return a map from screen-right, towards viewer, height to world XYZ."""
    forward = radial(angle)
    side = Z.cross(forward)
    origin = Vector(centre)
    return lambda x, y, z: origin + side * x + forward * y + Z * z


def material(name, rgb, rough=0.55, metal=0, glow=0):
    color = [int(rgb[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    color = tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in color)
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = m.diffuse_color
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    if glow:
        p.inputs["Emission Color"].default_value = m.diffuse_color
        p.inputs["Emission Strength"].default_value = glow
    return m


class Shape:
    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.ids, self.smooth = [], [], [], []
        self.mats = {}

    def add(self, mat, points, faces, smooth=False):
        start = len(self.verts)
        self.verts.extend(tuple(p) for p in points)
        index = self.mats.setdefault(mat, len(self.mats))
        for face in faces:
            self.faces.append(tuple(i + start for i in face))
            self.ids.append(index)
            self.smooth.append(smooth)

    def face(self, mat, *points):
        self.add(mat, points, [range(len(points))])

    def finish(self, collection):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        for m in self.mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", self.ids)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        if mesh.validate():
            raise ValueError(f"Invalid mesh in {self.name}")
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        return obj

    def slab(self, mat, xy, bottom, top):
        ring = [p[:2] for p in xy]
        n = len(ring)
        if sum(x * v - y * u for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1])) < 0:
            ring.reverse()
        points = [(x, y, z) for z in (bottom, top) for x, y in ring]
        faces = [range(n - 1, -1, -1), range(n, 2 * n)]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        self.add(mat, points, faces)

    def box(self, mat, f, x, y, z, w, d, h):
        self.slab(
            mat,
            [f(x + i * w / 2, y + j * d / 2, 0) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]],
            z - h / 2,
            z + h / 2,
        )

    def rod(self, mat, a, b, r, n=8, r2=None):
        """Tapered tube with flat ends."""
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.cross(Z if abs(axis.z) < 0.95 else Vector((1, 0, 0))).normalized()
        v = axis.cross(u)
        basis = [u * cos(tau * i / n) + v * sin(tau * i / n) for i in range(n)]
        points = [a + w * r for w in basis] + [b + w * (r if r2 is None else r2) for w in basis]
        self.add(mat, points, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], n >= 10)
        self.add(mat, points, [range(n - 1, -1, -1), range(n, n * 2)])

    def turn(self, mat, profile, n=96, xy=(0, 0), smooth=True, a=0, b=tau):
        """Revolve an ascending (radius,height) profile, leaving both ends open."""
        x, y = xy
        closed = abs(b - a - tau) < 1e-7
        count = n if closed else n + 1
        angles = [a + (b - a) * i / n for i in range(count)]
        pts = [(x + r * cos(t), y + r * sin(t), z) for r, z in profile for t in angles]
        faces = []
        for k in range(len(profile) - 1):
            for i in range(n):
                p, q = k * count + i, k * count + (i + 1) % count
                faces.append((p, q, q + count, p + count))
        self.add(mat, pts, faces, smooth)

    def disk(self, mat, r, z, n=96, xy=(0, 0), down=False):
        x, y = xy
        pts = [(x + r * cos(tau * i / n), y + r * sin(tau * i / n), z) for i in range(n)]
        self.add(mat, pts, [range(n - 1, -1, -1) if down else range(n)])


def lettering(shape, mat, font, words, width, height, transform, wrap=False):
    """Typeset an original inscription. Slice long faces to conform to the drum."""
    curve = bpy.data.curves.new("Layout", "FONT")
    curve.body = words
    curve.font = font
    curve.resolution_u = 5
    obj = bpy.data.objects.new("Layout", curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    mesh.calc_loop_triangles()
    vx = [v.co.x for v in mesh.vertices]
    vz = [v.co.y for v in mesh.vertices]

    def scale(values, size):
        lo, hi = min(values), max(values)
        return [((v - lo) / (hi - lo) - 0.5) * size for v in values]

    pts = list(zip(scale(vx, width), scale(vz, height)))

    def clip(poly, cut, keep_left):
        out = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            if p[0] <= cut if keep_left else p[0] >= cut:
                out.append(p)
            if (p[0] - cut) * (q[0] - cut) < 0:
                t = (cut - p[0]) / (q[0] - p[0])
                out.append((cut, p[1] + t * (q[1] - p[1])))
        return out

    for tri in mesh.loop_triangles:
        poly = [pts[i] for i in tri.vertices]
        low = min(p[0] for p in poly)
        high = max(p[0] for p in poly)
        steps = max(1, math.ceil((high - low) / 0.14)) if wrap else 1
        for i in range(steps):
            part = poly
            if i > 0:
                part = clip(part, low + (high - low) * i / steps, False)
            if i + 1 < steps:
                part = clip(part, low + (high - low) * (i + 1) / steps, True)
            for j in range(1, len(part) - 1):
                p, q, r = [Vector(transform(*v)) for v in [part[0], part[j], part[j + 1]]]
                if (q - p).cross(r - p).length > 1e-8:
                    shape.face(mat, p, q, r)
    obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.curves.remove(curve)
