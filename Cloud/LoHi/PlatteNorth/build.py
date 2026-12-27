"""Check the existing Platte edge and compile the additional north block."""
import argparse
import json
import math
from itertools import combinations
from pathlib import Path

import shapely as sh
from shapely.geometry import shape

ROOT=Path(__file__).resolve().parent
JOIN=(444.531,-28.536)
FRAME=sh.box(316,-455,968,360)
def read(path):
    return json.loads(path.read_text(encoding='utf8'))
def layer(data,k):
    return {r['props']['OBJECTID']:(r['props'],shape(r['geometry'])) for r in data['layers'][k]}
def uv(x,y):
    return ((x-y+205.573)/math.sqrt(2),(x+y-206.377)/math.sqrt(2))
def points(r):
    return [[round(v,5) for v in uv(x,y)] for x,y in list(r.coords)[:-1]]
def cap(g):
    faces=sh.constrained_delaunay_triangles(g)
    assert sh.union_all(faces.geoms).symmetric_difference(g).area<1e-5
    return [points(sh.orient_polygons(f).exterior) for f in faces.geoms]
def surfaces(g):
    return [t for p in sh.get_parts(g.intersection(FRAME)) if p.geom_type=='Polygon' for t in cap(p)]
def write(dest,data):
    with dest.open('x',encoding='utf8') as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write('\n')
def compile_block(base,data):
    original=layer(base,'footprints')
    old={p['BUILDING_I'] for p,g in original.values()}
    occupied=sh.union_all([g for p,g in original.values()])
    previous=sh.line_merge(sh.union_all([g for p,g in layer(base,'streets').values()]))
    assert JOIN in (previous.coords[0],previous.coords[-1])
    assert data['axes']==base['coordinates']=='district XY metres, east and south'
    assert data['origin']==[-105.0093008,39.76018]
    roads=layer(data,'roads')
    footprints=layer(data,'buildings')
    bridges=layer(data,'bridges')
    water=sh.union_all([g for p,g in layer(data,'water').values()])
    trails=sh.union_all([g for p,g in layer(data,'trails').values()])
    assert len(footprints)==len(data['layers']['buildings'])==24
    assert len(original)==37 and len(old)==30 and not set(footprints).intersection(original)
    assert len(roads)==11 and len(bridges)==5
    assert {v for rows in data['routes'].values() for v in rows}==set(roads)
    directions={}
    for name,ids in data['routes'].items():
        g=sh.line_merge(sh.union_all([roads[k][1] for k in ids]))
        assert g.geom_type=='LineString' and g.is_simple
        if name=='19th' or name.startswith('20th'):
            g=sh.reverse(g)
        directions[name]=g
    rock=directions['Rockmont']
    assert rock.coords[0]==directions['19th'].coords[0]==JOIN
    assert directions['19th'].coords[-1]==directions['Little Raven'].coords[0]
    assert abs(rock.length-433.281)<.001
    under=bridges[360][1]
    spans={}
    for name,k in [('19th',394),('20th eastbound',148),('20th westbound',247)]:
        segment=directions[name]
        bridge=bridges[k][1]
        overlap=segment.intersection(bridge)
        assert overlap.length>70
        if name.startswith('20th'):
            assert under.contains(sh.Point(segment.coords[0]))
        spans[str(k)]=dict(street=name,axis_in_outline_m=round(overlap.length,3),
            inventory_length_m=round(bridges[k][0]['LENGTH_FT']*.3048,3))
    align=sh.union_all(list(directions.values()))
    assert all(g.intersection(h).area<.000001 for (_,g),(_,h) in combinations(footprints.values(),2))
    model=[]
    for oid,(p,g) in footprints.items():
        assert p['BUILDING_I'] not in old and g.intersection(occupied).area<.000001
        assert g.is_valid and g.geom_type=='Polygon' and p['BLDG_HEIGH']>0
        assert g.distance(align)<=110
        g=sh.orient_polygons(g)
        a=g.representative_point()
        model.append(dict(oid=oid,building=p['BUILDING_I'],height_m=round(p['BLDG_HEIGH']*.3048,4),
            area_m2=round(g.area,5),point_xy=[round(v,3) for v in a.coords[0]],
            axis_distance_m=round(g.distance(align),3),rings=[points(r) for r in (g.exterior,*g.interiors)],roof=cap(g)))
    assert len({m['building'] for m in model})==24
    summary=dict(buildings=len(model),openings=sum(len(m['rings'])-1 for m in model),
        outline_area_m2=round(sum(m['area_m2'] for m in model),2),
        max_height_m=max(m['height_m'] for m in model),base_overlap_m2=0,
        point_xy=list(JOIN),point_uv=[round(v,4) for v in uv(*JOIN)],
        axis_m={k:round(g.length,3) for k,g in directions.items()},spans=spans,
        rockmont_in_structure_360_m=round(rock.intersection(under).length,3),
        review='Separate Rockmont from 20th at bridge 360. No inferred lane transfers, heights or clearances for roads.')
    # The bands are for the inspection image only. Do not export them as roads.
    kit=dict(model=model,water=surfaces(water),roads=surfaces(align.buffer(4,quad_segs=3)),
        paths=surfaces(trails.buffer(.85,quad_segs=3)),context=surfaces(occupied),
        decks=surfaces(sh.union_all([bridges[k][1] for k in [148,247,360,394]])))
    return summary,kit

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions for geometry checks.')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base',type=Path,help='Platte/Corridor.json')
    parser.add_argument('out',type=Path,help='New review directory')
    parser.add_argument('--snapshot',type=Path,default=ROOT/'Snapshot.json')
    args=parser.parse_args()
    base=read(args.base)
    data=read(args.snapshot)
    report,kit=compile_block(base,data)
    args.out.mkdir(parents=True,exist_ok=True)
    write(args.out/'Checks.json',report)
    write(args.out/'Kit.json',kit)
    print(json.dumps(report))
