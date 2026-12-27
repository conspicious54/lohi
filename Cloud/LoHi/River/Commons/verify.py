"""Validate the exported Commons study offline with Python, NumPy and Shapely."""
from pathlib import Path
import json,struct
import numpy as np
import shapely as sh
from math import hypot
base=Path(__file__).resolve().parent
def doc(file):
 return json.loads((base/(file+'.json')).read_text())
src=(base/'Commons.glb').read_bytes()
assert struct.unpack_from('<4sII',src)==(b'glTF',2,len(src))
size=struct.unpack_from('<I',src,12)[0]
g=json.loads(src[20:20+size]);offset=28+size
assert offset+struct.unpack_from('<I',src,offset-8)[0]==len(src)
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
 kind={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 n={'SCALAR':1,'VEC3':3}[a['type']]
 assert 'byteStride' not in v
 start=offset+v.get('byteOffset',0)+a.get('byteOffset',0)
 return np.frombuffer(src,kind,a['count']*n,start).reshape((-1,n))
checks=doc('Checks');trees={t['id']:t for t in doc('Trees')}
seen=set();count=0;area=0;walk=[];smallest=float('inf')
for node in g['nodes']:
 assert node.get('scale',[1,1,1])==[1,1,1] and 'rotation' not in node
 shift=np.array(node.get('translation',[0,0,0]))
 if 'extras' in node:
  e=node['extras'];t=trees[e['id']]
  assert e['id'] not in seen and e['species']==t['species']
  seen.add(e['id'])
  assert np.allclose(shift,[t['u']-220,0,t['v']-335],atol=.00002,rtol=0)
 for part in g['meshes'][node['mesh']]['primitives']:
  xyz=read(part['attributes']['POSITION']).astype('float64')+shift
  idx=read(part['indices']).reshape((-1,3))
  assert np.isfinite(xyz).all() and int(idx.max())<len(xyz) and part.get('mode',4)==4
  count+=len(idx)
  a,b,c=xyz[idx].transpose(1,0,2)
  normals=np.cross(b-a,c-a)
  areas=np.linalg.norm(normals,axis=1)*.5
  smallest=min(smallest,float(areas.min()))
  assert areas.min()>1e-10,(node['name'],areas.min())
  if node['name'] in ['Paved walks','Natural surface 229']:
   assert np.max(abs(xyz[:,1]-.042))<.0001 and (normals[:,1]>0).all()
   uv=xyz[:,[0,2]]+[220,335]
   walk.extend(sh.polygons(uv[idx]));area+=areas.sum()
assert seen==set(trees) and count==doc('Display')['triangles']
assert abs(area-checks['pathAreaM2'])<.05
route=doc('Routes')
# Require the rendered faces to match the city sampling and keep the open spur.
surface=sh.union_all(walk)
assert abs(surface.area-area)<.01
assert sh.get_num_geometries(surface.buffer(.0001))==1
probes=0
for r in route['paths']:
 line=sh.LineString(r['uv'])
 assert abs(line.length-r['lengthM'])<.01
 pts=sh.line_interpolate_point(line,np.arange(.03,line.length-.03,.5))
 assert np.all(sh.covers(surface,pts)),r['id']
 probes+=len(pts)
point=np.array(route['inspect']['uv'])
cut=surface.intersection(sh.LineString(point))
assert cut.length<hypot(*(point[1]-point[0]))-2.5
roots=sh.points([[t['u'],t['v']] for t in trees.values()])
assert min(sh.distance(roots,surface))>2
display={'triangles':count,'objects':len(g['nodes']),'treeOriginsMatched':len(seen),'walkAreaM2':round(float(area),3),'minFaceAreaM2':smallest,'renderedCenterlineProbes':probes,'treesUnderTwoMetresFromPath':0,'padSeparate':True}

# Stage horizontal routes on the actual exported surfaces, with a swept clearance test.
# Positive IDs follow the Denver feature direction, negative IDs reverse it.
import csv,sys
from math import ceil
features={p['id']:p['uv'] for p in route['paths']}
itineraries={
 'Meadow loop':[-223,-231,232,233,-422,420,130,129,-224],
 'Natural surface return':[224,-129,-131,-420,422,-233,-232,-229,228,223],
 'Spur 421 return':[421,-421],
 'Narrow walk 419 return':[-419,419],
 'East fork return':[-423,423]
}
display['routes']={}
waypoints=[]
for name,sequence in itineraries.items():
 points=[];ids=[];chain=[]
 for signed in sequence:
  coords=features[abs(signed)]
  if signed<0:coords=coords[::-1]
  if points:assert hypot(*np.subtract(points[-1],coords[0]))<.002
  line=sh.LineString(coords)
  k=ceil(line.length/1.2)
  start=chain[-1] if chain else 0.
  for i in range(int(bool(points)),k+1):
   step=line.length*i/k
   points.append(line.interpolate(step).coords[0]);ids.append(abs(signed));chain.append(start+step)
 assert hypot(*np.subtract(points[0],points[-1]))<.002
 trace=sh.LineString(points)
 assert surface.covers(trace)
 clearance=surface.boundary.distance(trace)
 assert clearance>.32,(name,clearance)
 display['routes'][name]=dict(lengthM=round(chain[-1],2),targets=len(points),minLateralClearanceM=round(clearance,3),directions=sequence)
 for j,((u,v),key,s) in enumerate(zip(points,ids,chain)):
  x=.402+(u+v)*2**-.5;y=205.975+(v-u)*2**-.5
  waypoints.append([name,j,key,round(s,3),round(u,4),round(v,4),round(x,4),round(y,4)])
display['routeTargets']=len(waypoints)
if '--export' in sys.argv:
 with (base/'WalkTargets.csv').open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['route','index','trailId','distance_m','u_m','v_m','district_x_m','district_y_m'])
  w.writerows(waypoints)
 (base/'MeshChecks.json').write_text(json.dumps(display,indent=2)+'\n')
print(json.dumps(display,indent=2))
