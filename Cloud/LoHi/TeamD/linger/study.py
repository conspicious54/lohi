"""Build and verify the Linger exterior. Run in Blender 4.3, see README.md."""

import argparse
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from building import entrance, shell
from forms import flush, group, local, material, prism
from lettering import rooftop
from terrace import furnishings, roofs, trucks

VIEWS = {
    # District east, south and height relative to the review datum in metres.
    "Plaza": ((-139.6, 66.3, 1.75), (-170.8, 82.5, 7.94), 30.8),
    "Entry": ((-189.90, 64.2, 4.12), (-181.25, 70.6, 5.71), 28),
    "Letters": ((-162.4, 96.1, 14.4), (-176.50, 79.7, 14.21), 30),
    "Roof": ((-146, 125, 61), (-184, 86.65, 6.2), 77),
}


def build():
    data = json.loads((HERE / "survey.json").read_text())
    records = [r for r in data["outlines"]["records"] if r["BUILDING_I"] == 38961]
    assert len(records) == 2
    shell()
    entrance()
    roofs(records)
    trucks()
    furnishings()
    rooftop()
    return flush(), records


def stats(objects):
    totals = {}
    for obj in objects:
        if obj.type == "MESH":
            obj.data.calc_loop_triangles()
            totals[obj.name] = len(obj.data.loop_triangles)
    return totals


def massing(records):
    lower, upper = sorted(records, key=lambda r: r["BLDG_HEIGH"])
    base = 0.3048 * lower["GROUND_ELE"] - 1600
    level = base + 0.3048 * lower["BLDG_HEIGH"]
    group("Review_Records")
    prism("base", lower["parts"][0][:-1], base, level)
    prism("base", upper["parts"][0][:-1], level, base + 0.3048 * upper["BLDG_HEIGH"])
    return flush()


def preview_scene(scene):
    # A graded plane just for contact shadows. No public street or landscape mesh is exported.
    xs = [-350, -206, -200, -183, -168, -159, -130, 40]
    heights = [3.72, 3.72, 3.41, 1.93, 0.63, 0.14, 0.13, 0.13]
    vertices = [local((x, y, z)) for x, z in zip(xs, heights) for y in (-100, 250)]
    mesh = bpy.data.meshes.new("Review_grade")
    mesh.from_pydata(vertices, [], [(i, i + 1, i + 3, i + 2) for i in range(0, len(vertices) - 2, 2)])
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material("concrete"))

    world = scene.world
    world.use_nodes = True
    world.cycles.sample_map_resolution = 512
    tree = world.node_tree
    sky = tree.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_elevation = math.radians(25)
    sky.sun_rotation = math.radians(120)
    sky.sun_disc = False
    sky.air_density = 1.12
    bg = tree.nodes["Background"]
    tree.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.38
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.rotation_euler = Vector((-1, -0.48, -0.93)).to_track_quat("-Z", "Y").to_euler()
    sun.data.energy = 3.7
    sun.data.color = (1, 0.81, 0.61)
    sun.data.angle = 0.155

    cams = {}
    for key, (eye, target, lens) in VIEWS.items():
        bpy.ops.object.camera_add(location=local(eye))
        cam = bpy.context.object
        cam.name = "Review_" + key
        cam.rotation_euler = (Vector(local(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = lens
        if key == "Roof":
            cam.data.type = "ORTHO"
            cam.data.ortho_scale = lens
        cams[key] = cam
    return cams


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("out", type=Path)
    cli.add_argument("--width", type=int, default=1100)
    cli.add_argument("--samples", type=int, default=10)
    cli.add_argument("--views", nargs="*", choices=VIEWS, default=list(VIEWS))
    cli.add_argument("--proposed-only", action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Linger_sky")
    objects, records = build()
    triangles = stats(objects)
    glb = str(out / "Linger.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True)
    reference = massing(records)
    cams = preview_scene(scene)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 3
    scene.cycles.sample_clamp_indirect = 6
    scene.cycles.use_denoising = False
    scene.render.resolution_x = args.width
    scene.render.resolution_y = round(args.width * 0.65)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = -0.48
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.camera = cams["Plaza"]
    for obj in reference:
        obj.hide_render = True
        obj.hide_viewport = True
    blend = str(out / "Linger.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    for proposed in [True] if args.proposed_only else [True, False]:
        for obj in objects:
            obj.hide_render = not proposed
        for obj in reference:
            obj.hide_viewport = proposed
            obj.hide_render = proposed
        for key in args.views:
            scene.camera = cams[key]
            scene.render.filepath = str(out / (key + ("_study" if proposed else "_massing") + ".png"))
            bpy.ops.render.render(write_still=True)
    bpy.ops.wm.open_mainfile(filepath=blend)
    assert triangles == stats(o for o in bpy.context.scene.objects if o.name.startswith("Linger_"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    reloaded = stats(bpy.context.scene.objects)
    assert triangles == reloaded, (triangles, reloaded)
    result = {
        "triangles": sum(triangles.values()),
        "groups": triangles,
        "blend_and_glb_reopened": True,
        "views": VIEWS,
    }
    (out / "scene.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    main()
