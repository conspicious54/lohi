"""Run in Blender 4.3+. All locations use local east along U and north opposite V."""
import bpy as B,json,random,math,sys
from pathlib import Path
from mathutils import Vector
from math import cos,sin,pi
from collections import defaultdict
base=Path(__file__).resolve().parent
scene=json.loads((base/'Layers.json').read_text())
trees=json.loads((base/'Trees.json').read_text())
B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene
random.seed(840)
R=random.uniform
def xyz(u,v,z):return Vector((u-220,335-v,z))
def group(name):
 c=B.data.collections.new(name);sc.collection.children.link(c);return c
paths=group('01 • Denver paths')
ground=group('02 • Land and channel')
grove=group('03 • Screened trees')
water=group('04 • Bank illustration')
design=group('05 • Presentation')
mats={}
def color(tone):
 return tuple((int(tone[i:i+2],16)/255.)**2.2 for i in [0,2,4])+(1,)
def mat(tone):
 if tone in mats:return mats[tone]
 m=B.data.materials.new(tone);m.diffuse_color=color(tone)
 m.use_nodes=True;surf=m.node_tree.nodes.get('Principled BSDF')
 surf.inputs['Base Color'].default_value=m.diffuse_color
 surf.inputs['Roughness'].default_value=.88
 mats[tone]=m;return m
class Batch:
 def __init__(self):self.points=[];self.faces=[];self.col=[];self.palette={}
 def add(self,pts,faces,tone):
  off=len(self.points);self.points.extend(pts)
  for i,f in enumerate(faces):
   self.faces.append(tuple(j+off for j in f))
   t=tone if isinstance(tone,str) else tone[i%len(tone)]
   self.col.append(self.palette.setdefault(t,len(self.palette)))
 def build(self,name,coll):
  m=B.data.meshes.new(name);m.from_pydata(self.points,[],self.faces)
  for t in self.palette:m.materials.append(mat(t))
  m.polygons.foreach_set('material_index',self.col);m.update()
  assert not m.validate(verbose=False),name
  ob=B.data.objects.new(name,m);coll.objects.link(ob)
  return ob
 def frustum(self,a,b,rad,top,tone,n=6,rough=0):
  axis=(b-a).normalized();v=axis.orthogonal().normalized();w=axis.cross(v)
  pts=[];faces=[]
  for P,k in [(a,rad),(b,top)]:
   for i in range(n):
    ang=i*2*pi/n
    pts.append(P+k*(cos(ang)*v+sin(ang)*w)*R(1-rough,1+rough))
  for i in range(n):faces.append((i,(i+1)%n,n+(i+1)%n,n+i))
  faces.extend([tuple(range(n-1,-1,-1)),tuple(range(n,2*n))])
  self.add(pts,faces,tone)
 def crown(self,o,rx,ry,rz,tone,k=6):
  pts=[o+Vector((0,0,-rz))];faces=[]
  for j in range(2):
   for i in range(k):
    a=(i+j*.48)*2*pi/k;r=R(.74,1.11)
    pts.append(o+Vector((rx*r*cos(a),ry*r*sin(a),rz*((j-.5)*.86+R(-.11,.11)))))
  pts.append(o+Vector((0,0,rz)))
  for i in range(k):
   a=i+1;b=1+(i+1)%k
   faces.extend([(0,b,a),(a,b,k+a),(k+a,b,k+b),(k+a,k+b,2*k+1)])
  self.add(pts,faces,tone)
for f in scene['layers']:
 m=Batch()
 for tri in f['faces']:
  a,b,c=[xyz(*p,f['z']) for p in tri]
  if (b-a).cross(c-a).z<0:b,c=c,b
  m.add([a,b,c],[(0,1,2)],f['tone'])
  if f['wall']:m.add([Vector((p.x,p.y,-4.2)) for p in (a,b,c)],[(0,2,1)],f['wall'])
 for ring in f['rings']:
  for p,q in zip(ring,ring[1:]):
   m.add([xyz(*p,f['z']),xyz(*q,f['z']),xyz(*q,-4.2),xyz(*p,-4.2)],[(3,2,1,0)],f['wall'])
 m.build(f['name'],paths if f['name'] in ['Paved walks','Natural surface 229'] else ground)
