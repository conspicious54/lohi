"""Private, reversible light study of the existing Arrival Blender scene.

blender -b --factory-startup -t 2 --disable-autoexec Day.blend --python-exit-code 1 -P lighting.py
Pass -- --draft for small samples. -- --check reloads Dusk.blend for verification.
"""
from pathlib import Path
from hashlib import sha256
import sys
import json
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
draft="--draft" in sys.argv
out=here/'work' if draft else here
out.mkdir(exist_ok=True)
cams={'Entrance':'Clock','Fountain':'Fountain'}
if Path(bpy.data.filepath).resolve()!=here/'Day.blend':
    raise ValueError('Expected an isolated Day.blend copy beside lighting.py')
sc=bpy.context.scene

def snapshot(scene):
    """Account for all mesh sections, studio context, camera optics and transforms."""
    result={'cameras':{},'meshes':{},'triangles':{}}
    for o in scene.objects:
        if o.type=='CAMERA':
            c=o.data
            result['cameras'][o.name]=[list(row) for row in o.matrix_world]+[
                [c.lens,c.type,c.sensor_width,c.sensor_height,c.sensor_fit,c.shift_x,c.shift_y,
                 c.clip_start,c.clip_end,c.dof.use_dof]]
        if o.type!='MESH':
            continue
        m=o.data
        h=sha256()
        h.update(np.array(o.matrix_world,dtype='<f4').tobytes())
        def collect(collection,key,n,dtype='<f4'):
            a=np.empty(len(collection)*n,dtype=dtype)
            collection.foreach_get(key,a)
            if not np.isfinite(a).all():
                raise ValueError(o.name)
            h.update(a.tobytes())
        collect(m.vertices,'co',3)
        collect(m.loops,'vertex_index',1,'<i4')
        collect(m.polygons,'loop_start',1,'<i4')
        collect(m.polygons,'material_index',1,'<i4')
        for layer in m.uv_layers:
            collect(layer.data,'uv',2)
        for layer in m.color_attributes:
            collect(layer.data,'color',4)
        for mat in m.materials:
            h.update(mat.name.encode())
        result['meshes'][o.name]=h.hexdigest()
        if 'section' in o:
            result['triangles'][str(o['section'])]=len(m.loop_triangles)
    if result['triangles']!={'0':976,'1':8076,'2':34533}:
        raise ValueError(result['triangles'])
    return result

reference=snapshot(sc)
if '--check' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=str(here/'Dusk.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    if snapshot(sc)!=reference:
        raise RuntimeError('Dusk mesh, placement or camera drifted')
    print('DUSK SAVED SCENE VERIFIED',len(reference['meshes']),len(reference['cameras']))
else:
    sc.cycles.samples=3 if draft else 10
    sc.cycles.seed=7
    sc.cycles.use_animated_seed=False
    sc.cycles.device='CPU'
    sc.cycles.use_denoising=False
    sc.render.resolution_x=320 if draft else 740
    sc.render.resolution_y=368 if draft else 851
    sc.render.resolution_percentage=100

    def show(label):
        if reference!=snapshot(sc):
            raise RuntimeError(label+' mesh, placement or camera drifted')
        for name,cam in cams.items():
            sc.camera=sc.objects[cam]
            sc.render.filepath=str(out/(name+label+'.png'))
            bpy.ops.render.render(write_still=True)

    show('Day')
    sky=sc.world.node_tree.nodes['Background']
    sky.inputs['Strength'].default_value=.115
    sun=sc.objects['Afternoon sun'].data
    sun.energy=.10
    sun.color=(.52,.65,1)
    show('Ambient')
    group=bpy.data.collections.new('Study only • evening practicals')
    sc.collection.children.link(group)
    def light(name,center,radius,energy,color,target=None):
        data=bpy.data.lights.new(name,'AREA' if target else 'POINT')
        data.energy=energy
        data.color=color
        obj=bpy.data.objects.new(name,data)
        group.objects.link(obj)
        obj.location=center
        if target:
            data.shape='DISK'
            data.size=radius*2
            obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
        else:
            data.shadow_soft_size=radius
    for side in [-1,1]:
        light('Entry bounce '+str(side),(2.88*side,-1.22,3.18),.48,46,(1,.47,.18))
        light('Basin bounce '+str(side),(8.56+.70*side,-.96,.54),.32,8,(.28,.78,1))
    light('Right lantern spill',(9.28,-.19,3.19),.40,48,(1,.54,.22))
    light('Arch grazing light',(0,-3.12,3.76),1.12,86,(1,.65,.36),(0,-.89,5.32))
    light('Cool rim at cascades',(6.65,-1.52,3.65),.86,43,(.65,.80,1),(8.56,-.51,1.62))
    light('Lettering fill',(0,-4.7,6.55),2.4,210,(1,.79,.5),(0,-1.3,6.12))
    light('Cascade fill',(9.35,-3.3,2.37),.82,47,(.52,.75,1),(8.56,-.51,1.42))
    show('Dusk')
    if not draft:
        sc.render.filepath='//'
        sc.camera=sc.objects['Clock']
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(here/'Dusk.blend'),compress=True)
        (here/'geometry.json').write_text(json.dumps(reference,indent=2,ensure_ascii=False)+'\n')
