"""Blender 4.3, background mode. Only the five candidate exteriors go into the GLB."""

import argparse
import json
import sys
from math import radians, sqrt
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frontages import SITES, Geometry, candidate

COLORS = {
    "umber": "713e34",
    "red": "a75f4d",
    "blond": "bf9c75",
    "slate": "39434c",
    "pine": "2b504a",
    "cedar": "bc7945",
    "terra": "90513b",
    "stone": "bda993",
    "sand": "e0bb8d",
    "cream": "ede3cb",
    "metal": "566068",
    "iron": "232930",
    "brass": "d1a260",
    "oak": "714832",
    "lamp": "ffcd89",
    "spruce": "1d584f",
    "wine": "94392f",
    "roof": "7c8082",
    "flash": "aeb3b3",
    "cap": "c5beb2",
    "sky": "7898ac",
    "deep": "273e4e",
    "glaze": "476878",
    "dusk": "5e726f",
    "clay": "ccbfa9",
    "ground": "8a927e",
    "sidewalk": "c3bcaa",
    "lane": "62686b",
    "joint": "817d72",
}
# Eye and look-at use the rotated coordinates from records.json.
VIEWS = {
    "Fifteenth": ((-265, -8.4, 1.63), (-246, 8.05, 4.52), 24),
    "Rise": ((-217, -10.6, 1.63), (-232, 7.3, 6.78), 24),
    "Sixteenth": ((-137.9, 6.1, 1.63), (-120, -12.4, 4.63), 24),
    "Storefronts": ((-76, 4.3, 1.63), (-93, -13, 4.17), 24),
    "Crossing": ((-21.7, 7.5, 1.63), (-39, -13.3, 4.85), 24),
    "Stoop": ((-42.85, -8.24, 1.63), (-37.55, -12.3, 2.43), 21),
    "Plan": ((-139, 0, 265), (-139, 0, 0), 276),
}


def xyz(u, v, z):
    return Vector(((u - v) / sqrt(2), (u + v) / sqrt(2), z))


