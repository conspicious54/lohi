"""Blender 4.3+ background renderer for LoHiAvanti StreetData .hall assets."""
import sys, argparse, math, json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
import hall
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('assets',nargs='+',type=Path)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--bridge',action='store_true',help="Use the 15th Street review environment and camera set")
parser.add_argument('--casa',action='store_true',help='Isolated Casa Bonita entrance study')
parser.add_argument('--samples',type=int,default=12)
parser.add_argument('--width',type=int,default=1440)
parser.add_argument('--views',default='all',help="Comma-separated camera names")
parser.add_argument('--blend',action='store_true')
parser.add_argument('--glb',action='store_true')
parser.add_argument('--origin',type=float,nargs=3,default=(0.,0.,0.),help='District reference XYZ in metres')
parser.add_argument('--clip',nargs=4,type=float,help='District XY bounds in metres, minX minY maxX maxY')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.out=args.out.resolve()
args.out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=args.samples
sc.cycles.max_bounces=4
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
sc.cycles.use_denoising=False
sc.cycles.use_adaptive_sampling=True
sc.cycles.adaptive_threshold=.019
sc.render.resolution_x=args.width
sc.render.resolution_y=round(args.width*9/16)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.color_depth='8'
sc.render.film_transparent=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.25
sc.world=bpy.data.worlds.new('Colorado sky')
sc.world.use_nodes=True
wt=sc.world.node_tree
bg=wt.nodes['Background']
bg.inputs['Color'].default_value=(.51,.69,1.,1.)
bg.inputs['Strength'].default_value=.62
bpy.context.preferences.filepaths.save_version=0

def group(name):
    coll=bpy.data.collections.new(name)
    sc.collection.children.link(coll)
    return coll
objects=group('01   LoHiAvanti  •  StreetData')
setting=group('02   Context  •  illustrative only')
studio=group('03   Cameras and lighting')
def link(name,data,collection=setting):
    o=bpy.data.objects.new(name,data)
    collection.objects.link(o)
    return o

def material(name,col,rough=.82,emit=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    m.diffuse_color=(*col,1)
    nt=m.node_tree
    p=nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value=(*col,1)
    p.inputs['Roughness'].default_value=rough
    if emit:
        p.inputs['Emission Color'].default_value=(*col,1)
        p.inputs['Emission Strength'].default_value=emit
    return m

def noise_bump(m,scale,distance,strength,stretch=(1,1,1)):
    nt=m.node_tree
    def node(t,x,y):
        n=nt.nodes.new('ShaderNode'+t);n.location=(x,y);return n
    b=node('Bump',-300,-300)
    b.inputs['Distance'].default_value=distance
    b.inputs['Strength'].default_value=strength
    tex=node('TexNoise',-590,-300)
    tex.inputs['Scale'].default_value=scale
    tex.inputs['Detail'].default_value=4
    tex.inputs['Roughness'].default_value=.58
    co=node('TexCoord',-1060,-230)
    scale_node=node('VectorMath',-845,-280)
    scale_node.operation='MULTIPLY'
    scale_node.inputs[1].default_value=stretch
    for out,inp in [(co.outputs['Object'],scale_node.inputs[0]),(scale_node.outputs[0],tex.inputs['Vector']),(tex.outputs[0],b.inputs['Height']),(b.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])]:
        nt.links.new(out,inp)
    return tex

