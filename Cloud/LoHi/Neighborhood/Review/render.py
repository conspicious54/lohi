"""blender --background -t 1 -P render.py -- Review/West34Study outdir [draft]"""
import bpy as B, sys, struct, math, random
from pathlib import Path
from mathutils import Vector
src,out,*opts = sys.argv[sys.argv.index('--')+1:]
src,out=Path(src),Path(out)
out.mkdir(parents=True,exist_ok=True)
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=5 if 'draft' in opts else 16
sc.cycles.use_denoising=False
sc.cycles.max_bounces=2
sc.cycles.diffuse_bounces=2
sc.render.resolution_x=1080 if 'draft' in opts else 1600
sc.render.resolution_y=608 if 'draft' in opts else 900
sc.render.resolution_percentage=100
sc.render.film_transparent=False
sc.world=B.data.worlds.new('Sky')
sc.world.use_nodes=True
world=sc.world.node_tree
sky=world.nodes.new('ShaderNodeTexSky');sky.sky_type='NISHITA'
sky.sun_disc=False;sky.sun_elevation=.43;sky.sun_rotation=.72
world.links.new(sky.outputs[0],world.nodes.get('Background').inputs[0])
world.nodes.get('Background').inputs[1].default_value=.32
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.03
mats={}
def mat(key,colors,glow=False):
 if key in mats:return mats[key]
 m=B.data.materials.new(key);m.diffuse_color=(*colors,1)
 m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=m.diffuse_color
 glass=colors[2]>colors[0]*1.5
 p.inputs['Roughness'].default_value=.29 if glass else .75
 if glass:p.inputs['Metallic'].default_value=.32
 if glow:
  p.inputs['Emission Color'].default_value=(1,.64,.35,1)
  p.inputs['Emission Strength'].default_value=3
 mats[key]=m
 return m
def cube(name,x,y,z,w,d,h,color):
 B.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
 ob=B.context.object;ob.name=name;ob.scale=(w,d,h)
 ob.data.materials.append(mat(name,color))
