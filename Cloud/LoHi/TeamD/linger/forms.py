"""Small closed solids in district metres. Only flush() changes basis to Blender."""

from collections import defaultdict
from math import ceil, cos, pi, sin

import bpy
import numpy as np
from mathutils import Vector

ORIGIN = (-185, 87, 0)
PALETTE = {
    "brick": "854c39",
    "buff": "ceaa7d",
    "concrete": "aa9c8b",
    "flashing": "777976",
    "steel": "283036",
    "iron": "141d22",
    "bronze": "655144",
    "rubber": "171e24",
    "chrome": "bfc8c3",
    "glass": "325362",
    "sky": "54717c",
    "shade": "1c333a",
    "light": "ffeeaa",
    "tube": "fffcd5",
    "neon": "28cfff",
    "navy": "17427a",
    "enamel": "efe5c3",
    "slate": "5a5f5d",
    "tile": "ae6f46",
    "wood": "764531",
    "cedar": "945535",
    "teal": "05677a",
    "butter": "e5aa38",
    "van": "efe9d6",
    "olive": "767433",
    "paper": "f7eacf",
    "black": "17212a",
    "base": "c8c0ad",
    "soil": "806d56",
    "plant": "4f6634",
    "leaf": "78914c",
}
MATERIALS = {}
BATCHES = defaultdict(lambda: ([], [], []))
UP = Vector((0, 0, 1))


def local(p):
    x, y, z = p
    return x - ORIGIN[0], ORIGIN[1] - y, z


def masonry(name, rgb):
    """A repeat spans 3.36 x 2.40 m. Stagger 16 stretchers over 32 courses."""
    w, h = 1024, 768
    v, u = np.indices((h, w))
    row, b = divmod(v, 24)
    col, a = divmod(u + (row % 2) * 32, 64)
    rng = np.random.default_rng(38961)
    pigment = rng.normal(1.0, 0.115, (32, 16, 1)) + rng.normal(0, 0.025, (32, 16, 3))
    clay = pigment[row, col % 16] * rgb
    mortar = np.array([0.65, 0.60, 0.51])
    edge = np.minimum(np.minimum(a, 63 - a), np.minimum(b, 23 - b))
    noise = rng.normal(0, 0.035, (h, w, 1))
    colors = np.where((edge < 1)[..., None], mortar, clay)
    colors *= np.where((a == 1) | (b == 1), 0.70, np.where(b == 22, 1.14, 1))[..., None]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(colors + noise, 0.01, 1)
    image = bpy.data.images.new(name + "_running_bond", w, h, alpha=False)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def material(name):
    if name in MATERIALS:
        return MATERIALS[name]
    mat = bpy.data.materials.new("Linger_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    rgb = np.array(list(bytes.fromhex(PALETTE[name]))) / 255
    color = (*np.power(rgb, 2.2), 1.0)
    mat.diffuse_color = color
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = 0.74
    if name in {"brick", "buff"}:
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = masonry(name, rgb)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if name in {"steel", "iron", "flashing", "chrome", "bronze"}:
        bsdf.inputs["Metallic"].default_value = 0.60
        bsdf.inputs["Roughness"].default_value = 0.36
    if name in {"glass", "sky", "shade"}:
        bsdf.inputs["Metallic"].default_value = 0.32
        bsdf.inputs["Roughness"].default_value = 0.16
    if name in {"tube", "neon", "light"}:
        bsdf.inputs["Emission Color"].default_value = color
        bsdf.inputs["Emission Strength"].default_value = {"tube": 6, "neon": 8, "light": 3}[name]
    MATERIALS[name] = mat
    return mat


def group(name):
    global current
    current = name


def flush():
    objects = []
    for name, (points, faces, colors) in BATCHES.items():
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([local(p) for p in points], [], [face[::-1] for face in faces])
        if mesh.validate(verbose=True):
            raise ValueError("invalid mesh in " + name)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        objects.append(obj)
        palette = list(dict.fromkeys(colors))
        for color in palette:
            mesh.materials.append(material(color))
        tiles = set(palette) & {"brick", "buff"}
        if tiles:
            uv = mesh.uv_layers.new(name="Coursing")
        for poly, color in zip(mesh.polygons, colors, strict=True):
            poly.material_index = palette.index(color)
            if color in tiles:
                axis = 1 if abs(poly.normal.x) > 0.5 else 0
                for i in poly.loop_indices:
                    p = mesh.vertices[mesh.loops[i].vertex_index].co
                    uv.data[i].uv = p[axis] / 3.36, (p.z if abs(poly.normal.z) < 0.5 else p.y) / 2.4
    BATCHES.clear()
    return objects


def sweep(mat, sections):
    """Connect equal-sized rings with positive winding along the sweep."""
    pts, faces, colors = BATCHES[current]
    n = len(sections[0])
    start = len(pts)
    for section in sections:
        pts.extend(section)
    faces.append(tuple(range(start + n - 1, start - 1, -1)))
    for i in range(start, len(pts) - n, n):
        for j in range(n):
            k = i + (j + 1) % n
            faces.append((i + j, k, k + n, i + j + n))
    faces.append(tuple(range(len(pts) - n, len(pts))))
    colors.extend([mat] * ((len(sections) - 1) * n + 2))


def prism(mat, polygon, low, high):
    if sum(x * v - u * y for (x, y), (u, v) in zip(polygon, polygon[1:] + polygon[:1])) < 0:
        polygon = polygon[::-1]
    sweep(mat, [[(x, y, z) for x, y in polygon] for z in (low, high)])


def box(mat, x, y, z, xx, yy, zz):
    x, xx = sorted((x, xx))
    y, yy = sorted((y, yy))
    z, zz = sorted((z, zz))
    assert min(xx - x, yy - y, zz - z) > 0.0005
    prism(mat, [(x, y), (xx, y), (xx, yy), (x, yy)], z, zz)


def rod(mat, a, b, r, sides=6, end=None):
    a, b = Vector(a), Vector(b)
    n = (b - a).normalized()
    t = n.orthogonal().normalized()
    s = n.cross(t)
    ring = [cos(q) * t + sin(q) * s for q in (2 * pi * i / sides for i in range(sides))]
    sweep(mat, [[p + d * v for v in ring] for p, d in ((a, r), (b, end if end else r))])


def rail(a, b, z, h=1.08, upright=False):
    a, b = Vector((*a, z)), Vector((*b, z))
    count = ceil((b - a).length / 1.45)
    for i in range(count + 1):
        p = a.lerp(b, i / count)
        rod("iron", p, p + h * UP, 0.041, 6)
    for d in (h, 0.075) if upright else (h, 0.84, 0.65, 0.46, 0.27, 0.08):
        rod("steel", a + d * UP, b + d * UP, 0.034 if d == h else 0.014)
    if upright:
        bars = ceil((b - a).length / 0.122)
        for i in range(1, bars):
            p = a.lerp(b, i / bars)
            rod("iron", p + 0.08 * UP, p + h * UP, 0.015, 4)
