"""Standard-library checks of the exported central route study."""
import bisect,math,json
from pathlib import Path
if not __debug__:
    raise SystemExit('Run with Python assertions enabled.')
root=Path(__file__).resolve().parent
d=json.loads((root/'Central.json').read_text())
lines=d['lines'];routes=d['routes']
def get_points(seq):
 p=[]
 for token in seq:
  xy=lines[token.lstrip('-')]['xy']
  if token.startswith('-'):xy=xy[::-1]
  if p:assert p[-1]==xy[0],token
  p.extend(xy[bool(p):])
 return p
for k,l in lines.items():
 assert l['width_m']==round(l['width_ft']*.3048,4)>0
 assert abs(sum(math.dist(a,b)for a,b in zip(l['xy'],l['xy'][1:]))-l['length_m'])<.00051
for name,r in routes.items():
 pts=get_points(r['sequence'])
 rev=[i[1:]if i.startswith('-')else '-'+i for i in r['sequence'][::-1]]
 assert pts[::-1]==get_points(rev)
 a=r['targets_xy']
 assert pts[0]==a[0]==r['start']and pts[-1]==a[-1]==r['end']
 arc=[0.]
 for p,q in zip(pts,pts[1:]):
  assert p!=q
  arc.append(arc[-1]+math.dist(p,q))
 assert abs(arc[-1]-r['length_m'])<.00051
 assert len(a)==math.ceil(arc[-1]/2)+1
 for i,point in enumerate(a[:-1]):
  j=bisect.bisect_right(arc,2*i)-1
  t=(2*i-arc[j])/(arc[j+1]-arc[j])
  assert math.dist(point,[x+t*(y-x) for x,y in zip(pts[j],pts[j+1])])<.00071
 print(name,r['length_m'],'m',len(a),'samples')
assert routes['east15']['end']==routes['bridge19']['start']==routes['north_east']['start']
assert routes['bridge16']['start']==lines['2869c']['xy'][0]==lines['2869b']['xy'][-1]
assert routes['bridge16']['end']==lines['228']['xy'][-1]
assert routes['ramp19']['start']==lines['2869b']['xy'][0]==lines['2869a']['xy'][-1]
assert [g['distance_m']for g in d['gaps']]==[.046,.144,9.366]
assert all(not g['enabled']for g in d['gaps'])
assert all(not c['transfer']for c in d['excluded_transfers'])
for i,ids in [(399,{'2869c','1864'}),(503,{'1626','2869b'}),(393,{'2872','6128'}),(302,{'1869'})]:
 s=next(s for s in d['structures']if s['id']==i)
 assert ids<={h['key']for h in s['hits']},s
for area,tests in [('South',[('approach','start','west','start'),('east15','start','east',None)]),('North',[('north_east','end','park_loop',None),('north_west','end','park_loop','start')])]:
 f=root.parent/area/(area+'.json')
 assert f.is_file(), 'Missing adjacent route extract: '+area
 ext=json.loads(f.read_text())
 for r,e,key,key2 in tests:
  if key2:p=ext['routes'][key][key2]
  elif area=='North':p=ext['lines']['4333']['xy'][0]
  else:p=ext['lines']['6524']['xy'][-1]
  assert routes[r][e]==p
 print('Matched both',area,'tie points')
assert len(routes) == 8
assert sum(len(r['targets_xy']) for r in routes.values()) == 1301
assert all(road['overlaps'] for road in d['road_crossings'])
for gap in d['gaps']:
    assert abs(math.dist(*gap['xy']) - gap['distance_m']) < .002
print('PASS',len(lines),'line pieces,',sum(len(r['targets_xy'])for r in routes.values()),'samples')
