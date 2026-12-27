"""Extract only the mapped geometry needed to reproduce this reach."""
import argparse
import json
import math
from pathlib import Path

import shapely as sh
from shapely.geometry import mapping, shape

LEFT,RIGHT=-146.85,438.35
def project(g):
    def uv(x,y):
        return (x-y+205.573)/math.sqrt(2),(x+y-206.377)/math.sqrt(2)
    return sh.transform(g,uv,interleaved=False)
def records(src,key):
    for row in src['layers'][key]:
        yield row['props'],project(shape(dict(zip(('type','coordinates'),row['geom']))))
def extract(src):
    assert src['axes']==['east','south'] and src['units']=='m'
    assert src['origin']==[-105.0093008,39.76018]
    river=next(g for p,g in records(src,'Water') if p['OBJECTID']==7153282)
    wet=river.intersection(sh.box(LEFT,140,RIGHT,395))
    assert wet.geom_type=='Polygon' and not wet.interiors
    out=dict(frame='Commons U,V metres',water_id=7153282,u_limits=[LEFT,RIGHT],
        water=mapping(wet),land=[],trails=[])
    for p,g in records(src,'Land'):
        if p['OBJECTID'] in (1225,1226):
            assert p['BANKMATERIAL']=='Boulders, Riprap'
            out['land'].append(dict(id=p['OBJECTID'],material=p['BANKMATERIAL'],geom=mapping(g)))
    for p,g in records(src,'Trails'):
        if g.distance(wet)<11:
            assert p['WIDTH_FT']>0
            q=g.intersection(sh.box(LEFT-15,140,RIGHT+15,395))
            out['trails'].append(dict(id=p['OBJECTID'],width_ft=p['WIDTH_FT'],geom=mapping(q)))
    return out
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('district',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    with args.out.open('x',encoding='utf8') as f:
        json.dump(extract(json.loads(args.district.read_text())),f,separators=(',',':'),allow_nan=False)
