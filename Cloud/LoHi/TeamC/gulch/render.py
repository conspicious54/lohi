"""Private Blender review of the HALL files, with water only for visual reference."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Pipeline"))
import hall

folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.render.resolution_x, scene.render.resolution_y = 1280, 800
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.cycles.samples = 10
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = False
scene.view_settings.look = "AgX - Medium High Contrast"
scene.world = bpy.data.worlds.new("Open sky")
scene.world.color = (.34, .49, .66)


def link(label, data):
    obj = bpy.data.objects.new(label, data)
    scene.collection.objects.link(obj)
    return obj


for name in ("Banks", "Shore", "Concrete", "SlabEdges", "Rails", "Plants", "WaterReference"):
    _, v, f = next(hall.sections(folder / (name + ".hall")))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((v["pos"] * [.01, -.01, .01]).tolist(), [], f.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError(name + " needed repair")
    obj = link(name, mesh)
    colors = mesh.color_attributes.new(name="tint", type="FLOAT_COLOR", domain="POINT")
    rgba = np.ones((len(v), 4), dtype=np.float32)
    rgba[:, :3] = v["rgb"]/255
    colors.data.foreach_set("color", rgba.ravel())
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = .28 if name == "WaterReference" else .83
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "tint"
    nt.links.new(attr.outputs[0], bsdf.inputs["Base Color"])
    if name != "Plants":
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 3 if name == "WaterReference" else 15
        noise = nt.nodes.new("ShaderNodeBump")
        noise.inputs["Strength"].default_value = .35
        noise.inputs["Distance"].default_value = .04
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs[0], noise.inputs["Height"])
        nt.links.new(noise.outputs[0], bsdf.inputs["Normal"])
    mesh.materials.append(mat)

sun = link("Evening", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.4
sun.data.angle = .12
sun.data.color = (1, .86, .68)
sun.rotation_euler = Vector((-.64, -.8, -1)).to_track_quat("-Z", "Y").to_euler()
for name, eye, target, lens in (
    ("Junction", (-748, -2343, 23), (-774, -2362, -1), 34),
    ("Ramp", (-725, -2319, 15), (-742, -2297, -1), 33),
    ("Fork", (-945, -2414, 18), (-965, -2399, -.4), 31),
):
    c = link(name, bpy.data.cameras.new(name))
    c.location = eye
    c.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = lens
    scene.camera = c
    scene.render.filepath = str(folder / (name + ".png"))
    bpy.ops.render.render(write_still=True)
