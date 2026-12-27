"""Independently import the saved GLB in a clean Blender process."""
from pathlib import Path
import bpy
import json
import math

root=Path(__file__).resolve().parent
report=json.loads((root/'Checks.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'Frontage.glb'))
objects=list(bpy.context.scene.objects)
assert len(objects)==report['objects'] and all(o.type=='MESH' for o in objects)
tris=0
areas={}
for obj in objects:
    oid,label=obj.name.split(' ',1)
    data=report['components'][oid]
    points=[obj.matrix_world @ v.co for v in obj.data.vertices]
    assert all(math.isfinite(k) for p in points for k in p)
    assert min(p.z for p in points)>=-.0001 and max(p.z for p in points)<data['heightM']+.0001
    area=0
    obj.data.calc_loop_triangles()
    for tri in obj.data.loop_triangles:
        a,b,c=[points[i] for i in tri.vertices]
        n=(b-a).cross(c-a)
        assert n.length>1e-9
        tris+=1
        if label=='Survey' and n.z>0:area+=n.z*.5
    if label=='Survey':
        assert abs(area-data['footprintM2'])<.01
        areas[oid]=round(area,3)
assert set(areas)==set(report['components']) and tris==report['triangles']
result=dict(meshes=len(objects),triangles=tris,topAreasM2=areas)
(root/'Reload.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
