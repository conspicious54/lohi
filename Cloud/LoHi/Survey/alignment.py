"""Measure the LoHi 15th Street profile against the Denver and USGS overlays."""
import json
from pathlib import Path
import shapely as sh
from shapely.geometry import shape
from build import uv,Q

def make():
    a,b,c=-146.85,296.,401.
    # Check the recovered source constants when shipped together.
    profile=Path('../Bridge/Source/profile.mjs')
    if profile.is_file():
        assert "axis=-146.85,half=9.265,start=296,end=401" in profile.read_text()
    src=json.load(open('DistrictXY.json'))['layers']
    def get(layer):
        for f in src[layer]:
            t,row=f['geom']
            g=shape({'type':t,'coordinates':row})
            yield f['props'],sh.transform(g,uv,interleaved=False)
    road=[(p['OBJECTID'],g) for p,g in get('Streets') if p['FULLNAME']=='15TH ST' and g.intersects(sh.box(a-5,b,a+5,c))]
    center=sh.union_all([g for _,g in road])
    axis=sh.LineString([(a,b),(a,c)])
    def rnd(v):return round(float(v),3)
    props,footprint=next((p,g)for p,g in get('Bridges') if p['STRUCTURE_NUM']=='D-02-PR-070A')
    cut=axis.intersection(footprint)
    assert cut.geom_type=='LineString' and not cut.is_empty
    real=dict(objectid=props['OBJECTID'],structure=props['STRUCTURE_NUM'],built=props['YEARBUILT'],
              length_m=rnd(props['LENGTH_FT']*.3048),width_m=rnd(props['WIDTH_FT']*.3048),
              v_start=rnd(cut.bounds[1]),v_end=rnd(cut.bounds[3]),west_extension=rnd(cut.bounds[1]-b),
              east_extension=rnd(c-cut.bounds[3]))
    samples=[]
    for v in range(int(b),int(c)+1):
        p=sh.LineString([(a-5,v),(a+5,v)]).intersection(center)
        assert p.geom_type=='Point' and not p.is_empty
        samples.append(dict(v=v,city_u=rnd(p.x),offset_u=rnd(p.x-a)))
    def P(u,v):return [rnd(.402+Q*(u+v)),rnd(205.975+Q*(v-u))]
    water=[]
    for p,g in get('Water'):
        hit=axis.intersection(g)
        if not hit.is_empty:
            water.append(dict(objectid=p['OBJECTID'],v_start=rnd(hit.bounds[1]),v_end=rnd(hit.bounds[3])))
    paths=[]
    for p,g in get('Trails'):
        hit=axis.intersection(g)
        if not hit.is_empty:
            assert hit.geom_type=='Point'
            paths.append(dict(objectid=p['OBJECTID'],location=p['LOCATION'],v=rnd(hit.y),xy=P(a,hit.y),width_ft=p['WIDTH_FT']))
    paths.sort(key=lambda f:f['v'])
    assert len(paths)==2 and len(water)==1
    out=dict(city_bridge=real,frame='Commons UV metres',axis_u=a,deck_v=[b,c],half_width=9.265,deck_xy=[P(a-9.265,b),P(a+9.265,b),P(a+9.265,c),P(a-9.265,c)],center_xy=[P(a,b),P(a,c)],
        street_objectids=sorted(i for i,_ in road),min_offset_u=min(s['offset_u']for s in samples),max_offset_u=max(s['offset_u']for s in samples),
        intersections=paths,water=water,center_bent_v=rnd(333-.257*a-25),samples=samples)
    Path('Bridge15.json').write_text(json.dumps(out,indent=2))
    return out
if __name__=='__main__':print({k:v for k,v in make().items() if k!='samples'})
