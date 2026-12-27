"""In Blender, reuse the project's HALL material and loader for private review cameras."""
from pathlib import Path
import runpy
import sys

import bpy

source, out = map(Path, sys.argv[sys.argv.index('--')+1:])
assets = [str(source/f'{name}.hall') for name in ('Bank', 'Walk', 'Edges', 'Water', 'Handrails', 'Planting')]
pipeline = Path(__file__).resolve().parents[2] / 'Pipeline' / 'render.py'
sys.argv = ['blender', '--', *assets, '--views', 'manual', '--out', str(out),
            '--origin', '800', '-150', '0', '--width', '1120', '--samples', '10']
scene = runpy.run_path(str(pipeline))
camera = scene['camera']
sc = scene['sc']
sc.cycles.max_bounces = 2
sc.view_settings.exposure = -.1
for obj in scene['objects'].objects:
    if obj.name.startswith('Bank'):
        for face in obj.data.polygons:
            face.use_smooth = True
    if obj.name.startswith('Water'):
        material = scene['tint']('NHD bank study')
        material.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .22
        scene['noise_bump'](material, 2.4, .025, .5, (1, 4, 1))
        obj.data.materials[0] = material
for view in [
    camera('Park', (3, -140, 360), (-98, 10, 3), 22),
    camera('Bank', (-60, -75, 23), (-65, -61, 4.5), 22),
    camera('Bend', (336, 99, 53), (377, 133, 4), 26),
    camera('Ramp', (341, 106, 5.8), (363, 115, 6.2), 26),
]:
    sc.camera = view
    sc.render.filepath = str(out/(view.name + '.png'))
    bpy.ops.render.render(write_still=True)