# Illustrative contraction joints follow each width, clear of forks and pad.
routes=json.loads((base/'Routes.json').read_text())
seams=Batch()
for row in routes['paths']:
 if row['surface']!='Concrete':continue
 chain=[xyz(*p,.047) for p in row['uv']]
 step=max(2.04,row['widthM']*1.13);nextS=step;total=0
 for p,end in zip(chain,chain[1:]):
  dist=(end-p).length
  if dist==0:continue
  while nextS<total+dist:
   t=p.lerp(end,(nextS-total)/dist);nextS+=step
   if min((t-v).length for v in (chain[0],chain[-1]))<4:continue
   if min((t-xyz(*v['uv'],.047)).length for v in routes['junctions'])<4:continue
   if (t-xyz(185,312,.047)).length<9:continue
   d=(end-p).normalized()
   n=Vector((-d.y,d.x,0))*(row['widthM']/2-.082)
   seams.add([t-n-d*.021,t-n+d*.021,t+n+d*.021,t+n-d*.021],[(0,1,2,3)],'b6ab8e')
  total+=dist
seams.build('Joint study • decorative',paths)
# Crown height and spread are design proxies from historical diameter classes.
dim=[]
for t in trees:
 random.seed(int(t['id']));m=Batch();o=xyz(t['u'],t['v'],0);u=t['group']
 size=min(4,int(t['diameter'].split(' ')[0])//6)
 h=R(6.6,9.8)+size*1.6
 if u=='Cottonwood':h+=2.8
 if u=='Pine':h+=1.65
 r=.103+size*.046
 bark='83583a' if u=='Pine' else '6e5141'
 m.frustum(o,o+Vector((0,0,.72*h)),r,.063,bark,7)
 if u=='Pine':
  low=random.choice(['204d3d','295744','295543'])
  mid=random.choice(['32614a','386b53','3b795e'])
  for j in range(5):
   z=h*(.228+j*.132);radius=h*.193*(1-.148*j)
   bottom=o+Vector((0,0,z))
   m.frustum(bottom,bottom+Vector((.08*j/5,0,h*(.245 if j<4 else .244))),radius,.069,(low,mid,mid,low,mid),9,.18)
  radius=.225*h
 else:
  shades={'Cottonwood':['4e8752','77a053','829f49','7aab65'],'Honey Locust':['94ae43','9baf49','d4ae45','d2b953'],'Oak':['739340','788d3d','969e42','79954a','608447'],'Other':['77a376','639668','678c55','899d53']}[u]
  radius=h*(.308 if u=='Cottonwood' else .356)
  for j in range(5):
   angle=j*2.38+R(-.22,.22)
   edge=o+Vector((cos(angle)*radius*.57,sin(angle)*radius*.57,h*R(.553,.736)))
   m.frustum(o+Vector((0,0,h*.292)),edge,.08,.045,bark,4)
   m.crown(edge,radius*.65,radius*.69,h*R(.167,.232),random.choice(shades))
  m.crown(o+Vector((0,0,h*.73)),radius*.824,radius*.777,h*.27,random.choice(shades),7)
 ob=m.build('Tree '+t['id']+' • '+t['species'],grove)
 for k in ['id','u','v','species']:ob[k]=t[k]
 # Object origin at each tree so a replacement can rotate or move independently.
 for vertex in ob.data.vertices:vertex.co-=o
 ob.location=o
 dim.append(dict(site=t['id'],displayHeightM=round(h,2),proxySpreadM=round(2*radius,2)))
random.seed(607)
rocks=Batch();shrubs=Batch();foam=Batch()
for u,v,d in scene['bank']:
 for k in range(3):
  x=u+R(-.61,.61);y=v+R(-.41,.612);s=R(.39,.944)
  rocks.crown(xyz(x,y,-.34),s,s*.84,s*.85,random.choice(['967b5e','a28269','95826d','b09e7e','ccb28d']),5)
 for k in range(1 if u<140 else 3):
  if d<6 or random.random()<.25:continue
  x=u+R(-.5,.5);y=v+R(.79,2.777);s=R(.45,1.02)
  shrubs.crown(xyz(x,y,.425),s,s*.867,s*.86,random.choice(['9c9737','c69432'] if u<140 else ['537b4d','4b7245','649049']),5)
for u,v in scene['ripples']:
 a=R(.5,2.28);b=R(.09,.34)
 foam.add([xyz(u-a,v+a*.22,-.636),xyz(u+b,v+b,-.636),xyz(u+a,v-a*.22,-.636),xyz(u-b,v-b,-.636)],[(0,1,2,3)],random.choice(['5ca9a8','409293','469a9c','31878e']))
rocks.build('Riprap • illustrative',water)
shrubs.build('Willow and rabbitbrush • illustrative',water)
foam.build('Light on water',water)
sc.world=B.data.worlds.new('Warm sky');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.82,.919,1,1);bg.inputs['Strength'].default_value=.67
sun=B.data.lights.new('Low sun','SUN');sun.energy=4.08;sun.angle=.093;sun.color=(1,.866,.678)
sunob=B.data.objects.new('Low sun',sun);design.objects.link(sunob)
sunob.rotation_euler=Vector((.854,.35,-.947)).to_track_quat('-Z','Y').to_euler()
cam=B.data.cameras.new('Commons');cam.type='ORTHO';c=B.data.objects.new('Commons',cam);design.objects.link(c)
sc.camera=c
sc.render.engine='CYCLES';sc.cycles.use_denoising=False
sc.cycles.samples=16;sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1
sc.render.resolution_x=1780;sc.render.resolution_y=1040;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.19
def frame(camobj,vec,points):
 camobj.rotation_euler=(-vec).to_track_quat('-Z','Y').to_euler()
 mat=camobj.rotation_euler.to_matrix()
 p=[mat.transposed()@x for x in points]
 bounds=[(min(a),max(a)) for a in zip(*p)]
 camobj.location=mat@Vector([(a+b)*.5 for a,b in bounds])+vec.normalized()*710
 camobj.data.clip_end=2400
 camobj.data.ortho_scale=max(bounds[0][1]-bounds[0][0],(bounds[1][1]-bounds[1][0])*1780/1040)*1.094
