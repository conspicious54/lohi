"""Build the Commons north reach from the archived Denver layers. Requires Shapely 2.1+."""
import csv,json,math,random,collections,sys
from pathlib import Path
from shapely.geometry import shape,box,Point,LineString,Polygon,mapping
import shapely as sh
from shapely.ops import nearest_points
from itertools import pairwise
from math import sqrt,dist,cos,sin
ROOT=Path(__file__).resolve().parent
S=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parents[1]/'Survey'
data=json.loads((S/'DistrictXY.json').read_text())['layers']
def save(n,d,pretty=False):
 (ROOT/n).write_text(json.dumps(d,allow_nan=False,indent=2 if pretty else None,ensure_ascii=False,separators=(',',':'))+'\n')
q=sqrt(.5)
def local(x,y):return (x-y+205.573)*q,(x+y-206.377)*q
def district(u,v):return (.402+(u+v)*q,205.975+(v-u)*q)
def rows(layer):
 for row in data[layer]:
  g=shape({'type':row['geom'][0],'coordinates':row['geom'][1]})
  yield row['props'],sh.transform(g,local,interleaved=False)
def parts(g):
 if g.is_empty:return
 if g.geom_type=='Polygon':yield g
 elif hasattr(g,'geoms'):
  for f in g.geoms:yield from parts(f)
def strip(g):return sh.set_precision(sh.union_all(list(parts(g))),.002)
def short(xy):return [[round(x,4),round(y,4)] for x,y in xy]
B=box(21,160,420,512)
park=next(g for p,g in rows('Parks') if p['OBJECTID']==51).intersection(B)
river=next(g for p,g in rows('Water') if p['OBJECTID']==7153282).intersection(B)
lines={};paths=[];bytype=collections.defaultdict(list)
for p,g in rows('Trails'):
 if p['LOCATION']!='Commons Park' or not g.intersects(B):continue
 k=p['OBJECTID']; center=g.intersection(B)
 width=p['WIDTH_FT']*.3048
 assert center.geom_type=='LineString' and width>0
 lines[k]=center
 surf=p['SURFACE_TYPE']
 bytype[surf].append(g.buffer(width/2,quad_segs=6).intersection(B))
 paths.append(dict(id=k,surface=surf,widthFt=p['WIDTH_FT'],widthM=round(width,4),lengthM=round(center.length,3),uv=short(center.coords)))
assert len(paths)==25
# Hand trace of the flared end on Denver ParkArt Commons Park (2021 plan).
pad=Polygon([[191.01, 312.82], [188.72, 312.76], [187.05, 313.05], [185.4, 313.44], [183.83, 314.28], [182.44, 315.55], [181.31, 317.0], [180.53, 315.76], [180.05, 314.25], [179.75, 312.47], [179.8, 310.75], [180.3, 308.95], [181.05, 307.33], [182.31, 305.97], [183.86, 305.02], [184.5, 306.74], [185.5, 308.63], [187.12, 310.06], [189.05, 310.65], [190.68, 310.82]])
assert pad.is_valid and pad.contains(Point(lines[421].coords[-1]))
padGap=pad.distance(lines[233])-.1524*next(r['widthFt'] for r in paths if r['id']==233)
assert padGap>2.5
concrete=strip(sh.union_all(bytype['Concrete']+[pad]))
earth=strip(sh.union_all(bytype['Natural Surface']).difference(concrete))
walk=strip(concrete.union(earth))
assert len(list(parts(walk)))==1
assert walk.distance(river)>2.8
# Distinguish real surveyed junctions from close approaches and clipped endpoints.
junctions=[]
for i,(a,g) in enumerate(lines.items()):
 for b,h in list(lines.items())[:i]:
  if g.distance(h)>.004:continue
  u,v=nearest_points(g,h)[0].coords[0]
  node=next((r for r in junctions if dist(r['uv'],(u,v))<.02),None)
  if not node:
   node=dict(uv=[round(u,4),round(v,4)],paths=[]);junctions.append(node)
  node['paths']=sorted(set(node['paths']+[a,b]))
# Include all intersections even when the same paths meet twice.
for k,g in lines.items():
 for p in [g.coords[0],g.coords[-1]]:
  hits=[i for i,h in lines.items() if h.distance(Point(p))<.004]
  if len(hits)>1 and all(dist(j['uv'],p)>.02 for j in junctions):
   junctions.append(dict(uv=[round(c,4) for c in p],paths=sorted(hits)))
pa,pb=nearest_points(lines[421],lines[233])
inspect=dict(fromTrail=421,toTrail=233,separationM=round(pa.distance(pb),3),
    uv=short([pa.coords[0],pb.coords[0]]),districtXY=short([district(*p.coords[0]) for p in [pa,pb]]))
