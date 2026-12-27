"""Matched orthographic overview and trail-level frames, CPU Cycles."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

root = Path(sys.argv[sys.argv.index('--')+1])
quick = '--draft' in sys.argv
out = root/('draft' if quick else 'views')
out.mkdir(exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(root/'Crossing16.glb'))
span = [ob for ob in scene.objects if ob.name.startswith('River16_')]
assert len(span)==9
scene.render.engine = 'CYCLES'
scene.cycles.samples = 3 if quick else 18
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.resolution_x, scene.render.resolution_y = 1728, 1080
scene.render.resolution_percentage = 40 if quick else 100
scene.world = bpy.data.worlds.new('Daylight')
scene.world.use_nodes = True
sky = scene.world.node_tree.nodes.get('Background')
sky.inputs['Color'].default_value = (.59,.78,1,1)
sky.inputs['Strength'].default_value = .87
# Keep the overview on neutral studio grey. Use a camera sky gradient at eye level.
nodes = scene.world.node_tree.nodes
links = scene.world.node_tree.links
tex = nodes.new('ShaderNodeTexCoord')
split = nodes.new('ShaderNodeSeparateXYZ')
angle = nodes.new('ShaderNodeMapRange')
angle.inputs['From Min'].default_value = -.025
angle.inputs['From Max'].default_value = -.42
ramp = nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (1.18,1.39,1.54,1)
ramp.color_ramp.elements[1].color = (.155,.46,.94,1)
links.new(tex.outputs['Normal'],split.inputs[0])
links.new(split.outputs[2],angle.inputs[0])
links.new(angle.outputs[0],ramp.inputs[0])
sun = bpy.data.lights.new('Afternoon','SUN')
sun.energy = 3.35
sun.color = (1,.856,.694)
sun.angle = .095
light = bpy.data.objects.new('Sun',sun)
scene.collection.objects.link(light)
light.rotation_euler = Vector((-.44,.75,-1.15)).to_track_quat('-Z','Y').to_euler()
camera = bpy.data.objects.new('Review',bpy.data.cameras.new('Camera'))
scene.collection.objects.link(camera)
scene.camera = camera
for label, xyz, aim, scale in [('Crossing',(44,-168,115),(37,0,2.3),142),
                               ('FromCommons',(81.,-3.,9.35),(37.,0.,8.75),0),
                               ('Bank',(68.,-30.,10.),(39.,0.,7.6),0),
                               ('West',(15.74,-12,4.28),(12.6,.1,4.7),0),
                               ('East',(62.78,11,4.1),(63.35,-1,4.56),0)]:
    if label == 'FromCommons':
        links.new(ramp.outputs[0],sky.inputs['Color'])
    camera.location = xyz
    camera.rotation_euler = (Vector(aim)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera.data.type = 'ORTHO' if scale else 'PERSP'
    camera.data.ortho_scale = scale or 1
    camera.data.lens = 31 if label in ("FromCommons","Bank") else 23
    for state in (["Terrain","Span"] if scale or label == "Bank" else ['Span']):
        scene.objects['Planting'].hide_render = state == 'Terrain'
        for ob in span:
            ob.hide_render = state == 'Terrain'
        scene.render.filepath = str(out/(label+state+'.png'))
        bpy.ops.render.render(write_still=True)
