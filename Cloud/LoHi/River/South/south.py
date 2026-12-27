"""Rebuild the southern river route extract from a public district dataset."""
from pathlib import Path
import argparse, json, math
from shapely.geometry import shape, Point, LineString
from shapely.ops import substring,unary_union

if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('survey', type=Path, nargs='?', default=Path(__file__).resolve().parents[2] / 'Survey',
                    help='Folder containing the archived DistrictXY.json')
parser.add_argument('--out', type=Path, default=Path('South.json'),
                    help='New output file, defaults to South.json in the working directory')
args = parser.parse_args()
snapshot = args.survey / 'DistrictXY.json'
if not snapshot.is_file():
    raise SystemExit('DistrictXY.json is required to rebuild. Use the full survey archive or run check.py to verify the compact extract.')
data = json.loads(snapshot.read_text(encoding='utf-8'))
if data['axes'] != ['east','south'] or data['units'] != 'm' or data['origin'] != [-105.0093008,39.76018]:
    raise ValueError('Expected LoHi district XY metres with the project origin.')
layers = data['layers']

def load(key):
 return {f['props']['OBJECTID']:(f['props'],shape(dict(type=f['geom'][0],coordinates=f['geom'][1])))for f in layers[key]}
tr,br=load('Trails'),load('Bridges')
T={k:g for k,(p,g) in tr.items()}

def coords(g):return [[round(x,3),round(y,3)]for x,y in g.coords]
def one(g):return coords(g)[0]
def end(g,last=1):return Point(g.coords[-1 if last else 0])
def ft(v):return None if v is None else round(v*.3048,4)

# Preserve source orientation. Only split at a measured endpoint on another line.
direct=[6524,4887,4877,4773,4771,2864,1029,207,206,3613,918,917,914,473,5713,1585,3542,3543,3545]
segments={str(i):T[i]for i in direct}
seams=[]
def split(g,n,letters,points):
 assert len(letters)==len(points)+1
 cuts=[0]+[g.project(p)for p in points]+[g.length]
 assert cuts==sorted(cuts)
 for p,d in zip(points,cuts[1:]):
  assert g.distance(p)<.001
  seams.append(dict(on=n,at_xy=one(p),offset_mm=round(g.distance(p)*1000,3)))
 for key,a,b in zip(letters,cuts,cuts[1:]):
  line=substring(g,a,b)
  segments[str(n)+key]=line
 assert abs(sum(segments[str(n)+c].length for c in letters)-g.length)<1e-6
south,inner,outer,north=T[3544].geoms
segments.update({'3544a':north,'3544b':inner,'3544c':outer})
split(south,3544,'def',[end(T[3543]),end(T[3545],0)])
split(T[5714],5714,'abcd',[end(T[5713]),end(T[1585]),end(south)])
split(T[1857],1857,'ab',[end(T[6524],0)])
split(T[6189],6189,'ab',[end(T[6524])])

def describe(k,g):
 idx=int(k.rstrip('abcdef'))
 p=tr[idx][0]
 assert g.is_simple and p['WIDTH_FT']>0
 return dict(id=idx,width_ft=p['WIDTH_FT'],width_m=ft(p['WIDTH_FT']),surface=p['SURFACE_TYPE'],
             length_m=round(g.length,3),xy=coords(g))
lines={k:describe(k,v) for k,v in segments.items()}
def reverse(seq):return [k[1:]if k[0]=='-' else '-'+k for k in reversed(seq)]
def route(seq):
 pts=[]
 for k in seq:
  xy=lines[k.lstrip('-')]['xy']
  if k.startswith('-'):xy=xy[::-1]
  if pts:assert pts[-1]==xy[0],(k,pts[-1],xy[0])
  pts.extend(xy[bool(pts):])
 line=LineString(pts)
 assert line.is_simple
 sample=[one(line.interpolate(i))for i in range(0,math.ceil(line.length),2)]+[pts[-1]]
 # Four-metre chords in both directions rank where bike sweeps deserve extra checks.
 turns=[]
 for i in range(4,int(line.length)-3):
  a,b,c=[line.interpolate(j)for j in (i-4,i,i+4)]
  turn=math.degrees(math.acos(min(1,max(-1,((b.x-a.x)*(c.x-b.x)+(b.y-a.y)*(c.y-b.y))/(a.distance(b)*b.distance(c))))))
  if turn>25:turns.append((turn,i,one(b)))
 review=[]
 for angle,i,p in sorted(turns,reverse=True):
  if all(abs(i-r['station_m'])>=12 for r in review):
   review.append(dict(station_m=i,turn_deg=round(angle,1),xy=p))
 return dict(sequence=seq,length_m=round(line.length,3),start=pts[0],end=pts[-1],targets_xy=sample,turn_review=review)
