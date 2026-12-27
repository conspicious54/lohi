"""Blender 4.3 background export. Keep illustrative surroundings out of the GLB."""
import json
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
kit=json.loads((root/'Kit.json').read_text(encoding='utf8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(title,code):
    m=bpy.data.materials.new(title)
    m.diffuse_color=tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    m.roughness=.88
    return m
wall=[material('Clay','B87250'),material('Straw','D7AC77'),material('Limestone','DECFB0'),material('Slate','688180')]
roof=material('Roof','F3EBD4')
def obj(name,faces,mats):
    index={}
    polys=[]
    for ring,slot in faces:
        poly=[index.setdefault(q,len(index)) for q in ring]
        polys.append(poly)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(list(index),[],polys)
    mesh.update()
    assert not mesh.validate()
    for mat in mats:
        mesh.materials.append(mat)
    for f,(_,s) in zip(mesh.polygons,faces):
        f.material_index=s
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    return ob
def at(q,z):
    return (q[0],-q[1],z)
for m in kit['model']:
    h=m['height_m']
    faces=[]
    for tri in m['roof']:
        faces.append(([at(q,h) for q in tri[::-1]],1))
        faces.append(([at(q,0) for q in tri],0))
    for ring in m['rings']:
        for i,a in enumerate(ring):
            b=ring[i-1]
            faces.append(([at(a,0),at(b,0),at(b,h),at(a,h)],0))
    name='North %s - %s'%(m['building'],m['oid'])
    ob=obj(name,faces,[wall[m['building']%4],roof])
    for key in ('oid','building','height_m','area_m2'):
        ob[key]=m[key]
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    volume=bm.calc_volume(signed=True)
    assert abs(volume-h*m['area_m2'])<1.8,(name,volume,h*m['area_m2'])
    bm.free()
target=root/'PlatteNorth.glb'
if target.exists():
    raise FileExistsError(target)
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_extras=True)
if '--render' not in sys.argv:
    print('Exported 24 shells.')
else:
    ground=material('Study surface','C5CFBA')
    obj('Study surface',[([(0,-1200,-.2),(1600,-1200,-.2),(1600,440,-.2),(0,440,-.2)],0)],[ground])
    for key,z,color in [('context',-.18,'B9BBA7'),('water',-.15,'68A7B8'),('paths',-.12,'FBF5D7'),
                        ('roads',-.09,'728080'),('decks',-.06,'97A098')]:
        obj(key,[([at(q,z) for q in tri[::-1]],0) for tri in kit[key]],[material(key,color)])
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.color=(.68,.78,.84)
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object
    sun.data.energy=3.1
    sun.data.angle=.14
    sun.rotation_euler=(.66,-.49,-.06)
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    cam.data.clip_end=3000
    scene.render.engine='CYCLES'
    scene.cycles.samples=36
    scene.cycles.max_bounces=2
    scene.cycles.use_denoising=False
    scene.render.resolution_percentage=100
    def shoot(center,delta,width,size,name):
        cam.location=Vector(center)+Vector(delta)
        cam.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=width
        scene.render.resolution_x,scene.render.resolution_y=size
        scene.render.filepath=str(root/name)
        bpy.ops.render.render(write_still=True)
    shoot((549,-460,8),(-370,356,341),637,(1440,900),'LittleRaven.png')
