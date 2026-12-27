"""Compile Denver's Platte Street records to solid mesh rings and precise alignment tests."""
import json,math,sys
from pathlib import Path
import shapely as sh
from shapely.geometry import shape,Point,Polygon
from shapely.ops import triangulate
from itertools import combinations

D=json.loads(Path('Corridor.json').read_text())['layers']
def records(k):
    return [(i['props'],shape(i['geometry'])) for i in D[k]]
def uv(x,y):return (x-y+205.573)*math.sqrt(.5),(x+y-206.377)*math.sqrt(.5)
def project(g):return sh.transform(g,uv,interleaved=False)
def loops(g):
    return [[[round(x,4),round(y,4)] for x,y in r.coords[:-1]] for r in [g.exterior,*g.interiors]]
walks=records('walks')
roads=records('streets')
buildings=records('footprints')
street=sh.line_merge(sh.union_all([g for p,g in roads]))
assert len(roads)==4 and street.geom_type=='LineString' and street.is_simple
assert street.length>910 and street.length<925
assert len(walks)==67 and len(buildings)==37
assert all(g.is_valid and g.geom_type=='Polygon' and p['BLDG_HEIGH']>0 for p,g in buildings)
assert len(set(p['OBJECTID']for p,g in buildings))==len(buildings)
assert all(a.intersection(b).area<.01 for (_,a),(_,b) in combinations(buildings,2))
historic,landmark=records('historic')[0]
assert historic['AKA_NAME']=='REI' and historic['YEAR_BUILT']=='1901'
addr,parcel=records('rei')[0]
assert addr['SITUS_ADDRESS_LINE1']=='1416 PLATTE ST'
[(hero,rei)]=[(p,g) for p,g in buildings if g.contains(landmark)]
assert hero['BUILDING_I']==28964 and rei.intersection(parcel).area/rei.area>.97
outlines=sh.union_all([g for p,g in buildings])
walk=sh.union_all([g for p,g in walks])
assert street.distance(outlines)>9 and walk.intersection(outlines).length==0
contacts=[(p["OBJECTID"],f["BUILDING_I"]) for p,g in walks for f,h in buildings if g.intersects(h)]
assert contacts==[(791612,41460)]
model=[]
for p,g in buildings:
    h=p['BLDG_HEIGH']*.3048
    footprint=sh.orient_polygons(project(g))
    cap=sh.constrained_delaunay_triangles(footprint)
    assert abs(cap.area-footprint.area)<1e-5
    assert sh.union_all(cap.geoms).symmetric_difference(footprint).area<1e-5
    model.append(dict(oid=p['OBJECTID'],building=p['BUILDING_I'],h=round(h,4),area=round(g.area,2),
        rings=loops(footprint),roof=[loops(sh.orient_polygons(t))[0] for t in cap.geoms]))
def pts(g):return [[round(x,4),round(y,4)] for x,y in project(g).coords]
assert all(g.geom_type=='LineString' for p,g in walks)
kit=dict(buildings=model,walks=[pts(g) for p,g in walks],street=pts(street),parcel=loops(project(parcel)),landmark=uv(landmark.x,landmark.y))
report=dict(streetM=round(street.length,3),outlineRecords=len(buildings),buildingIds=len(set(p['BUILDING_I']for p,g in buildings)),
    sidewalkLines=len(walks),walkAxisTouches=contacts,holes=sum(len(g.interiors) for p,g in buildings),
    minStreetAxisToBuildingM=round(street.distance(outlines),4),minWalkAxisToBuildingM=round(walk.distance(outlines),4),
    REI=dict(cityId=hero['BUILDING_I'],landmark=historic['LDMK_NUM'],cityHeightFt=hero['BLDG_HEIGH'],areaM2=round(rei.area,2),
             parcelOverlapM2=round(rei.intersection(parcel).area,2),recordInside=bool(rei.contains(landmark)),
             closestWalkAxisM=round(rei.distance(walk),3)),
    limits="Plan only. Verify live terrain, stairs, sidewalk widths, entrances and traffic sightlines in Unreal.")
# Render-only cartographic bands. Unioning first avoids cracks on curves.
def band(g,w):
    area=project(g).buffer(w,quad_segs=4).simplify(.008)
    return [loops(sh.orient_polygons(f))[0] for f in sh.constrained_delaunay_triangles(area).geoms]
kit['roadfill']=band(street,6)
kit['walkfill']=band(walk,.55)
Path('work').mkdir(exist_ok=True)
Path('work/kit.json').write_text(json.dumps(kit,separators=(',',':')))
Path('Checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
if Path('view.in').exists():
    del kit['roadfill'],kit['walkfill']
    for m in model:del m['roof']
    Path('Street.html').write_text(Path('view.in').read_text().replace('__KIT__',json.dumps(kit,separators=(',',':'))))
