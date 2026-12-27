"""Blender 4.3.2. Render from a recorded local study, without materials or environment maps from outside."""
import bpy,bmesh,math,json,sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent
data=json.loads((R/'work/scene.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=3 if '--draft' in sys.argv else 14
s.cycles.max_bounces=1;s.cycles.use_denoising=False
s.render.resolution_x=1320;s.render.resolution_y=825
s.render.resolution_percentage=45 if '--draft' in sys.argv else 100
s.render.threads_mode='FIXED';s.render.threads=2
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.45
s.world=bpy.data.worlds.new('Evening');s.world.color=(.24,.32,.52)
materials={}
def mat(c):
    if c in materials:return materials[c]
    m=bpy.data.materials.new(c)
    m.use_nodes=True
    rgb=(*[(int(c[i:i+2],16)/255)**2.2 for i in (1,3,5)],1)
    m.diffuse_color=rgb;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=rgb
    emission={'#ee6549':1.7,'#f1dfbb':1.2,'#ff7858':3.5,'#ffe4b4':3.3}
    if c in emission:
        p.inputs['Emission Color'].default_value=rgb;p.inputs['Emission Strength'].default_value=emission[c]
    if c in ('#bd8549','#e8bf7d','#bf8a50','#463a3b'):
        p.inputs['Metallic'].default_value=.57;p.inputs['Roughness'].default_value=.38
    if c in ('#274352','#203640','#405867','#354d5a'):
        p.inputs['Metallic'].default_value=.46;p.inputs['Roughness'].default_value=.20
    materials[c]=m
    return m
def box(c,x,y,z,w,d,h,a=0):
    pts=[(x+u*math.cos(a)-v*math.sin(a),y+v*math.cos(a)+u*math.sin(a),z+k) for k in (-h/2,h/2)for v in (-d/2,d/2)for u in (-w/2,w/2)]
    return dict(color=c,pts=pts,faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
def build(name,pieces):
    v=[];f=[];cols=[];ids=[]
    for a in pieces:
        k=len(v);c=a['color']
        v.extend((x,-y,z) for x,y,z in a['pts'])
        if c not in cols:cols.append(c)
        for poly in a['faces']:
            f.append([k+i for i in reversed(poly)])
            ids.append(cols.index(c))
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(v,[],f);geo.update();assert not geo.validate()
    for col in cols:geo.materials.append(mat(col))
    for poly,i in zip(geo.polygons,ids):poly.material_index=i
    bm=bmesh.new();bm.from_mesh(geo)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert bm.calc_volume(signed=True)>0
    bm.free()
    obj=bpy.data.objects.new(name,geo);s.collection.objects.link(obj)
    return obj
groups={}
for q in data['detail']['pieces']:groups.setdefault(q['group'],[]).append(q)
after=[build(k,pieces) for k,pieces in groups.items()]
for obj in after:obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(R/'SouthBay.glb'),export_format='GLB',use_selection=True)
for obj in after:obj.select_set(False)
before=build('Six chords',[box(*row) for row in data['original']])
reference=build('Context only',[box(*row) for row in data['reference']])
stage=[box('#424550',0,0,-.16,400,400,.1)]
for i in range(14):
    for j in range(16):stage.append(box('#92877d',-10+i*3,19-j*3,-.052,2.988,2.988,.1))
for j in range(22):stage.append(box('#e1bd73',-14,-24+j*3,-.102,.12,1.36,.01))
for j in range(15):stage.append(box('#dbd4bd',-10+j*3,24,-.102,.11,5.9,.01))
build('Presentation ground',stage)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object
sun.data.energy=2.75;sun.data.color=(1,.79,.62);sun.data.angle=.22
sun.rotation_euler=Vector((.64,.33,-.64)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA',location=(-4.7,-6.8,4.12))
light=bpy.context.object;light.data.energy=350;light.data.color=(1,.70,.41);light.data.shape='RECTANGLE'
light.data.size=6;light.data.size_y=3.4
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam
views=[('Corner',(-26,-31,13),(4,-5,4.2),39),
       ('Curve',(3.4,-31,7.3),(7.3,-12.9,3.72),30)]
receipts={}
for key,eye,target,lens in views:
    cam.location=eye;cam.data.lens=lens;cam.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    for phase in ('Before','After'):
        before.hide_render=phase=='After'
        for ob in after:ob.hide_render=phase=='Before'
        bpy.context.view_layer.update()
        M=[[round(v,7) for v in row] for row in cam.matrix_world]
        if phase=='Before':receipts[key]=dict(lens=lens,matrix=M)
        assert M==receipts[key]['matrix']
        s.render.filepath=str(R/(key+phase+'.png'))
        bpy.ops.render.render(write_still=True)
(R/'Cameras.json').write_text(json.dumps(receipts,indent=2)+'\n')