frame(c,Vector((.118,-1,1.138)),[xyz(*p,z) for f in scene['layers'] if f['rings'] for ring in f['rings'] for p in ring for z in [-4,14]])
detail=c.copy();detail.data=c.data.copy();detail.name='Spur 421 • study camera'
detail.location=xyz(183,315,0)+Vector((-26,-64,73))
detail.rotation_euler=Vector((26,64,-73)).to_track_quat('-Z','Y').to_euler()
detail.data.ortho_scale=99
design.objects.link(detail)
sc.render.filepath='//Commons.png'

B.ops.object.select_all(action='DESELECT')
for coll in [paths,grove,ground,water]:
 for ob in coll.objects:ob.select_set(True)
tri=sum(len(p.vertices)-2 for ob in sc.objects if ob.type=='MESH' for p in ob.data.polygons)
print('Study',len(grove.objects),tri,flush=True)
def export():
 B.ops.export_scene.gltf(filepath=str(base/'Commons.glb'),use_selection=True,export_extras=True,export_materials='EXPORT')
 (base/'Display.json').write_text(json.dumps(dict(triangles=tri,trees=dim),separators=(',',':')))
if '--draft' not in sys.argv:export()
B.ops.mesh.primitive_plane_add(size=3200,location=(0,0,-4.21))
floor=B.context.object;floor.name='Studio backdrop • excluded from GLB';floor.data.materials.append(mat('e8e7db'))
for screen in B.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active;space.camera=c;space.region_3d.view_perspective='CAMERA';space.shading.color_type='MATERIAL';space.overlay.show_overlays=False
if '--draft' in sys.argv:
 sc.render.resolution_percentage=55;sc.cycles.samples=2;sc.render.filepath=str(base/'draft.png')
else:
 B.ops.wm.save_as_mainfile(filepath=str(base/'Commons.blend'),compress=True)
 sc.render.filepath=str(base/'Raw.png')
B.ops.render.render(write_still=True)
sc.camera=detail
if '--draft' not in sys.argv:
 sc.render.resolution_percentage=80
 sc.cycles.samples=12
sc.render.filepath=str(base/('draft2.png' if '--draft' in sys.argv else 'RawDetail.png'))
B.ops.render.render(write_still=True)