save('Routes.json',dict(units='Commons U,V in metres',paths=paths,junctions=junctions,inspect=inspect,pad421=short(pad.exterior.coords)))
# Densely probe proposed flat trail tops against the union of buffered city widths.
sh.prepare(walk);n=0
for r in paths:
 g=lines[r['id']]
 for i in range(1,math.ceil(g.length/.35)):
  a=i*.35
  if g.length-a<.1:continue
  p=g.interpolate(a);u,v=p.coords[0];p0,p1=[g.interpolate(a+t).coords[0] for t in (-.08,.08)]
  nx,ny=p0[1]-p1[1],p1[0]-p0[0];scale=(r['widthM']/2-.055)/math.hypot(nx,ny)
  for sign in (-1,0,1):
   pt=Point(u+nx*scale*sign,v+ny*scale*sign)
   if B.contains(pt):
    assert walk.covers(pt),(r['id'],pt);n+=1
# Fill the short ribbon between the district park extent and NHD bank.
bank=[]
for u in [21.01,*range(22,420),419.99]:
 section=LineString([(u,160),(u,512)])
 edge=river.intersection(section).bounds[3]
 base=next(g for g in [park.intersection(section)] if not g.is_empty).bounds[1]
 bank.append([u,edge,base])
bank[0][0]=21;bank[-1][0]=420
tie=Polygon([(x,y-1) for x,y,z in bank]+[(x,z+1) for x,y,z in bank[::-1]])
water=strip(river)
domain=strip(sh.union_all([park,tie,walk.buffer(.38)]).intersection(B).difference(water))
assert domain.covers(walk) or walk.difference(domain).area<.003
land={p['OBJECTID']:g for p,g in rows('Land') if p['LOCATION']=='Commons'}
layers=[]
def layer(name,tone,z,g,wall=None):
 if g.is_empty:return
 polys=list(parts(g))
 tri=[short(face.exterior.coords[:3]) for poly in polys for face in sh.constrained_delaunay_triangles(poly).geoms]
 area=sum(Polygon(t).area for t in tri)
 assert abs(area-g.area)<.003,(name,area,g.area)
 sides=[short(ring.coords) for poly in polys for ring in [poly.exterior,*poly.interiors]] if wall else []
 layers.append(dict(name=name,tone=tone,z=z,faces=tri,rings=sides,wall=wall))
layer('South Platte','287f89',-.7,water,'326377')
layer('Paved walks','f5e5bf',.042,concrete)
layer('Natural surface 229','cb9463',.042,earth)
# Backing slab and all habitat areas are presentation layers. Never use them as a height field.
layer('Park base','a4b461',-.06,domain,'9e7858')
free=strip(domain.difference(walk))
for title,key,color in [('Willow bank',1226,'678956'),('Rabbitbrush bank',1225,'aca967'),('Ponderosa grove',709,'79a660'),('Locust belt',1803,'7ea170'),('Bluegrass',710,'88af67'),('Brome north',1228,'b3b063'),('Brome meadow',708,'9ead59'),('Cottonwood understorey',1802,'819c57')]:
 a=strip(land[key].intersection(free));layer(title,color,0,a);free=strip(free.difference(a))
layer('Turf and ties','77a661',0,free)
layer('Water shallows','449c9d',-.678,strip(water.intersection(domain.buffer(4.5))))
layer('Waterline','79bcb1',-.664,strip(water.intersection(domain.buffer(1.25))))
trees=[];counts=collections.Counter()
for r in csv.DictReader((S/'Commons.csv').open()):
 p=Point(float(r['u']),float(r['v']))
 if r['screen']!='review' or not B.contains(p):continue
 assert p.distance(walk)>1.99 and p.distance(water)>2.99
 if not domain.covers(p):continue
 name=r['species'];counts[name]+=1
 family=next((k for k in ['Pine','Cottonwood','Oak','Honey Locust'] if name.startswith(k)),'Other')
 trees.append(dict(id=r['site_id'],species=name,group=family,diameter=r['diameter_class'],date=r['inventory_date'],u=p.x,v=p.y,x=float(r['x']),y=float(r['y'])))
save('Trees.json',trees)
ripples=[];random.seed(311)
for i in range(1000):
 u=random.uniform(23,418)
 v=bank[round(u)-21][1]-random.uniform(3,45)
 p=Point(u,v)
 if water.contains(p) and water.boundary.distance(p)>3.1:ripples.append([round(u,3),round(v,3)])
# The lip is decorative. Do not add permanent rock colliders or move the tree anchors.
edge=[(round(x,3),round(y,3),walk.distance(Point(x,y))) for x,y,z in bank]
save('Layers.json',dict(layers=layers,ripples=ripples,bank=edge))
report=dict(lengthM=round(sum(g.length for g in lines.values()),3),waterClearanceM=round(walk.distance(river),3),paths=len(paths),junctions=len(junctions),widthsFt=sorted(set(p['widthFt'] for p in paths)),
            padAreaM2=round(pad.area,3),padTo233M=round(padGap,3),padToTreeM=round(min(Point(t['u'],t['v']).distance(pad) for t in trees),3),pathAreaM2=round(walk.area,2),footprintComponents=len(list(parts(walk))),probeCount=n,
            trees=len(trees),minTreeCentreToWalkM=round(min(Point(t['u'],t['v']).distance(walk) for t in trees),3),species=counts,
            earliestSurvey=min(t['date'] for t in trees),latestSurvey=max(t['date'] for t in trees),inspect=inspect)
save('Checks.json',report,True);print(report)
