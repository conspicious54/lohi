"""Rebuild the central river route extract from a public district dataset."""
from pathlib import Path
import argparse, json, math, re
from shapely.geometry import shape, Point, LineString
from shapely.ops import substring,unary_union

if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('survey', type=Path, nargs='?', default=Path(__file__).resolve().parents[2] / 'Survey',
                    help='Folder containing the archived DistrictXY.json')
parser.add_argument('--out', type=Path, default=Path('Central.json'),
                    help='New output file, defaults to Central.json in the working directory')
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

# Trim at mapped endpoints only. Do not node lines at geometric crossings.
direct=[1856,1869,1865,1962,1870,1864,122,126,230,226,228,231,232,233,423,424,
        2870,1626,225,227,223,2871,2872,6127,6128,4334,4417,4329,4330]
segments={str(i):T[i]for i in direct}
seams=[]
def trim(i,suffix,a=None,b=None):
 g=T[i]
 def station(p):
  d=g.project(p)
  off=round(g.distance(p)*1000,3)
  assert off<1 or (i==1857 and off<46)
  record=dict(on=i,at_xy=one(g.interpolate(d)),offset_mm=off,accepted=off<1)
  if record not in seams:seams.append(record)
  return d
 start=0 if a is None else station(a)
 stop=g.length if b is None else station(b)
 assert stop>start
 segments[str(i)+suffix]=substring(g,start,stop)
trim(1857,'lead',end(T[6524],0),end(T[1856],0))
trim(6189,'b',end(T[6524]))
trim(1859,'a',None,end(T[1869]))
trim(1875,'a',None,end(T[1962],0))
six,nineteen=end(T[2870],0),end(T[6127],0)
trim(2869,'a',None,nineteen)
trim(2869,'b',nineteen,six)
trim(2869,'c',six)
assert abs(sum(segments['2869'+k].length for k in 'abc')-T[2869].length)<.001
def attrs(k,g):
 i=int(re.match(r'\d+',k).group());p=tr[i][0]
 return dict(id=i,width_ft=p['WIDTH_FT'],width_m=ft(p['WIDTH_FT']),surface=p['SURFACE_TYPE'],length_m=round(g.length,3),xy=coords(g))
lines={k:attrs(k,g)for k,g in segments.items()}
def route(name,keys):
 pts=[]
 for k in keys.split():
  xy=lines[k.lstrip('-')]['xy']
  if k.startswith('-'):xy=xy[::-1]
  if pts:assert pts[-1]==xy[0],(k,pts[-1],xy[0])
  pts.extend(xy[bool(pts):])
 l=LineString(pts)
 assert l.is_simple,name
 samples=[one(l.interpolate(i))for i in range(0,math.ceil(l.length),2)]+[pts[-1]]
 return dict(name=name,sequence=keys.split(),length_m=round(l.length,3),start=pts[0],end=pts[-1],targets_xy=samples)
routes={
 'approach':route('Confluence west landing','1857lead'),
 'west15':route('West trail via 15th and 16th','1856 -2869c -2869b -2869a'),
 'east15':route('East trail via Cherry Creek and Commons','6189b 1859a -1869 -1865 -1962 -1875a -1870 -1864 122 126 230 226 228 -231 232 233 -423 424'),
 'bridge16':route('16th Street ramp and timber deck','2870 1626 225 227 -223'),
 'bridge19':route('19th Street deck from Commons','2872 6128'),
 'ramp19':route('19th Street approach from west trail','6127'),
 'north_east':route('East link to Cuernavaca','2871 4329 4330'),
 'north_west':route('West link to Cuernavaca','4334 4417')}
def gap(k,last,j,at,why):
 a=routes[k][last];b=routes[j][at]
 return dict(xy=[a,b],distance_m=round(math.dist(a,b),3),enabled=False,reason=why)
gaps=[gap('approach','end','west15','start','1857 and 1856 near miss. Check the paved seam before snapping.'),
 gap('west15','end','north_west','start','2869 and 4334 near miss. Verify the bank handoff.'),
 gap('ramp19','end','bridge19','end','6127 and 6128 ramp endpoints. Grade and missing access geometry need review.')]
blocked=[]
for i,j in [(1626,2869),(1626,226),(1869,1875),(2872,2869),(6524,1860)]:
 pt=T[i].intersection(T[j])
 assert pt.geom_type=='Point' and not pt.is_empty
 blocked.append(dict(trails=[i,j],xy=one(pt),transfer=False))
water=unary_union([g for p,g in load('Water').values()])
wet=[]
for k,g in segments.items():
 cut=g.intersection(water)
 if cut.length:
  wet.append(dict(key=k,length_m=round(cut.length,3),from_xy=one(end(cut,0)),to_xy=one(end(cut))))
structures=[]
for i in [399,503,393,394,9,148,247,302,398,808]:
 p,g=br[i];hits=[]
 for k,line in segments.items():
  cut=line.intersection(g)
  for h in cut.geoms if hasattr(cut,'geoms')else [cut]:
   if h.length:hits.append(dict(key=k,from_xy=one(end(h,0)),to_xy=one(end(h)),length_m=round(h.length,3)))
 assert hits
 structures.append(dict(id=i,structure=p['STRUCTURE_NUM']or f'GIS {i}',name=p['BRIDGE_NAM'],role=p['PRIMARY_ON'],
  width_m=ft(p['WIDTH_FT']),length_m=ft(p['LENGTH_FT']),outline=coords(g.exterior),hits=hits))
crossings=[]
for i,(p,g)in load('Streets').items():
 for k,line in segments.items():
  if not line.intersects(g):continue
  inter=line.intersection(g)
  for pt in inter.geoms if hasattr(inter,'geoms')else [inter]:
   if pt.geom_type=='Point':
    crossings.append(dict(id=i,name=p['FULLNAME'],key=k,xy=one(pt),
     overlaps=[s['id']for s in structures if br[s['id']][1].covers(pt)]))
out=dict(road_crossings=crossings,units='metres',frame='District X east, Y south, Z unknown',lines=lines,routes=routes,structures=structures,
 junctions=seams,water_overlaps=wet,excluded_transfers=blocked,gaps=gaps)
with args.out.open('x', encoding='utf-8', newline='\n') as output:
    output.write(json.dumps(out, separators=(',', ':'), allow_nan=False) + '\n')
for k,v in routes.items():print(k,v['length_m'],v['start'],v['end'],len(v['targets_xy']))
print(len(lines), 'line pieces,', len(gaps), 'review gaps')
