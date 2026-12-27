"""Compile horizontal cut lines and provisional terrain, excluding ground paths."""
import argparse
import json
import math
import random
from pathlib import Path

import shapely as sh
from shapely.geometry import shape, mapping
from extract import LEFT, RIGHT, project

ROOT=Path(__file__).resolve().parent
RANGE=8.0
BRIDGE_PATHS=(1626,2872)
def read(path):
    return json.loads(path.read_text(encoding='utf8'))
def xy(u,v):
    return [.402+(u+v)/math.sqrt(2),205.975+(v-u)/math.sqrt(2)]
def line(a,b):
    return sh.LineString([a,b])
def cut(row,n):
    return row[n+1]+(1 if n else -1)*row[n+3]
def boundary(a,b,n):
    return sh.Polygon([(a[0],a[n+1]),(b[0],b[n+1]),(b[0],cut(b,n)),(a[0],cut(a,n))])
def derive(ref,central):
    assert ref['u_limits']==[LEFT,RIGHT] and ref['water_id']==7153282
    wet=shape(ref['water'])
    land={r['id']:shape(r['geom']) for r in ref['land']}
    trails={r['id']:(shape(r['geom']),r['width_ft']*.3048) for r in ref['trails']}
    bridges={r['id']:project(sh.Polygon(r['outline'])) for r in central['structures'] if r['id'] in (399,503,393)}
    assert len(bridges)==3 and len(trails)==13 and len(land)==2
    assert set(trails)=={122,125,126,419,424,426,1626,2868,2869,2870,2871,2872,6127}
    # Check both cut planes and the interior pedestrian bridge against Central.json.
    for k,u in [(399,LEFT),(503,0),(393,RIGHT)]:
        assert bridges[k].intersection(line((u,40),(u,410))).length>55
    for key,r in central['lines'].items():
        if r['id'] not in trails:
            continue
        q,width=trails[r['id']]
        assert abs(width-r['width_m'])<.0001
        p=project(sh.LineString(r['xy'])).intersection(sh.box(LEFT,145,RIGHT,385))
        if not p.is_empty:
            assert p.difference(q.buffer(.003)).length<.001,key
    # Only bridge walks are above the banks. Leave a further 25 cm around ground paths.
    keep=sh.union_all([g.buffer(width/2+.25) for k,(g,width) in trails.items() if k not in BRIDGE_PATHS])
    decks=sh.union_all(list(bridges.values()))
    no_stone=decks.buffer(1.5)
    # Preserve every original bend, including the two clipped endpoints.
    bends=sorted({u for u,v in wet.exterior.coords})
    grid=[bends[0]]
    for a,b in zip(bends,bends[1:]):
        n=math.ceil((b-a)/.9)
        grid.extend(a+(b-a)*i/n for i in range(1,n))
        grid.append(b)
    sections=[]
    for u in grid:
        g=wet.intersection(line((u,120),(u,400)))
        assert g.geom_type=='LineString' and g.length>20
        sections.append([u,g.bounds[1],g.bounds[3],RANGE,RANGE])
    for a,b in zip(sections,sections[1:]):
        for n in (0,1):
            # Maximum available bank span for this whole interval. The outer edge
            # cannot extend onto a ground path even between stations.
            zone=sh.Polygon([(a[0],a[n+1]),(b[0],b[n+1]),
                (b[0],b[n+1]+(1 if n else -1)*RANGE),(a[0],a[n+1]+(1 if n else -1)*RANGE)])
            overlap=zone.intersection(keep)
            if overlap.is_empty:
                continue
            edge=line((a[0],a[n+1]),(b[0],b[n+1]))
            width=max(0,edge.distance(overlap)-.012)
            for row in (a,b):
                row[3+n]=min(width,row[n+3])
    for seq in (sections,sections[::-1]):
        for a,b in zip(seq,seq[1:]):
            for i in (3,4):
                b[i]=min(b[i],a[i]+abs(a[0]-b[0])*.7)
                if b[i]<.06:
                    b[i]=0
    banks=[]
    for n in (0,1):
        pieces=[boundary(a,b,n) for a,b in zip(sections,sections[1:]) if max(a[3+n],b[3+n])>0]
        bank=sh.union_all(pieces)
        assert bank.is_valid and bank.intersection(wet).area<1e-6
        assert bank.intersection(keep).area<1e-6
        banks.append(bank)
    assert abs(sum((b[0]-a[0])*(b[2]+a[2]-b[1]-a[1])/2 for a,b in zip(sections,sections[1:]))-wet.area)<1e-5
    randoms=random.Random(1626)
    stones=[]
    # Bound each hypothetical stone with an enclosing circle. Preserve both map
    # limits, site polygons, bridge buffers and the modeled terrain margins.
    for lid,habitat in land.items():
        zone=habitat.intersection(sh.union_all(banks)).difference(no_stone)
        sh.prepare(zone)
        for row,following in zip(sections,sections[1:]):
            for n in (0,1):
                if row[n+3]<1:
                    continue
                for j in range(11):
                    t=randoms.random()
                    u=row[0]+t*(following[0]-row[0])
                    shore=row[n+1]+t*(following[n+1]-row[n+1])
                    r=randoms.uniform(.14,.53)
                    d=.38+4.9*randoms.random()**1.7
                    v=shore+(1 if n else -1)*d
                    if d+r>row[n+3] or not zone.contains(sh.Point(u,v).buffer(r+.01)):
                        continue
                    if any(math.hypot(x-u,y-v)<r+q+.025 for x,y,q,*rest in stones if abs(x-u)<1.2):
                        continue
                    stones.append([u,v,r,d,lid])
    assert len(stones)>100
    report=dict(frame='Commons U,V in metres. Blender (U,-V,Z). Relative Z 0 at the water surface.',
        water_id=ref['water_id'],projected_water_m2=round(wet.area,3),sections=len(sections),
        u_span_m=round(RIGHT-LEFT,3),width_range_m=[round(f(r[2]-r[1] for r in sections),3) for f in (min,max)],
        bank_area_m2=[round(b.area,3) for b in banks],stones_by_land_id={str(k):sum(s[4]==k for s in stones) for k in land},
        bridge_review=[399,503,393],axis_water_overlap_m={str(k):round(g.intersection(wet).length,3) for k,(g,_) in trails.items() if g.intersects(wet)},
        handoff=[dict(u=row[0],v=row[1:3],district_xy=[xy(row[0],v) for v in row[1:3]],span_v_m=row[3:5]) for row in (sections[0],sections[-1])])
    return dict(sections=sections,stones=stones),report,(wet,banks,bridges,trails)
if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Use Python assertions.')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('central',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    kit,report,_=derive(read(ROOT/'Reference.json'),read(args.central))
    args.out.mkdir(exist_ok=True,parents=True)
    for name,data in [('Kit.json',kit),('Checks.json',report)]:
        with (args.out/name).open('x',encoding='utf8') as file:
            json.dump(data,file,indent=2 if name=='Checks.json' else None,allow_nan=False)
            file.write('\n')
    print(json.dumps(report))
