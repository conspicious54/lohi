"""Export the overview camera matrix from Commons.blend for the offline viewer."""
import bpy,json
from pathlib import Path
from mathutils import Vector
sc=bpy.context.scene;cam=sc.camera
def xy(u,v):
 p=cam.matrix_world.inverted()@Vector((u-220,335-v,.042))
 return [sc.render.resolution_x*(.5+p.x/cam.data.ortho_scale),sc.render.resolution_y*.5-sc.render.resolution_x*p.y/cam.data.ortho_scale]
out=dict(origin=xy(0,0),alongU=xy(400,0),alongV=xy(0,400))
print(out)
Path(__file__).resolve().with_name('Camera.json').write_text(json.dumps(out,indent=2)+'\n')
