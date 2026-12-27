"""Run after build.py and masks.py. Validates the shipped snapshot, including coordinates and polygons."""
from pathlib import Path
import csv, json, math
from collections import Counter
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,shape
from PIL import Image

def rows(k):
    with open(k+'.csv') as f:return list(csv.DictReader(f))
def source(k):
    return json.loads(Path(k+'.json').read_text())
def run():
    ts,cm,rv=map(rows,['Trees','Commons','Review'])
    assert len(ts)==len({r['site_id'] for r in ts})==14027
    assert cm==[a for a in ts if a['location']=='Commons Park'] and len(cm)==674
    assert rv==[a for a in ts if a['screen']=='review'] and len(rv)==1769
    assert len([r for r in rv if r['location']=='Commons Park'])==382
    assert all(not r['reasons'] for r in rv)
    refs=source('ReviewXY')
    assert len(refs)==len(rv)
    geo={f['properties']['SITE_ID']:f['geometry']['coordinates'] for f in json.load(open('Source/Trees.geojson'))['features']}
    for a,b in zip(rv,refs):
        assert a['site_id']==b['site_id'] and a['species']==b['species']
        assert float(a['x'])==b['x'] and float(a['y'])==b['y']
    maxd=maxuv=0
    for a in ts:
        x,y,u,v=[float(a[k]) for k in ['x','y','u','v']]
        x1,y1=.402+(u+v)/math.sqrt(2),205.975+(v-u)/math.sqrt(2)
        maxuv=max(maxuv,math.hypot(x1-x,y1-y))
        lon,lat=geo[a['site_id']]
        x2,y2=(lon+105.0093008)*111320*math.cos(math.radians(39.76018)),(39.76018-lat)*111320
        maxd=max(maxd,math.hypot(x2-x,y2-y))
    assert maxd<.00071 and maxuv<.00142
    print('Maximum numerical residual from source XY and inverse Commons UV (m)',maxd,maxuv)
    ds=source('DistrictXY')['layers']
    for k,v in ds.items():
        for f in v:
            t,row=f['geom']
            g=shape({'type':t,'coordinates':row})
            assert g.is_valid and not g.is_empty
        print('Valid features',k,len(v))
    patches=source('GroundXY')
    assert len(patches)==202 and sum(r['park']=='Commons'for r in patches)==72
    for r in patches:
        p=Polygon(r['xy'][0],r['xy'][1:])
        assert p.is_valid and abs(p.area-r['area_m2'])<.006
    # Rebuild exclusions from archived district data and check every review point.
    def geometries(k):
        for f in ds[k]:
            t,row=f['geom']
            yield f['props'],shape({'type':t,'coordinates':row})
    points=sh.points([(a['x'],a['y']) for a in refs])
    def check(region,inside):
        sh.prepare(region)
        assert np.all(sh.covers(region,points)==inside)
    check(sh.union_all([g for p,g in geometries('Parks')]).buffer(.002),True)
    check(sh.union_all([g for p,g in geometries('Water')]).buffer(2.998),False)
    check(sh.union_all([g.buffer(.1524*(p['WIDTH_FT'] or 12)) for p,g in geometries('Trails')]).buffer(1.998),False)
    check(sh.union_all([g.buffer(dict(LOCAL=5,COLLECTOR=7,ARTERIAL=10).get(p['VOLCLASS'],7)-.002) for p,g in geometries('Streets')]),False)
    spatial=sh.STRtree(sh.points([(float(a['x']),float(a['y']))for a in ts]))
    near=spatial.query(points,predicate='dwithin',distance=1.998)
    assert near.shape[1]==len(rv)
    print('Review points passed XY exclusion tests',len(rv))
    for k,g in source('Masks/Grids').items():
        data=np.asarray(Image.open('Masks/'+k+'.png'))
        assert data.shape==(4096,4096,3)
        assert [int(np.count_nonzero(c))for c in np.moveaxis(data,2,0)]==g['nonzero_texels']
        print(k,g['nonzero_texels'])
    bridge=source('Bridge15')
    assert bridge['city_bridge']['objectid']==399 and len(bridge['samples'])==106
    assert [h['objectid']for h in bridge['intersections']]==[2869,1864]
    for label in ['Pine, Ponderosa','Cottonwood','Oak, Bur','Honey Locust']:
        targets=[r for r in rv if r['location']=='Commons Park' and r['species']==label]
        def count(r):
            return sum(math.hypot(float(r['x'])-float(t['x']),float(r['y'])-float(t['y']))<=30 for t in targets)
        site=max(targets,key=count)
        print('Commons 30 m cluster',label,site['site_id'],count(site))
    print('PASS')
if __name__=='__main__':run()
