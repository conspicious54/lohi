"""Verify the reimported GLB and author a detached local diagnostic HALL section."""
import bpy,json,struct,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
data=json.loads((R/'work/scene.json').read_text())['detail']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(R/'SouthBay.glb'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert {o.name for o in objects}==set(p['group'] for p in data['pieces'])
payload=bytearray()
n=0
min_area=1e9
vertices=[]
roof=[]
for ob in objects:
    m=ob.data
    vs=[ob.matrix_world @ v.co for v in m.vertices]
    assert all(math.isfinite(e) for v in vs for e in v)
    vertices+=vs
    if ob.name=='Roof':
        roof.extend((v.x,-v.y) for v in vs)
    m.calc_loop_triangles()
    for tri in m.loop_triangles:
        rgb=m.materials[tri.material_index].diffuse_color[:3]
        a,b,c=[vs[i] for i in tri.vertices]
        normal=(b-a).cross(c-a)
        min_area=min(min_area,normal.length*.5)
        assert normal.length>1e-8
        normal.normalize()
        # Mirroring Y maps Blender coordinates to venue-local metres, reversing winding.
        for v in (a,b,c):
            payload.extend(struct.pack('<8f3B',v.x*100,-v.y*100,v.z*100,normal.x,-normal.y,normal.z,v.x,-v.y,*(round(255*e) for e in rgb)))
            n+=1
err=max(min(math.dist(p,w) for w in roof)for p in data['edge'])
assert err<1e-5 and min(v.z for v in vertices)>=0
assert max(v.z for v in vertices)<=data['H']+1e-5
assert min(-v.y for v in vertices)>9.6
result={'nodes':len(objects),'triangles':n//3,'min_area_m2':min_area,'roof_anchor_max_error_m':err,
        'top_m':max(v.z for v in vertices),'min_y_m':min(-v.y for v in vertices)}
(R/'SouthBay.hall').write_bytes(struct.pack('<III',1,n,n)+payload+struct.pack('<%dI'%n,*range(n)))
(R/'Reload.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
