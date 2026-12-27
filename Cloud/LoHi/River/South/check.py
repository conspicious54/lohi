"""Verify serialized survey continuity and sample positions without GIS dependencies."""
from pathlib import Path
if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
import json,math,bisect
study=json.loads(Path(__file__).with_name('South.json').read_text())
lines=study['lines']
routes=study['routes']
def length(a,b):return math.dist(a,b)
def measure(pts):return sum(length(a,b)for a,b in zip(pts,pts[1:]))
def geometry(keys):
 out=[]
 for key in keys:
  p=lines[key.lstrip('-')]['xy']
  p=p[::-1]if key.startswith('-')else p
  if out:assert p[0]==out[-1],key
  out.extend(p[bool(out):])
 return out
for k,item in lines.items():
 assert item['width_m']==round(item['width_ft']*.3048,4)>0
 assert item['surface']=='Concrete'
 assert abs(measure(item['xy'])-item['length_m'])<.00051
for key,r in routes.items():
 p=geometry(r['sequence'])
 reversed_keys=[k[1:]if k.startswith('-')else '-'+k for k in reversed(r['sequence'])]
 assert geometry(reversed_keys)==p[::-1]
 a=r['targets_xy']
 assert p[0]==r['start']==a[0]and p[-1]==r['end']==a[-1]
 assert abs(measure(p)-r['length_m'])<.00051
 accum=[0.]
 for u,v in zip(p,p[1:]):
  assert length(u,v)>0
  accum.append(accum[-1]+length(u,v))
 assert len(a)==math.ceil(accum[-1]/2)+1
 for i,q in enumerate(a[:-1]):
  j=bisect.bisect_right(accum,i*2)-1
  t=(2*i-accum[j])/(accum[j+1]-accum[j])
  ref=[x+t*(y-x)for x,y in zip(p[j],p[j+1])]
  assert length(q,ref)<.00071
 assert all(length(u,v)<=2.002 for u,v in zip(a,a[1:]))
 print(key,r['length_m'],'m',len(a),'XY targets')
assert routes['loop']['start']==routes['loop']['end']
assert routes['east']['end']==routes['west']['end']==routes['east_outer']['end']
assert routes['east']['sequence'][-3:]==routes['west']['sequence'][-3:]
assert all(not g['enabled'] for g in study['gaps'])
assert all(g['offset_mm']<1 for g in study['junctions'])
for i,keys in [(610,{'3544f','5714d'}),(277,{'1857a','6189a'}),(278,{'4887','918'}),(230,{'5714c'}),(707,{'3544f'}),(276,{'6524'})]:
 bridge=next(b for b in study['structures']if b['id']==i)
 assert keys.issubset({h['key']for h in bridge['hits']})
assert len(routes) == 8
assert sum(len(r['targets_xy']) for r in routes.values()) == 7462
assert all(road['overlaps'] for road in study['road_crossings'])
for gap in study['gaps']:
    assert abs(math.dist(*gap['xy']) - gap['distance_m']) < .002
print('PASS',len(lines),'segments,',len(study['road_crossings']),'road overlaps,',sum(len(r['targets_xy'])for r in routes.values()),'samples')
