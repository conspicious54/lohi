"""Render the four private HALL meshes in Blender 4.3. Pass their directory after --."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import sections

base = Path(sys.argv[sys.argv.index('--')+1])
out = base/'Views'
out.mkdir(exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.render.resolution_x, scene.render.resolution_y = 1280, 800
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new('Diffuse sky')
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (.58, .71, .92, 1.)
bg.inputs['Strength'].default_value = .65


def link(name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    return obj


def district(p):
    return Vector((p[0], -p[1], p[2]))


for name in ['Walk', 'Rail', 'Bank', 'Plants']:
    _, v, faces = next(sections(base/(name+'.hall')))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((v['pos']*[.01, -.01, .01]).tolist(), [], faces.tolist())
    mesh.update()
    if mesh.validate():
        raise ValueError('Invalid mesh '+name)
    attr = mesh.color_attributes.new(name='Color', type='FLOAT_COLOR', domain='POINT')
    rgba = np.ones((len(v), 4), np.float32)
    rgba[:, :3] = v['rgb']/255.
    attr.data.foreach_set('color', rgba.ravel())
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes['Principled BSDF']
    vertex = tree.nodes.new('ShaderNodeVertexColor')
    vertex.layer_name = 'Color'
    tree.links.new(vertex.outputs[0], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .72
    if name == 'Rail':
        bsdf.inputs['Metallic'].default_value = .68
        bsdf.inputs['Roughness'].default_value = .36
    if name in ('Walk', 'Bank'):
        coords = tree.nodes.new('ShaderNodeTexCoord')
        texture = tree.nodes.new('ShaderNodeTexNoise')
        texture.inputs['Scale'].default_value = 20 if name == 'Walk' else 4
        bump = tree.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = .25
        bump.inputs['Distance'].default_value = .006 if name == 'Walk' else .055
        tree.links.new(coords.outputs['Object'], texture.inputs['Vector'])
        tree.links.new(texture.outputs[0], bump.inputs['Height'])
        tree.links.new(bump.outputs[0], bsdf.inputs['Normal'])
    mesh.materials.append(material)
    link(name, mesh)

sun = link('Afternoon', bpy.data.lights.new('Late summer', 'SUN'))
sun.data.energy = 4.5
sun.data.color = (1, .84, .62)
sun.data.angle = .09
sun.rotation_euler = Vector((.8, .45, -.95)).to_track_quat('-Z', 'Y').to_euler()
cam = link('Camera', bpy.data.cameras.new('East bank'))
cam.data.clip_end = 3000
scene.camera = cam
for name, position, target, lens in (
    ('Centennial', (66, 926, 156), (-48, 835, 0), 32),
    ('Willow', (-431, 1150, 30), (-454, 1144, -.2), 30),
    ('Ramps', (-559, 1858, 13), (-550, 1838, 1.6), 32),
):
    cam.location = district(position)
    cam.rotation_euler = (district(target)-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    scene.render.filepath = str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