# Both comparison runs start at the same west landing of structure 276.
west='-1857a -4887 4877 -4773 -4771 -2864 1029 -207 -206 -3613 -5714d'.split()
east='6524 -6189a -918 917 914 473 3544a 3544b 3544d 3544e 3544f'.split()
alt=[k if k!='3544b'else '3544c'for k in east]
tail=['-5714c','-5714b','-5714a']
routes={k:route(s)for k,s in {
 'west':west+tail,'east':east+tail,'loop':west+reverse(east),
 'east_outer':alt+tail,'gulch':west+tail[:2]+['-5713'],
 'long_south':['-1857b']+alt+tail[:2]+['-5713'],
 'colfax_access':['-5714c','-1585'],'first_street':['-3543','3542']}.items()}

# Map all edge-to-structure intersections. Missing labels never infer deck elevation.
structures=[]
for i in [276,277,278,423,610,707,587,485,230,31,740,742]:
 p,g=br[i]
 assert g.geom_type=='Polygon'
 hits=[]
 for k,line in segments.items():
  cut=line.intersection(g)
  if not cut.length:continue
  for part in (cut.geoms if hasattr(cut,'geoms')else [cut]):
   if part.length:hits.append(dict(key=k,from_xy=one(end(part,0)),to_xy=one(end(part)),length_m=round(part.length,3)))
 assert hits
 structures.append(dict(id=i,structure=p['STRUCTURE_NUM']or f'GIS {i}',name=p['BRIDGE_NAM'],
  role='trail bridge' if i in [276,423,707,485,31] else 'road overlap' if p['PRIMARY_ON']=='Vehicular' else 'unlabeled overlap',
  width_m=ft(p['WIDTH_FT']),length_m=ft(p['LENGTH_FT']),outline=coords(g.exterior),hits=hits))
roads=[]
for i,(p,g) in load('Streets').items():
 for k,v in segments.items():
  if not g.intersects(v):continue
  cut=g.intersection(v)
  for pt in cut.geoms if hasattr(cut,'geoms')else [cut]:
   assert pt.geom_type=='Point'
   roads.append(dict(id=i,name=p['FULLNAME'],key=k,xy=one(pt),
    overlaps=[s['id']for s in structures if br[s['id']][1].covers(pt)]))
water=unary_union([g for p,g in load('Water').values()])
gaps=[]
def hold(g,reason):
 gaps.append(dict(xy=coords(g),distance_m=round(g.length,3),enabled=False,reason=reason))
# Geometric uncertainty only. No fabricated links inserted into the routes.
landing=T[6524].intersection(water).difference(br[276][1])
assert .90<landing.length<.92
hold(landing,'USGS water extends past the city deck outline at the west landing of bridge 276. Verify bank and approach elevations.')
for k,point,ref,reason in [
 (1585,end(T[1585],0),350478,'Colfax ramp ends short of the street centerline. No through crossing inferred.'),
 (3542,end(T[3542]),367113,'1st Street ramp stops short of the road centerline. Check the curb and road level.')]:
 street=load('Streets')[ref][1]
 hold(LineString([point,street.interpolate(street.project(point))]),reason)
assert T[3544].intersection(water).difference(br[707][1]).is_empty
# The closed loop also needs a smooth steering transition across the start/end seam.
ring=LineString(routes['loop']['targets_xy'])
a,b,c=[ring.interpolate(d)for d in [ring.length-4,0,4]]
angle=math.degrees(math.acos(max(-1,min(1,((b.x-a.x)*(c.x-b.x)+(b.y-a.y)*(c.y-b.y))/(a.distance(b)*b.distance(c))))))
routes['loop']['turn_review'].append(dict(station_m=0,turn_deg=round(angle,1),xy=one(b)))
out=dict(units='metres',frame='District X east and Y south, no elevation',lines=lines,routes=routes,structures=structures,
         junctions=seams,road_crossings=roads,gaps=gaps,south_clip_xy=[routes[k]['end']for k in ['west','gulch']])
with args.out.open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(out, separators=(',', ':'), allow_nan=False) + '\n')
for name,r in routes.items():print(name,r['length_m'],len(r['targets_xy']),r['turn_review'][:2])
print(len(lines),'lines',len(roads),'road crossings',len(structures),'structures')