def rgb(hex_code):
    return tuple((int(hex_code[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1.0,)


def palette():
    table = {}
    for name, code in COLORS.items():
        m = bpy.data.materials.new("Boulder_" + name)
        m.use_nodes = True
        shader = m.node_tree.nodes.get("Principled BSDF")
        base = rgb(code)
        m.diffuse_color = base
        shader.inputs["Base Color"].default_value = base
        rough = 0.69
        if name in {"glaze", "sky", "deep", "dusk"}:
            shader.inputs["Metallic"].default_value = 0.42
            rough = 0.19
        if name in {"metal", "iron", "brass", "flash"}:
            shader.inputs["Metallic"].default_value = 0.58
            rough = 0.37
        if name == "lamp":
            shader.inputs["Emission Color"].default_value = base
            shader.inputs["Emission Strength"].default_value = 2.2
        shader.inputs["Roughness"].default_value = rough
        table[name] = m
    return table


def masonry(table):
    # Cycles review enhancement only. The interchange model keeps simple PBR materials.
    for name in ["umber", "red", "blond"]:
        m = table[name]
        n, l = m.node_tree.nodes, m.node_tree.links
        shader = n.get("Principled BSDF")
        brick = n.new("ShaderNodeTexBrick")
        brick.location = (-485, 205)
        brick.inputs["Scale"].default_value = 1.0
        brick.inputs["Brick Width"].default_value = 0.244
        brick.inputs["Row Height"].default_value = 0.086
        brick.inputs["Mortar Size"].default_value = 0.0042
        brick.inputs["Mortar Smooth"].default_value = 0.1
        base = rgb(COLORS[name])
        for label, f in [("Color1", 0.77), ("Color2", 1.19), ("Mortar", 1.62)]:
            brick.inputs[label].default_value = tuple(v * f for v in base[:3]) + (1.0,)
        uv = n.new("ShaderNodeTexCoord")
        uv.location = (-735, 188)
        l.new(uv.outputs["UV"], brick.inputs["Vector"])
        l.new(brick.outputs["Color"], shader.inputs["Base Color"])
        bump = n.new("ShaderNodeBump")
        bump.location = (-185, -70)
        bump.inputs["Strength"].default_value = 0.21
        bump.inputs["Distance"].default_value = 0.008
        l.new(brick.outputs["Fac"], bump.inputs["Height"])
        l.new(bump.outputs["Normal"], shader.inputs["Normal"])


def instantiate(model, collection, table):
    for (address, role), solids in model.meshes.items():
        verts, faces, surfaces = [], [], []
        for points, indices, material in solids:
            start = len(verts)
            verts.extend(xyz(*p) for p in points)
            faces.extend(tuple(i + start for i in face) for face in indices)
            surfaces.extend([material] * len(indices))
        mesh = bpy.data.meshes.new("Boulder_" + address + "_" + role)
        mesh.from_pydata(verts, [], faces)
        slots = list(dict.fromkeys(surfaces))
        for name in slots:
            mesh.materials.append(table[name])
        for f, name in zip(mesh.polygons, surfaces):
            f.material_index = slots.index(name)
        if mesh.validate():
            raise ValueError("Invalid input " + mesh.name)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        if not all(e.is_manifold for e in bm.edges):
            raise ValueError("Open input " + mesh.name)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new()
        for f in mesh.polygons:
            nx, ny, nz = f.normal
            for index in f.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[index].vertex_index].co
                uv.data[index].uv = (x, y) if abs(nz) > 0.9 else (-ny * x + nx * y, z)
        ob = bpy.data.objects.new(mesh.name, mesh)
        collection.objects.link(ob)


def export_and_verify(out):
    path = out / "Boulder.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_yup=True)
    source = {o.name: o for o in bpy.context.scene.objects}
    for o in source.values():
        o.name = "source_" + o.name
    bpy.ops.import_scene.gltf(filepath=str(path))
    triangles = {}
    for o in list(bpy.context.scene.objects):
        if o.name.startswith("source_"):
            continue
        original = source[o.name]
        me = o.data
        if len(me.polygons) != len(original.data.polygons):
            raise ValueError("Triangle count changed " + o.name)
        coords = np.array([tuple(o.matrix_world @ v.co) for v in me.vertices])
        faces = np.array([tuple(f.vertices) for f in me.polygons])
        t = coords[faces]
        if not np.isfinite(t).all():
            raise ValueError("Non-finite vertices")
        normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        face_normals = np.array([tuple(o.matrix_world.to_3x3() @ f.normal) for f in me.polygons])
        if np.min((face_normals * normals).sum(axis=1)) < 1e-8:
            raise ValueError("Degenerate triangle " + o.name)

        # Compare oriented geometry including duplicates, allowing cyclic index changes.
        def ordered(points):
            code = np.round(points, 4)
            keys = []
            for tri in code:
                row = list(map(tuple, tri))
                keys.append(min(tuple(row[i:] + row[:i]) for i in range(3)))
            return sorted(keys)

        mesh = original.data
        old = np.array([tuple(v.co) for v in mesh.vertices])
        before = old[np.array([tuple(p.vertices) for p in mesh.polygons])]
        if ordered(before) != ordered(t):
            raise ValueError("Geometry changed " + o.name)
        # Back to the rotated street frame for the independent tests.
        triangles[o.name] = t @ np.array([[1, -1, 0], [1, 1, 0], [0, 0, sqrt(2)]]) / sqrt(2)
        bpy.data.objects.remove(o, do_unlink=True)
    if set(triangles) != set(source):
        raise ValueError("Incomplete reimport")
    for key, o in source.items():
        o.name = key
    np.savez_compressed(out / "reload.npz", **triangles)
    print("Reopened", len(triangles), "meshes,", sum(map(len, triangles.values())), "triangles")


def collection(scene, label):
    col = bpy.data.collections.new(label)
    scene.collection.children.link(col)
    return col


def context(table, scene):
    mass = Geometry()
    for k, record in SITES.items():
        mass.site = k
        mass.slab(record["outline"], 0, record["BLDG_HEIGH"] * 0.3048, "clay", "record")
    before = collection(scene, "01 | Before • reported heights")
    instantiate(mass, before, table)
    guide = Geometry()

    def strip(u1, u2, v1, v2, height, mat):
        guide.slab([(u1, v1), (u2, v1), (u2, v2), (u1, v2)], -0.31, height, mat)

    strip(-650, 430, -600, 600, -0.20, "ground")
    strip(-305, 60, -30, 30, -0.15, "sidewalk")
    strip(-305, 60, -7.23, 3.21, -0.055, "lane")
    for lo, hi in [(-20, -7.22), (3.2, 21)]:
        strip(-305, 60, lo, hi, 0, "sidewalk")
        for i in range(-287, 31, 2):
            strip(i - 0.006, i + 0.006, lo, hi, 0.001, "joint")
        for v in [3.36, 5.95] if lo > 0 else [-7.39, -10.44]:
            strip(-305, 60, v - 0.012, v + 0.012, 0.001, "joint")
    instantiate(guide, collection(scene, "00 | Flat proxy • no street export"), table)
    return before


def configure(scene, width, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 0.59)
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Open daylight")
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (0.51, 0.67, 0.95, 1)
    sky.inputs["Strength"].default_value = 0.83
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy = 3.35
    sun.angle = radians(5)
    sun.color = (1.0, 0.84, 0.66)
    light = bpy.data.objects.new("Sun", sun)
    scene.collection.objects.link(light)
    for key, (eye, target, lens) in VIEWS.items():
        camera = bpy.data.cameras.new(key)
        ob = bpy.data.objects.new(key, camera)
        scene.collection.objects.link(ob)
        ob.location = xyz(*eye)
        ob.rotation_euler = (xyz(*target) - ob.location).to_track_quat("-Z", "Y").to_euler()
        if key == "Plan":
            camera.type = "ORTHO"
            camera.ortho_scale = lens
            ob.rotation_euler = (0, 0, radians(45))
        else:
            camera.lens = lens
        camera.clip_end = 1000
    return light


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument("--views", nargs="*", choices=list(VIEWS), default=list(VIEWS))
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    table = palette()
    design = candidate()
    after = collection(scene, "02 | Candidate • five frontages")
    instantiate(design, after, table)
    export_and_verify(out)
    masonry(table)
    before = context(table, scene)
    light = configure(scene, args.width, args.samples)
    (out / "entries.json").write_text(json.dumps(design.entries, indent=2))
    (out / "cameras.json").write_text(json.dumps(VIEWS, indent=2))

    def point_camera(key):
        scene.camera = scene.objects[key]
        sign = 1 if key in ("Fifteenth", "Rise") else -1
        light.rotation_euler = xyz(0.55, sign, -1.36).to_track_quat("-Z", "Y").to_euler()
        scene.render.resolution_y = round(args.width * (0.32 if key == "Plan" else 0.59))

    for key in args.views:
        point_camera(key)
        for label in ("before", "after"):
            before.hide_viewport = before.hide_render = label != "before"
            after.hide_viewport = after.hide_render = label == "before"
            scene.render.filepath = str(out / (key + "-" + label + ".png"))
            bpy.ops.render.render(write_still=True)
    point_camera("Crossing")
    before.hide_viewport = before.hide_render = True
    after.hide_viewport = after.hide_render = False
    scene.render.filepath = "//"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Boulder.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(out / "Boulder.blend"))
    assert len(bpy.data.collections["02 | Candidate • five frontages"].objects) == len(
        design.meshes
    )


if __name__ == "__main__":
    main()
