"""Run in Blender after make.py. Reopen the actual exchange file and check the result."""
from pathlib import Path
import math,json,bpy
r=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(r/'Powerhouse.glb'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
obj={o.name:o for o in objects}
assert 'Municipal outline 28964' in obj and 'Roof lights' in obj
assert not any('Prior' in o or 'Context' in o for o in obj)
v=[];count=0;lowest=10000;area=0.
for o in objects:
    coords=[o.matrix_world @ p.co for p in o.data.vertices]
    assert all(math.isfinite(e) for p in coords for e in p)
    v+=coords
    o.data.calc_loop_triangles()
    for tri in o.data.loop_triangles:
        a,b,c=[coords[i]for i in tri.vertices]
        n=(b-a).cross(c-a)
        assert n.length>1e-8
        lowest=min(lowest,n.length/2)
        if o.name=='Municipal outline 28964' and n.z<0:area-=n.z*.5
        count+=1
assert abs(area-4774.97)<.02
top=max(p.z for p in v)
assert 19.47<top<=19.5072 and min(p.z for p in v)>=-.001
assert min(p.x for p in v)>-274 and max(p.x for p in v)<-216
assert min(p.y for p in v)>-293 and max(p.y for p in v)<-159
info=dict(meshes=len(objects),triangles=count,minArea=round(lowest,8),bodyFootprintM2=round(area,3),heightM=round(top,3),coords="Blender metres U, -V, Z after GLB reimport")
print(info)
(r/'Reload.json').write_text(json.dumps(info,indent=2)+'\n')
