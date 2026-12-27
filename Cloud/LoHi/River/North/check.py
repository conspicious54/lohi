import json,math,xml.etree.ElementTree as ET
from pathlib import Path
g=json.loads(Path('North.json').read_text())
for name,r in g['routes'].items():
 pts=[]
 for key in r['sequence']:
  a=g['lines'][key.lstrip('-')]
  line=a['xy'][::-1] if key.startswith('-') else a['xy']
  if pts: assert pts[-1]==line[0]
  pts+=line[bool(pts):]
 assert abs(sum(math.dist(p,q)for p,q in zip(pts,pts[1:]))-r['length_m'])<.0011
 assert pts[0]==r['targets_xy'][0] and pts[-1]==r['targets_xy'][-1]
 assert all(math.dist(p,q)<=2.002 for p,q in zip(r['targets_xy'],r['targets_xy'][1:]))
assert all(not gap['enabled'] for gap in g['rockmont_review'])
assert g['excluded_junction_xy'] not in g['transfer_points']
assert all(g['excluded_junction_xy'] not in (l['xy'][0],l['xy'][-1])for l in g['lines'].values())
ET.parse('North.svg')
print('PASS',len(g['lines']),'segments, six routes,',sum(len(r['targets_xy'])for r in g['routes'].values()),'targets, SVG parsed')
