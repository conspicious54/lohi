"""Blender 4.3 headless build. Invoke with -- OUT [--width W --samples N]."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

source = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(source))
from can import Palette, make_can
from court import make_court
from kit import Shape, Z, frame, material

site = json.loads((source / "site.json").read_text())
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("output", type=Path)
p.add_argument("--width", type=int, default=1280)
p.add_argument("--samples", type=int, default=16)
p.add_argument(
    "--font", type=Path, default=Path("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf")
)
p.add_argument("--skip-renders", action="store_true")
p.add_argument("--after-only", action="store_true")
p.add_argument("--views", nargs="+", choices=("Approach", "Queue", "Overhead"))
args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def group(name):
    collection = bpy.data.collections.new(name)
    sc.collection.children.link(collection)
    return collection


def light():
    sc.render.engine = "CYCLES"
    sc.cycles.samples = args.samples
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = False
    sc.render.resolution_percentage = 100
    sc.render.resolution_x = args.width
    sc.render.resolution_y = round(args.width * 0.625)
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.19
    sc.world = bpy.data.worlds.new("Front Range daylight")
    sc.world.use_nodes = True
    nt = sc.world.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = 0.56
    sky.sun_rotation = 1.02
    nt.links.new(sky.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = 0.215
    sun = bpy.data.lights.new("Daylight", "SUN")
    sun.energy = 5.6
    sun.color = (1, 0.857, 0.693)
    sun.angle = 0.118
    lamp = bpy.data.objects.new("Daylight", sun)
    sc.collection.objects.link(lamp)
    lamp.rotation_euler = Vector((-0.76, -0.65, -0.95)).to_track_quat("-Z", "Y").to_euler()


def patina(m, scale, distance):
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Detail"].default_value = 4
    tex.location = (-710, -250)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.245
    bump.inputs["Distance"].default_value = distance
    bump.location = (-375, -355)
    uv = nt.nodes.new("ShaderNodeTexCoord")
    uv.location = (-965, -250)
    nt.links.new(uv.outputs["Object"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])


def comparison(context, before):
    mass = material("Neutral massing", "938e86", 0.84)
    masonry = material("West massing", "73645d", 0.87)
    proxy = material("Reference drum", "bcb9b3", 0.76)
    for item in site["buildings"]:
        s = Shape("Denver " + str(item["id"]))
        is_can = item["id"] == 38776
        context_mat = masonry if item["id"] == 38961 else mass
        s.slab(proxy if is_can else context_mat, item["outline"], 0, item["height_ft"] * 0.3048)
        s.finish(before if is_can else context)
    concrete = material("Study ground", "998f82", 0.94)
    street = material("Street proxy", "777777", 0.78)
    s = Shape("Flat study surround")
    s.box(concrete, frame(0), 0, 0, -0.118, 300, 300, 0.218)
    for name, line in site["streets"].items():
        a, b = line[0], line[-1]
        if name == "N TEJON ST":
            continue
        u, v = (Vector((*point, 0)) for point in (a, b))
        n = (v - u).normalized().cross(Z) * 5
        s.slab(
            street, [u + n, v + n, v - n, u - n], -0.035, -0.003 if name == "16TH ST" else -0.004
        )
    s.finish(context)


def camera(name, eye, target, lens, overhead=False):
    obj = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    sc.collection.objects.link(obj)
    obj.location = eye
    if overhead:
        obj.data.type = "ORTHO"
        obj.data.ortho_scale = lens
        obj.rotation_euler = (0, 0, 0)
    else:
        obj.data.lens = lens
        obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    return obj


def compare():
    model = group("38776 proposal")
    font = bpy.data.fonts.load(str(args.font.resolve()))
    m = Palette(font)
    make_can(model, m)
    make_court(model, m)
    bpy.data.fonts.remove(font)
    # Only the eight proposal meshes exist when the GLB is serialized.
    bpy.ops.export_scene.gltf(
        filepath=str(out / "LittleMan.glb"),
        export_format="GLB",
        export_yup=True,
        export_materials="EXPORT",
    )
    count = sum(len(obj.data.loop_triangles) for obj in model.objects)
    print("Proposal", len(model.objects), "meshes,", count, "triangles", flush=True)
    for mat in (m.shell, m.zinc):
        patina(mat, 3.3, 0.021)
        nt = mat.node_tree
        tone = nt.nodes.new("ShaderNodeValToRGB")
        tone.location = (-360, 265)
        dark = mat.diffuse_color[:3]
        tone.color_ramp.elements[0].color = tuple(c * 0.55 for c in dark) + (1,)
        tone.color_ramp.elements[1].color = tuple(c * 1.37 for c in dark) + (1,)
        nt.links.new(nt.nodes["Noise Texture"].outputs["Fac"], tone.inputs["Fac"])
        nt.links.new(tone.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    for mat in m.walk:
        patina(mat, 31, 0.011)
    context = group("Preview only - adjacent records and flat grade")
    before = group("Preview only - 38776 record extrusion")
    comparison(context, before)
    light()
    cams = [
        camera("Approach", (13.30, 8.37, 1.64), (0, 0.34, 4.13), 28),
        camera("Queue", (6.76, 5.23, 1.64), (1.52, 1.29, 1.624), 30),
        camera("Overhead", (0, 1.75, 38), (0, 1.75, 0), 26.8, True),
    ]
    sc.camera = cams[0]
    before.hide_render = True
    before.hide_viewport = True
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "LittleMan.blend"))
    if not args.skip_renders:
        for phase in ["after"] if args.after_only else ["before", "after"]:
            before.hide_render = phase == "after"
            model.hide_render = phase == "before"
            for cam in cams:
                if args.views and cam.name not in args.views:
                    continue
                sc.camera = cam
                sc.render.filepath = str(out / (cam.name + "-" + phase + ".png"))
                bpy.ops.render.render(write_still=True)
    bpy.ops.wm.open_mainfile(filepath=str(out / "LittleMan.blend"))
    loaded = bpy.data.collections["38776 proposal"].objects
    assert sum(len(o.data.loop_triangles) for o in loaded) == count
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out / "LittleMan.glb"))
    meshes = [o.data for o in bpy.context.scene.objects if o.type == "MESH"]
    assert sum(len(mesh.loop_triangles) for mesh in meshes) == count
    print("Reloaded proposal in Blender scene and GLB,", count, "triangles")


if __name__ == "__main__":
    compare()
