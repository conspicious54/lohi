"""Blender background views of the private bakes. No scene or material exports."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'Pipeline'))
import hall

folder = Path(sys.argv[sys.argv.index('--')+1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 8
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.cycles.use_denoising = False
scene.render.resolution_x, scene.render.resolution_y = 1440, 900
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('High haze')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.61,.76,.98,1)
bg.inputs['Strength'].default_value = .52


def add(name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


for name in ('Ground', 'Walk', 'Meadow', 'Rails', 'WaterReference'):
    _, v, f = next(hall.sections(folder / (name + '.hall')))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((v['pos']*[.01,-.01,.01]).tolist(), [], f.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError(name)
    obj = add(name, mesh)
    col = mesh.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT')
    rgba = np.ones((len(v),4), np.float32)
    rgba[:, :3] = v['rgb']/255.
    col.data.foreach_set('color', rgba.ravel())
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mesh.materials.append(mat)
    nt = mat.node_tree
    shader = nt.nodes['Principled BSDF']
    tint = nt.nodes.new('ShaderNodeVertexColor')
    tint.layer_name = 'Tint'
    nt.links.new(tint.outputs['Color'], shader.inputs['Base Color'])
    water = name == 'WaterReference'
    shader.inputs['Roughness'].default_value = .21 if water else .79
    if name in ('Ground', 'Walk', 'WaterReference'):
        texture = nt.nodes.new('ShaderNodeTexNoise')
        coord = nt.nodes.new('ShaderNodeTexCoord')
        bump = nt.nodes.new('ShaderNodeBump')
        texture.inputs['Scale'].default_value = {'Ground':5, 'Walk':14, 'WaterReference':2}[name]
        bump.inputs['Distance'].default_value = .01 if name == 'Walk' else .08
        bump.inputs['Strength'].default_value = .33
        nt.links.new(coord.outputs['Object'], texture.inputs['Vector'])
        nt.links.new(texture.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], shader.inputs['Normal'])

sun = add('Late sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 3.1
sun.data.angle = .105
sun.data.color = (1,.84,.66)
sun.rotation_euler = (.72, -.46, -.7)
cam = add('West bank', bpy.data.cameras.new('Lens'))
scene.camera = cam
for label, eye, look, lens in [
    ('Fishback', (-218,920,45), (-254,877,-3), 40),
    ('Gates', (-545,1341,61), (-603,1307,0), 40),
    ('Willows', (-243,908,4), (-258,897,-4), 37),
]:
    cam.location = Vector(eye)*Vector((1,-1,1))
    aim = Vector(look)*Vector((1,-1,1))
    cam.rotation_euler = (aim-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.lens = lens
    dest = folder/(label+'.png')
    if dest.exists():
        raise FileExistsError(dest)
    scene.render.filepath = str(dest)
    bpy.ops.render.render(write_still=True)
