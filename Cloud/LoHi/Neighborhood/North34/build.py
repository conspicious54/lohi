"""Blender 4.3+ background export and optional architectural model view."""
import argparse
import json
from math import radians
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from block import COLORS, FOOT, GROUND_FT, HERE, ORIGIN, Shell, require, select


def color(hex_code):
    return tuple((int(hex_code[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4)) + (1,)


def material(key, tint):
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = color(tint)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = mat.diffuse_color
    glass = key in ("Glass", "Glint")
    node.inputs["Roughness"].default_value = .22 if glass else .77
    node.inputs["Metallic"].default_value = .33 if glass else .04
    return mat


def export(rows, target):
    palette = {k: material(k, v) for k, v in COLORS.items()}
    for row in rows:
        shell = Shell(row)
        name = "North34_" + str(shell.key)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(shell.vertices, [], shell.faces)
        require(not mesh.validate(), f"Unexpected repairs in {name}")
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        for field in ("BUILDING_I", "GROUND_ELE", "BLDG_HEIGH"):
            obj[field] = row[field]
        obj["district_origin_east_south_m"] = list(ORIGIN)
        obj["reference_elevation_ft"] = GROUND_FT
        indices = {}
        for face, key in zip(mesh.polygons, shell.palette, strict=True):
            if key not in indices:
                indices[key] = len(indices)
                mesh.materials.append(palette[key])
            face.material_index = indices[key]
        obj.select_set(True)
    result = bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB",
                                       export_extras=True, export_yup=True, use_selection=True)
    require(result == {"FINISHED"}, "GLB export failed")


def present(rows, target, draft):
    """Add render-only context after export. Keep geometry changes out of GLB."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4 if draft else 44
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 2250
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 50 if draft else 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    world = scene.world.node_tree.nodes.get("Background")
    world.inputs[0].default_value = (.83, .91, 1, 1)
    world.inputs[1].default_value = 1.12
    tones = {key: material(key, value) for key, value in
             {"Table": "c8d8d8", "Plinth": "f9eee0", "Paving": "d5cbb9",
              "Asphalt": "65767d", "Yard": "b6bf8d", "Line": "fff9d8",
              "Trunk": "674631", "Leaf": "7a9957", "Shade": "507551",
              "Light": "9bb35f", "Edge": "eee3d4"}.items()}

    def slab(x0, x1, y0, y1, z0, z1, key):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))
        ob = bpy.context.object
        ob.scale = (x1-x0, y1-y0, z1-z0)
        ob.data.materials.append(tones[key])

    slab(-500, 500, -500, 500, -4, -3.85, "Table")
    slab(-71, 81, 7, 73, -3.85, -2.1, "Plinth")
    slab(-71, 81, 7, 73, -2.1, -1.3, "Asphalt")
    # Stepped exhibition base. Each pad terminates at the recorded building base.
    limits = []
    for row in rows:
        xs = [p[0] - ORIGIN[0] for p in row["rings"][0]]
        limits.append((min(xs), max(xs)))
    dividers = [-59.2] + [(a[1] + b[0]) / 2 for a, b in zip(limits, limits[1:])] + [66.9]
    for i, row in enumerate(rows):
        left, right = dividers[i:i+2]
        z = (row["GROUND_ELE"] - GROUND_FT) * FOOT
        slab(left, right, 21.7, 73, -1.3, z - .03, "Paving")
        slab(left+.03, right-.03, 24.9, 72.9, z-.03, z-.005, "Yard")
        slab(left+.015, right-.015, 21.65, 21.94, z-.20, z, "Edge")
    for x in (-64, 72.3):
        for j in range(7):
            slab(x - 4.1 + j * 1.25, x - 3.53 + j * 1.25, 23.4, 26.6, -1.3, -1.28, "Line")
    for x in range(-67, 80, 9):
        slab(x, x + 3.5, 16.95, 17.10, -1.3, -1.28, "Line")

    rng = random.Random(3421)
    for tree in json.loads((HERE / "context.json").read_text())["trees"]:
        x, y = tree["x"] - ORIGIN[0], ORIGIN[1] - tree["y"]
        idx = min(range(len(rows)), key=lambda i: abs(x - sum(limits[i]) / 2))
        z = (rows[idx]["GROUND_ELE"] - GROUND_FT) * FOOT
        scale = rng.uniform(.65, 1.02)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.155, depth=3.9*scale,
                                            location=(x, y, z + 1.89*scale))
        bpy.context.object.data.materials.append(tones["Trunk"])
        for j, (u, v, h, size) in enumerate([(-.85, .22, 3.66, 1.55), (.87, .29, 3.8, 1.62),
                                             (.14, -.82, 4.53, 1.72), (-.4, .15, 5.66, 1.5)]):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=size * scale,
                                                  location=(x + u*scale, y + v*scale, z + h*scale))
            crown = bpy.context.object
            crown.rotation_euler.z = rng.uniform(0, 6)
            crown.scale.z = 1.14
            crown.data.materials.append(tones[rng.choice(["Leaf", "Shade", "Light"])])
    bpy.ops.object.light_add(type="SUN", location=(0, 0, 50))
    sun = bpy.context.object
    sun.rotation_euler = Vector((.58, .72, -.95)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 4.1
    sun.data.angle = radians(6)
    sun.data.color = (1, .87, .7)
    bpy.ops.object.camera_add(location=(32, -144, 116))
    cam = bpy.context.object
    cam.rotation_euler = (Vector((4.5, 39.5, 1.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 172
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous", type=Path, default=HERE.parent / "Review/city.json")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rows, _ = select(args.previous)
    output = args.output.resolve()
    output.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    export(rows, output / "North34.glb")
    if args.render:
        present(rows, output / "North34.png", args.draft)
