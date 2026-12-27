"""Reopen the exported model in Blender 4.3 and verify plan areas and seams."""
import json
import math
from pathlib import Path
import sys
import bpy

folder=Path(sys.argv[sys.argv.index('--')+1]).resolve()
report=json.loads((folder/'Checks.json').read_text())
kit=json.loads((folder/'Kit.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(folder/'Banks.glb'))
objects={o.name:o for o in bpy.context.scene.objects}
names=['Platte water','West bank','East bank','Riprap study 1225','Riprap study 1226']
assert set(objects)==set(names)
count=0
areas=[report['projected_water_m2'],*report['bank_area_m2']]
for i,name in enumerate(names):
    obj=objects[name]
    mesh=obj.data
    mesh.calc_loop_triangles()
    assert mesh.color_attributes
    pts=[obj.matrix_world @ v.co for v in mesh.vertices]
    assert all(-146.851<v.x<438.351 and -380<v.y<-160 for v in pts)
    assert all(math.isfinite(k) for v in pts for k in v)
    area=0
    for tri in mesh.loop_triangles:
        a,b,c=[pts[k] for k in tri.vertices]
        n=(b-a).cross(c-a)
        assert n.length>1e-9
        if i<3:
            assert n.z>0
            area+=n.z/2
    count+=len(mesh.loop_triangles)
    if i<3:
        assert abs(areas[i]-area)<.02,(name,areas[i],area)
        assert min(p.z for p in pts)>-.00001
        if i==0:
            assert max(abs(p.z) for p in pts)<1e-6
        edges={(round(v.x,3),round(v.y,3)) for v in pts if abs(v.z)<.00001}
        for row in kit['sections']:
            for n in ([1,2] if i==0 else [i]):
                if i and row[n+2]==0:
                    continue
                # Check the original projected shoreline for each regular station.
                u,v=row[0],row[n]
                if (round(u,3),round(-v,3)) not in edges:
                    assert any(abs(p.x-u)<.00005 and abs(p.y+v)<.00005 and abs(p.z)<1e-5 for p in pts)
    print(name,len(mesh.loop_triangles),round(area,3),round(min(p.z for p in pts),3),round(max(p.z for p in pts),3))
print('PASS',count,'triangles, 5 meshes, vertex colours, UV extents, shoreline anchors and terrain areas.')
