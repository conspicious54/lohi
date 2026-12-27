"""Render the optional study using Blender 4.x with no external images or fonts."""
import bpy,math,json
from mathutils import Vector
from pathlib import Path
root=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=28
s.cycles.max_bounces=3
s.cycles.use_denoising=False
s.world=bpy.data.worlds.new('Overcast')
s.world.color=(.38,.48,.63)
s.render.resolution_x=1152;s.render.resolution_y=720;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.55
base=bpy.data.meshes.new('cuboid')
base.from_pydata([(i-.5,j-.5,k-.5) for k in [0,1]for j in [0,1]for i in [0,1]],[],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
cache={}
def box(c,x,y,z,w,d,h,a=0):
 if c not in cache:
  mat=bpy.data.materials.new(c)
  mat.diffuse_color=(*[(int(c[i:i+2],16)/255)**2.2 for i in (1,3,5)],1)
  mat.use_nodes=True
  p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=mat.diffuse_color
  if c in ['#ee6549','#f1dfbb']:
   p.inputs['Emission Color'].default_value=mat.diffuse_color;p.inputs['Emission Strength'].default_value=.9
  cache[c]=base.copy();cache[c].materials.append(mat)
 ob=bpy.data.objects.new(c,cache[c]);s.collection.objects.link(ob);ob.location=(x,-y,z);ob.scale=(w,d,h);ob.rotation_euler.z=-a
for row in json.loads((root/'study.json').read_text()):box(*row)
box('#4c5559',0,0,-.14,1800,1800,.1)
for i in range(11):
 for j in range(13):box('#afa595',-10+i*3,18-j*3,-.052,2.982,2.982,.1)
for j in range(18):box('#edcb84',-14,-20+j*3,-.084,.12,1.36,.01)
for i in range(11):box('#ece3d2',-10+i*3,23.3,-.084,.11,5.9,.01)
bpy.ops.object.light_add(type='SUN',location=(-30,-20,60))
sun=bpy.context.object;sun.data.energy=3.7;sun.data.angle=.15
sun.rotation_euler=Vector((.58,.35,-.86)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(-39,-46,24))
s.camera=bpy.context.object;s.camera.data.lens=52
s.camera.rotation_euler=(Vector((7,-2.3,4))-s.camera.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath=str(root/'Exterior.png')
bpy.ops.render.render(write_still=True)
