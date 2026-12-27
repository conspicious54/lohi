"""Reopen the GLB in Blender and compare every node with the approved footprint and height."""
import bpy,json,math
from pathlib import Path
root=Path(__file__).resolve().parent
src=json.loads((root/'work/kit.json').read_text())['buildings']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(root/'Platte.glb'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(objects)==len(src)==37
faces=0
for m in src:
    obj=bpy.data.objects['Outline %s • %s'%(m['building'],m['oid'])]
    mesh=obj.data
    mesh.calc_loop_triangles()
    vs=[obj.matrix_world @ v.co for v in mesh.vertices]
    assert all(math.isfinite(t) for v in vs for t in v)
    assert abs(max(v.z for v in vs)-m['h'])<.0002
    assert abs(min(v.z for v in vs))<.0002
    top=0
    for tr in mesh.loop_triangles:
        a,b,c=[vs[i] for i in tr.vertices]
        normal=(b-a).cross(c-a)
        assert normal.length>1e-8
        if normal.z>.00001:
            assert min(a.z,b.z,c.z)>m['h']-.0002
            top+=normal.z*.5
    assert abs(top-m['area'])<.08
    faces+=len(mesh.loop_triangles)
print('PASS',len(objects),'solids',faces,'triangles.')
