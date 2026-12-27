"""Generate a detached GLB and matched before/after views in Blender 4.3.2."""
from pathlib import Path
import sys, json, math, bpy, bmesh
from mathutils import Vector
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from frontage import selected, PALETTE, geo, layers, shell
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
draft='--draft' in args
out=root/'work' if draft else root
out.mkdir(exist_ok=True)
kit=Path(args[args.index('--kit')+1]) if '--kit' in args else root.parent/'work/kit.json'
data=json.loads(kit.read_text())
buildings=selected(data)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
def rgb(h):return tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
mats={}
for label,hexval in PALETTE.items():
    mat=bpy.data.materials.new(label)
    mat.diffuse_color=rgb(hexval)
    mat.roughness=.25 if label in ['glass','mid','deep','sky'] else .74
    if label in ['gold','copper']:mat.metallic=.44
    mats[label]=mat

def mesh(name,faces,manifold=False):
    points=[]
    indices={}
    loops=[]
    slots=sorted(set(k for k,_ in faces))
    for col,coords in faces:
        ring=[]
        for point in coords:
            key=tuple(round(x,6) for x in point)
            if key not in indices:
                indices[key]=len(points)
                points.append(key)
            ring.append(indices[key])
        assert len(set(ring))==len(ring)
        loops.append(ring)
    geom=bpy.data.meshes.new(name)
    geom.from_pydata(points,[],loops)
    geom.update()
    assert not geom.validate(),name
    for k in slots:geom.materials.append(mats[k])
    for f,(mat,_) in zip(geom.polygons,faces):
        f.material_index=slots.index(mat)
        assert f.area>1e-8
    obj=bpy.data.objects.new(name,geom)
    s.collection.objects.link(obj)
    if manifold:
        bm=bmesh.new()
        bm.from_mesh(geom)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
        assert abs(bm.calc_volume(signed=True)-manifold)<.6
        bm.free()
    return obj

def group(before):
    objects=[]
    for key,m in buildings.items():
        prefix=('Original ' if before else '')+str(key)+' '
        body=mesh(prefix+'Survey',shell(m,before),m['area']*m['h'])
        objects.append(body)
        for layer,faces in layers(m,before).items():
            objects.append(mesh(prefix+layer,faces))
    return objects

old=group(True)
new=group(False)
for o in new:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(out/'Frontage.glb'),export_format='GLB',use_selection=True)
for o in new:o.select_set(False)
mesh('Studio ground',[('ground',[(-600,-530,-.08),(600,-530,-.08),(600,380,-.08),(-600,380,-.08)])])
for key,z,col in [('roadfill',-.055,'street'),('walkfill',-.04,'walk')]:
    mesh(key,[(col,[geo(*v,z) for v in t[::-1]]) for t in data[key]])
s.world=bpy.data.worlds.new('Sky')
s.world.use_nodes=True
tree=s.world.node_tree
bg=tree.nodes['Background']
bg.inputs['Strength'].default_value=.72
tex=tree.nodes.new('ShaderNodeTexCoord')
split=tree.nodes.new('ShaderNodeSeparateXYZ')
scale=tree.nodes.new('ShaderNodeMapRange')
scale.inputs[1].default_value=.06
scale.inputs[2].default_value=-.45
ramp=tree.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(1.05,1.15,1.33,1)
ramp.color_ramp.elements[1].color=(.20,.52,.95,1)
for a,b in [(tex.outputs['Normal'],split.inputs[0]),(split.outputs['Z'],scale.inputs[0]),
            (scale.outputs[0],ramp.inputs[0]),(ramp.outputs[0],bg.inputs['Color'])]:
    tree.links.new(a,b)
bpy.ops.object.light_add(type='SUN')
sun=bpy.context.object
sun.data.energy=3.6
sun.data.angle=.12
sun.data.color=(1,.84,.68)
sun.rotation_euler=Vector((.75,.86,-1.22)).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object
s.camera=cam
s.render.engine='CYCLES'
s.cycles.device='CPU'
s.cycles.samples=2 if draft else 8
s.cycles.seed=17
s.cycles.use_denoising=False
s.cycles.max_bounces=2
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=1
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.resolution_percentage=42 if draft else 80
s.render.threads_mode='FIXED'
s.render.threads=2
s.view_settings.look='AgX - Medium High Contrast'
report=dict(meshes=len(new),triangles=sum(len(o.data.loop_triangles) for o in new),cameras={})
for view,pos,focus,width,height,lens in [
    ('Street',(-75,-156,2.5),(-48,-135,6.2),1320,792,26),
    ('Block',(-134,-380,74),(-32,-123,13),1872,656,223),
    ('Lantern',(-10,-158,2.2),(22,-135,11),1120,750,23)]:
    cam.location=pos
    cam.rotation_euler=(Vector(focus)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO' if view=='Block' else 'PERSP'
    if view=='Block':cam.data.ortho_scale=lens
    else:cam.data.lens=lens
    s.render.resolution_x=width
    s.render.resolution_y=height
    for phase in ['Before','After']:
        for o in old:o.hide_render=phase=='After'
        for o in new:o.hide_render=phase=='Before'
        bpy.context.view_layer.update()
        matrix=[list(row) for row in cam.matrix_world]
        check=dict(type=cam.data.type,width=width,height=height,percentage=s.render.resolution_percentage,matrix=matrix,
                   orthoScaleOrLens=lens,seed=s.cycles.seed,exposure=s.view_settings.exposure)
        if phase=='Before':report['cameras'][view]=check
        else:assert report['cameras'][view]==check
        s.render.filepath=str(out/(view+phase+'.png'))
        bpy.ops.render.render(write_still=True)
(out/'Matched.json').write_text(json.dumps(report,indent=2)+'\n')