def tint(name):
    mat=material(name,(.6,.56,.49))
    nt=mat.node_tree
    c=nt.nodes.new('ShaderNodeVertexColor');c.layer_name='COLOR_0';c.location=(-410,170)
    nt.links.new(c.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    return mat

def mesh(name,points,faces,mat=None,collection=setting):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.update()
    if mat:data.materials.append(mat)
    return link(name,data,collection)

def import_mesh(asset,slot,verts,faces):
    p=verts['pos'].astype(np.float64)*.01
    if args.clip:
        x0,y0,x1,y1=args.clip
        if x1<=x0 or y1<=y0: raise ValueError('invalid clipping range')
        a=p[faces,:2]
        keep=np.logical_and((a.max(1)>=[x0,y0]).all(1),(a.min(1)<=[x1,y1]).all(1))
        if not keep.any():return
        rows,idx=np.unique(faces[keep],return_inverse=True)
        p,verts,faces=p[rows],verts[rows],idx.reshape(-1,3)
    if args.casa:
        p=(hall.commons(p)-[-20,158,-14.22])*[-1,1,1]
    elif args.bridge:
        p=(hall.commons(p)-[-146.85,345.74045,-19.2])*[1,-1,1]
    else:
        p=(p-args.origin)*[1,-1,1]
    label=asset.stem+'  •  '+str(slot)
    mat=glow if slot==1 else base
    obj=mesh(label,p.tolist(),faces.tolist(),mat,objects)
    data=obj.data
    if data.validate(): raise ValueError(label+' needed mesh repair')
    attr=data.color_attributes.new(name='COLOR_0',type='FLOAT_COLOR',domain='POINT')
    colors=np.ones((len(p),4),np.float32)
    colors[:,:3]=verts['rgb']/255
    attr.data.foreach_set('color',colors.ravel())
    uv=data.uv_layers.new(name='StreetUV')
    uv.data.foreach_set('uv',np.ascontiguousarray(verts['uv'][faces]).ravel())
    obj['asset']=asset.name
    obj['section']=slot
    obj['source_triangles']=len(faces)
    data.update()
    print('Loaded',label,len(data.polygons),flush=True)
base=tint('StreetData  •  linear RGB')
glow=material('Fixtures  •  amber glass',(1,.68,.32),.31,3.)
for path in args.assets:
    for i,v,f in hall.sections(path):import_mesh(path,i,v,f)
if not objects.objects:raise ValueError('no faces to render')
if args.glb:
    # Keep the clean district meshes separate from the landscape and art lighting.
    bpy.ops.export_scene.gltf(filepath=str(args.out/'StreetData.glb'),export_format='GLB',
                              export_yup=True,export_extras=True,export_all_vertex_colors=True)
noise_bump(base,12,.012,.27)
sun=link('Afternoon sun',bpy.data.lights.new('Afternoon','SUN'),studio)
sun.data.energy=4.0
sun.data.angle=math.radians(5)
sun.data.color=(1,.814,.58)
sun.rotation_euler=Vector((-1,-.55,-.89)).to_track_quat('-Z','Y').to_euler()
def camera(name,p,target,lens=40):
    c=link(name,bpy.data.cameras.new(name),studio)
    c.location=p
    c.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    c.data.lens=lens
    c.data.clip_end=2400
    c.data.clip_start=.04
    return c
if args.casa:
    import plaza
    cameras=plaza.build(globals())
elif args.bridge:
    import banks
    banks.build(globals())
    cameras=[
        camera('River',(65,-48,49),(-4,-2,5.4),35),
        camera('WestTrail',(7,39.2,6.62),(-2,45.0,6.52),24),
        camera('EastTrail',(20,-42.1,6.27),(-4,-47.8,6.75),30),
        camera('Crossing',(7.9,52,11.35),(-1,-8,9.85),33),
        camera('Structure',(-48,-21,5.6),(2,-6,5.1),33)]
else:
    bounds=np.array([list(p) for o in objects.objects for p in o.bound_box])
    center=(bounds.max(0)+bounds.min(0))/2
    radius=max(2,np.linalg.norm(bounds.max(0)-bounds.min(0))*.5)
    cameras=[camera('Overview',center+np.array([1.53,-2.3,1.67])*radius,center,35)]
    cameras[0].data.clip_end=max(2400,6*radius)
sc.camera=cameras[0]
if args.blend:
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out/'Review.blend'),compress=True)
for c in cameras:
    if args.views!='all' and c.name not in args.views.split(','):continue
    sc.camera=c
    sc.render.filepath=str(args.out/(c.name+'.png'))
    bpy.ops.render.render(write_still=True)
