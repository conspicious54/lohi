"""Re-open the GLB in Blender and compare georeferencing, roof area and height."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
models=json.loads((root/'Kit.json').read_text(encoding='utf8'))['model']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'PlatteNorth.glb'))
assert len(bpy.context.scene.objects)==len(models)==24
count=0
for m in models:
    ob=bpy.data.objects['North %s - %s'%(m['building'],m['oid'])]
    assert ob.type=='MESH' and ob['oid']==m['oid'] and ob['building']==m['building']
    mesh=ob.data
    mesh.calc_loop_triangles()
    verts=[ob.matrix_world @ v.co for v in mesh.vertices]
    h=m['height_m']
    corners=[Vector((x,-y)) for ring in m['rings'] for x,y in ring]
    for p in verts:
        assert min(abs(p.z),abs(p.z-h))<.0002
        assert min((p.xy-q).length for q in corners)<.0002
    for p in corners:
        assert all(any((v.xy-p).length<.0002 and abs(v.z-z)<.0002 for v in verts) for z in (0,h))
    roof=0
    floor=0
    for tri in mesh.loop_triangles:
        a,b,c=[verts[i] for i in tri.vertices]
        n=(b-a).cross(c-a)
        assert n.length>1e-8
        if min(a.z,b.z,c.z)>h-.0002:
            assert n.z>0
            roof+=n.z/2
        elif max(a.z,b.z,c.z)<.0002:
            assert n.z<0
            floor-=n.z/2
    for area in (roof,floor):
        assert abs(area-m['area_m2'])<.08,(ob.name,area,m['area_m2'])
    count+=len(mesh.loop_triangles)
print('PASS',len(models),'solids',count,'triangles, all ring vertices, heights, cap areas and source IDs.')