for key,street in [('2232','2232 brick cottage'), ('2220','2220 townhouse'), ('pair','2240 and 2242 duplex')]:
 buf=(src/(key+'.hall')).read_bytes();offset=4
 for layer in ['Massing','Porch lights','Trim']:
  M,N=struct.unpack_from('<II',buf,offset);offset+=8
  xyz=[];cols=[];norm=[]
  for i in range(M):
   x,y,z,nx,ny,nz,u,v,r,g,b=struct.unpack_from('<8f3B',buf,offset)
   xyz.append((370+x/100,-457-y/100,z/100));norm.append(Vector((nx,-ny,nz)));cols.append((r,g,b));offset+=35
  faces=[];indices=[];palette={}
  for i in range(N//3):
   a,c,d=struct.unpack_from('<III',buf,offset);offset+=12
   p,q,s=map(Vector,[xyz[a],xyz[c],xyz[d]])
   cross=(q-p).cross(s-p)
   assert cross.length>1e-9
   if cross.dot(norm[a])<0:c,d=d,c
   faces.append((a,c,d))
   color=cols[a];index=palette.setdefault(color,len(palette));indices.append(index)
  mesh=B.data.meshes.new(street+' / '+layer)
  mesh.from_pydata(xyz,[],faces);mesh.update()
  obj=B.data.objects.new(mesh.name,mesh);sc.collection.objects.link(obj)
  for col in palette:
   mesh.materials.append(mat('RGB '+'-'.join(map(str,col)),tuple(x/255 for x in col),layer=='Porch lights'))
  for f,i in zip(mesh.polygons,indices):f.material_index=i
 assert offset==len(buf)
if not opts or 'geometry' in opts:
 B.ops.object.select_all(action='SELECT')
 B.ops.export_scene.gltf(filepath=str((out/'West34.glb').resolve()),use_selection=True,export_materials='EXPORT')
B.ops.object.select_all(action='DESELECT')
# Neutral presentation ground and sidewalk. Excluded from GLB and game bake.
cube('Presentation ground',0,-2,-.37,400,220,.45,(.16,.175,.126))
cube('Presentation lawn',0,-12,-.115,45,34,.215,(.218,.266,.104))
for j in range(-13,14):
 cube('Walk',1.872*j,6,.04,1.861,1.987,.095,(.54,.49,.416))
 if j not in (3,4,5):cube('Curb',1.872*j,8.75,-.044,1.863,.34,.153,(.377,.356,.294))
for x,w in [(-10.16,29.68),(17.65,14.706)]:cube('Verge',x,7.775,-.079,w,1.585,.179,(.268,.32,.13))
cube('Drive apron',7.486,7.973,-.091,5.611,1.97,.135,(.416,.382,.336))
B.context.object.rotation_euler.x=-.106
cube('Street',0,24,-.246,110,30.19,.244,(.107,.11,.116))
for x,w,edge in [(-367.865,1.54,3.25),(-356.612,1.582,3.212),(-379.521,1.415,2.21),(-382.529,1.415,1.18),(-362.802,3.25,2.678)]:
 cube('Entrance walks',x+370,(5+edge)/2,.006,w,5-edge,.059,(.449,.415,.358))
# Context trees at the edges of the frame. Branches and leaves are render-only.
random.seed(18)
def tree(x,y):
 p=[];f=[];ids=[]
 def limb(a,b,r,h):
  axis=(b-a).normalized()
  u=axis.cross(Vector((.004,1,0))).normalized()
  v=axis.cross(u).normalized()
  n=len(p)
  for o,t in [(a,r),(b,h)]:
   p.extend(o+t*(math.cos(k*math.pi/4)*u+math.sin(k*math.pi/4)*v) for k in range(8))
  for k in range(8):
   j=(k+1)%8
   f.append((n+k,n+j,n+j+8,n+k+8));ids.append(0)
 def sprig(a,b,r,h,depth):
  limb(a,b,r,h)
  if depth==0:
   for j in range(39):
    d=Vector((random.uniform(-1,1),random.uniform(-1,1),random.uniform(-.7,.7)))
    C=b+d*.85;u=d*.143;v=Vector((-u.y,u.x,.047))
    n=len(p);p.extend([C-u,C+v,C+u,C-v]);f.append((n,n+1,n+2,n+3));ids.append(random.choice([1,1,1,2,2,3,4]))
   return
  for k in range(4):
   a0=k*1.571+random.random()*1.28
   d=Vector((math.cos(a0),math.sin(a0),random.uniform(.16,1.44)))
   sprig(b,b+(d*.59+(b-a).normalized()*.6)*depth*.72,h,h*.58,depth-1)
 a=Vector((x,y,-.07));b=a+Vector((.11,.05,2.37))
 sprig(a,b,.238,.167,3)
 mesh=B.data.meshes.new('Context tree');mesh.from_pydata(p,[],f);mesh.update()
 for i,c in enumerate([(.135,.063,.04),(.158,.236,.058),(.236,.304,.062),(.054,.118,.054),(.323,.34,.083)]):mesh.materials.append(mat('Bark and leaves '+str(i),c))
 for tri,id in zip(mesh.polygons,ids):tri.material_index=id
 ob=B.data.objects.new('Context tree',mesh);sc.collection.objects.link(ob)
tree(18.1,4.3);tree(-17.44,3.536)
B.ops.object.light_add(type='SUN',location=(0,0,3))
sun=B.context.object
sun.rotation_euler=Vector((-.75,-.65,-.79)).to_track_quat('-Z','Y').to_euler()
sun.data.energy=3.22;sun.data.angle=.055;sun.data.color=(1.0,.84,.65)
B.ops.object.camera_add(location=(0,0,4))
cam=B.context.object;sc.camera=cam
def shoot(name,pos,target,lens,shift=.0):
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.data.lens=lens;cam.data.shift_y=shift
 sc.render.filepath=str((out/(name+'.png')).resolve())
 if 'geometry' not in opts:B.ops.render.render(write_still=True)
shoot('West34',(7.35,36,4.1),(.8,0,4.1),30.2,-.007)
if not opts or 'geometry' in opts:
 shoot('BrickCottage',(-4.1,14.9,1.874),(-.14,1.27,1.874),32,.112)
 scene=sc
 scene.render.filepath='//West34-review.png'
 from mathutils import Vector
 brick=scene.camera
 brick.name='02. 2232 front porch'
 pano=brick.copy()
 pano.data=brick.data.copy()
 pano.name='01. Street study'
 pano.location=(7.35,36,4.1)
 pano.rotation_euler=(Vector((.8,0,4.1))-pano.location).to_track_quat('-Z','Y').to_euler()
 pano.data.lens=30.2
 pano.data.shift_y=-.007
 scene.collection.objects.link(pano)
 scene.camera=pano
 for screen in B.data.screens:
  for area in screen.areas:
   if area.type=='VIEW_3D':
    space=area.spaces.active
    space.camera=pano
    space.region_3d.view_perspective='CAMERA'
    space.region_3d.view_camera_zoom=3
    space.shading.color_type='MATERIAL'
    space.overlay.show_overlays=False
 B.ops.object.select_all(action='DESELECT')
 B.ops.wm.save_as_mainfile(filepath=str((out/'West34.blend').resolve()),compress=True)
