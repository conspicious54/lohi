"""Verify the static export against the source geometries, offline."""
import argparse
import csv
import math
import json
import re
from pathlib import Path
import shapely as sh
from shapely.geometry import shape

if not __debug__:
    raise SystemExit('Enable Python assertions.')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('corridor',type=Path)
parser.add_argument('folder',type=Path,default=Path(__file__).resolve().parent,nargs='?')
args=parser.parse_args()
data=json.loads(args.corridor.read_text(encoding='utf8'))['layers']
def by_id(layer):
    return {r['props']['OBJECTID']:shape(r['geometry']) for r in data[layer]}
buildings,walks=by_id('footprints'),by_id('walks')
assert (len(walks),len(buildings))==(67,37)
assert all(g.is_valid for g in [*walks.values(),*buildings.values()])
out=json.loads((args.folder/'Review.json').read_text(encoding='utf8'))
assert out['radius_m']==1
groups=out['groups']
rows=[r for g in groups for r in g['intervals']]
assert len(groups)==8 and len(rows)==15
keys={(r['walk_id'],r['outline_id']) for r in rows}
assert len(keys)==14
assert keys=={(i,j) for i,w in walks.items() for j,b in buildings.items() if w.distance(b)<=1}
assert [(i,j) for i,w in walks.items() for j,b in buildings.items() if w.intersects(b)]==[(791612,2315983)]
contact=walks[791612].intersection(buildings[2315983])
assert contact.geom_type=='Point' and contact.equals(sh.Point(470.607,-31.5))
assert sum(r['point_touch'] for r in rows)==1
for r in rows:
    w=walks[r['walk_id']]
    b=buildings[r['outline_id']]
    seg=sh.LineString(r['interval_xy'])
    assert abs(seg.length-r['length_m'])<.0003
    assert abs(seg.distance(b)-r['axis_offset_m'])<.0002
    assert abs(sh.Point(r['outline_xy']).distance(b.boundary))<.0002
    assert abs(math.dist(r['outline_xy'],r['walk_xy'])-r['axis_offset_m'])<.0002
    for key,q in [('from_m',seg.coords[0]),('station_m',r['walk_xy']),('to_m',seg.coords[-1])]:
        assert w.interpolate(r[key]).distance(sh.Point(q))<.0002
    u,v=r['walk_uv']
    lon,lat=r['walk_lon_lat']
    assert math.dist([.402+(u+v)/math.sqrt(2),205.975+(v-u)/math.sqrt(2)],r['walk_xy'])<.0002
    assert math.dist([(lon+105.0093008)*111320*math.cos(math.radians(39.76018)),(39.76018-lat)*111320],r['walk_xy'])<.001
for g in groups:
    b=buildings[g['outline_id']]
    length=sh.union_all(list(walks.values())).intersection(b.buffer(1,quad_segs=512)).length
    assert abs(length-g['sum_m'])<.001
    if g['building_id']==28964:
        assert g['site']=='B' and g['intervals'][0]['walk_id']==776780
        assert round(g['intervals'][0]['axis_offset_m'],3)==.762
with (args.folder/'Stations.csv').open(encoding='utf8',newline='') as f:
    csvrows=list(csv.DictReader(f))
assert len(csvrows)==len(rows)
for c,r in zip(csvrows,rows):
    for k in ('building_id','walk_id','outline_id','station_m','axis_offset_m','from_m','to_m'):
        assert float(c[k])==r[k]
html=(args.folder/'Sidewalks.html').read_text(encoding='utf8')
assert html.count('<svg ')==9 and html.count('<article id=')==8
assert set(re.findall('href="#(.*?)"',html))==set('ABCDEFGH')|{'top'}
assert '<script' not in html and 'http' not in html.replace('http-equiv','')
print('PASS 2,479 pairs, one point contact, eight buildings, 14 nearby pairs, 15 intervals and nine offline plans.')
