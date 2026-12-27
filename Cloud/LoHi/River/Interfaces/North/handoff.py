"""Read-only transfer checks on surveyed lines and serialized Commons and Cuernavaca surfaces."""
import argparse
import csv
import json
from math import cos, radians, sqrt, dist
from pathlib import Path
import struct

import numpy as np
from PIL import Image
import shapely as sh
from shapely import LineString, Point
from shapely.ops import substring


def xy(u,v):
    return .402+(u+v)/sqrt(2), 205.975+(v-u)/sqrt(2)


def commons(path):
    data=path.read_bytes()
    magic,version,n,size,kind=struct.unpack_from('<4s4I',data)
    assert (magic,version,n,kind)==(b'glTF',2,len(data),0x4e4f534a)
    meta=json.loads(data[20:20+size])
    def array(key):
        a=meta['accessors'][key]
        b=meta['bufferViews'][a['bufferView']]
        cols={'VEC3':3,'SCALAR':1}[a['type']]
        dtype=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']])
        offset=28+size+b.get('byteOffset',0)+a.get('byteOffset',0)
        assert b.get('byteStride',cols*dtype.itemsize)==cols*dtype.itemsize
        return np.frombuffer(data,dtype,count=a['count']*cols,offset=offset).reshape(-1,cols)
    faces=[]
    for node in meta['nodes']:
        if node['name'] not in ('Paved walks','Natural surface 229'):continue
        assert not {'rotation','translation','scale','matrix'}&node.keys()
        for part in meta['meshes'][node['mesh']]['primitives']:
            u,z,v=array(part['attributes']['POSITION']).astype(float).T
            assert np.max(np.abs(z-.042))<1e-6
            positions=np.stack(xy(u+220,v+335),axis=1)
            faces.append(positions[array(part['indices']).reshape(-1,3)])
    return coverage(np.concatenate(faces))


def coverage(faces):
    polys=sh.polygons(faces)
    plan=sh.union_all(polys)
    assert plan.is_valid and abs(plan.area-sh.area(polys).sum())<.001
    return plan


def team_c(path):
    raw=path.read_bytes()
    n,v,k=struct.unpack_from('<III',raw)
    assert n==1 and len(raw)==12+v*35+k*4 and k%3==0
    p=np.ndarray((v,3),dtype='<f4',buffer=raw,offset=12,strides=(35,4)).astype(float)/100
    f=np.frombuffer(raw,'<u4',offset=12+v*35).reshape(-1,3)
    tris=p[f]
    edges=tris[:,1:]-tris[:,:1]
    assert np.isfinite(tris).all() and (np.linalg.det(edges[:,:,:2])<0).all()
    gradient=np.linalg.solve(edges[:,:,:2],edges[:,:,2:]).squeeze(2)
    areas=sh.polygons(tris[:,:,:2])
    index=sh.STRtree(areas)
    def sample(pts):
        points=sh.points(pts)
        ids=index.nearest(points)
        snap=sh.get_coordinates(sh.get_point(sh.shortest_line(points,areas[ids]),1))
        heights=tris[ids,0,2]+((snap-tris[ids,0,:2])*gradient[ids]).sum(1)
        heights[np.linalg.norm(snap-pts,axis=1)>.001]=np.nan
        return heights+1570
    def grade(line):
        # Only faces actually traversed. Resolve the derivative in each chord's own frame.
        slopes=[]
        coords=np.array(line.coords)
        for a,b in zip(coords,coords[1:]):
            link=LineString([a,b])
            ids=index.query(link,predicate='intersects')
            ids=ids[sh.length(sh.intersection(areas[ids],link))>1e-6]
            tangent=(b-a)/link.length
            slopes.extend(gradient[ids]@np.column_stack([tangent,tangent[::-1]*[-1,1]]))
        return np.round(np.max(np.abs(slopes),axis=0)*100,3).tolist()
    return coverage(tris[:,:,:2]),sample,grade,len(tris)


def tile(source):
    with Image.open(source) as im:
        sx,sy=im.tag_v2[33550][:2]
        lon,lat=im.tag_v2[33922][3:5]
        assert im.mode=='F' and im.size==(675,437)
        assert np.allclose((lon,lat-im.height*sy,lon+im.width*sx,lat),
                           (-105.00365,39.7600,-104.98790,39.76785),rtol=0,atol=1e-8)
        img=np.asarray(im,dtype=float)
    def height(pts):
        # Bilinear interpolation at GeoTIFF cell centers, only within tile support.
        lonlat=np.array([-105.0093008,39.76018])+pts/[111320*cos(radians(39.76018)),-111320]
        q=(lonlat-[lon,lat])/[sx,-sy]-.5
        i,j=np.floor(q).astype(int).T
        assert min(i)>=0 and max(i)<674 and min(j)>=0 and max(j)<436
        a,b=(q-np.floor(q)).T
        return (1-a)*((1-b)*img[j,i]+b*img[j+1,i])+a*((1-b)*img[j,i+1]+b*img[j+1,i+1])
    return height


def read(path):
    return json.loads(path.read_text())


def analyze(river,glb,hall,dem,ground,district=None):
    A=read(river/'Central'/'Central.json')
    N=read(river/'North'/'North.json')
    G=read(river/'Ramp19'/'game19.json')
    lines={**A['lines'],**N['lines']}
    line={k:LineString(r['xy']) for k,r in lines.items()}
    width={k:r['width_m'] for k,r in lines.items()}
    built=commons(glb)
    paved,z,grade,count=team_c(hall)
    assert len(sh.get_parts(paved))==9 and built.disjoint(paved)
    earth=tile(dem)
    with ground.open(encoding='utf8') as file:rows=list(csv.DictReader(file))
    all_walks=built.union(paved)
    focus=['424','2871','4329','4330','4333','2869a','4334','4417','4419','6127','6128','2872']
    if district:
        records=read(district)
        assert records['axes']==['east','south'] and records['units']=='m'
        trails={f['props']['OBJECTID']:f for f in records['layers']['Trails']}
        for key in focus:
            row=trails[lines[key]['id']]
            assert row['geom'][0]=='LineString'
            original=LineString(row['geom'][1])
            assert original.buffer(.002).covers(line[key]),key
            assert abs(row['props']['WIDTH_FT']*.3048-width[key])<1e-5,key
    totals={}
    for key in focus:
        g=line[key]
        totals[key]=dict(lengthM=round(g.length,4),widthM=width[key],
                         commonsCoveredM=round(g.intersection(built).length,4),
                         cuernavacaCoveredM=round(g.intersection(paved).length,4),
                         unmodeledM=round(g.difference(all_walks).length,4))
    assert abs(totals['4417']['cuernavacaCoveredM']-line['4417'].length)<.002
    def probe(before,after,route):
        a,b=line[before],line[after]
        p=Point(b.coords[0])
        assert p.distance(Point(a.coords[-1]))<1e-6
        # A hypothetical flat-ended approach at the recorded width is a stress test.
        approach=a.buffer(width[before]/2,cap_style='flat',join_style='mitre')
        disk=p.buffer(min(width[before],width[after])/2,quad_segs=64)
        # Cutting at the first centerline hit neglects shoulders at oblique joins.
        covered=a.intersection(paved).length
        short=substring(a,0,max(0,a.length-covered))
        trimmed=short.buffer(width[before]/2,cap_style='flat',join_style='mitre')
        missed=approach.difference(trimmed.union(paved)).intersection(p.buffer(6))
        along=substring(b,0,10)
        cross=[]
        for t in (.1,1.,2.,5.,10.):
            pt=np.array(b.interpolate(t).coords[0])
            d=np.array(b.interpolate(t+.01).coords[0])-np.array(b.interpolate(t-.01).coords[0])
            r=d[::-1]*[-1,1]*5/np.linalg.norm(d)
            section=LineString([pt-r,pt+r]).intersection(paved)
            cross.append(max(seg.length for seg in sh.get_parts(section) if seg.distance(Point(pt))<1e-7))
        pts=np.array([p.coords[0],b.interpolate(10).coords[0]])
        heights=z(pts)
        assert np.isfinite(heights).all()
        candidates=[r for r in rows if r['key']=='central_north_'+route]
        def distance(row):return dist((float(row['east_m']),float(row['south_m'])),p.coords[0])
        row=min(candidates,key=distance)
        slope=grade(along)
        return dict(fromTrail=before,toTrail=after,widthM=[width[before],width[after]],
                    centerlineGapM=0,teamCEdgeDistanceM=round(p.distance(paved.boundary),5),
                    centerOffPavementM=round(p.distance(paved),6),
                    proposedStripOverlapM2=round(approach.intersection(paved).area,4),
                    areaMissedByAxisTrimM2=round(missed.area,4),
                    joinDiskUncoveredM2=round(disk.difference(approach.union(paved)).area,4),
                    next10mSectionWidthsM=np.round(cross,3).tolist(),
                    peakAlongAndAcrossPct=slope,
                    first10mAverageGradePct=round((heights[1]-heights[0])*10,3),
                    teamCPavementM=round(float(heights[0]),3),
                    teamCTileGroundM=round(float(earth(pts)[0]),3),
                    groundReviewM=float(row['ground_m']),groundSampleDistanceM=round(distance(row),3),
                    groundReviewZone=row['review_zone'])
    seams={k:probe(a,b,lane) for k,a,b,lane in [
        ('east','4330','4333','east'),('westStart','4334','4417','west'),
        ('westNominal','4417','4419','west')]}
    def off(a,b):return round(dist(a,b),4)
    deck=line['2872'].coords[0]
    ramp=line['6127'].coords[0]
    assert deck==line['424'].coords[-1]==line['2871'].coords[0]
    assert ramp==line['2869a'].coords[-1]
    assert line['2869a'].coords[0]!=line['4334'].coords[0]
    clip=next(r['uv'][-1] for r in read(river/'Commons'/'Routes.json')['paths'] if r['id']==424)
    tip=Point(xy(*clip))
    assert clip[0]==420 and tip.distance(built.boundary)<.001
    g=line['424']
    stub=substring(g,g.intersection(built).length,g.length)
    assert tip.distance(Point(stub.coords[0]))<.001
    attempt=stub.buffer(width['424']/2,cap_style='flat',join_style='mitre')
    target=g.buffer(width['424']/2,cap_style='flat',join_style='mitre')
    wedge=target.difference(attempt.union(built)).intersection(tip.buffer(4))
    west=line['4334']
    short=substring(west,0,west.length-west.intersection(paved).length)
    approach=west.buffer(width['4334']/2,cap_style='flat',join_style='mitre')
    clipped=short.buffer(width['4334']/2,cap_style='flat',join_style='mitre')
    missing_west=approach.difference(clipped.union(paved))
    east=['424','2871','4329','4330']
    west=['2869a','4334']
    def missing(keys):return round(sum(line[k].difference(all_walks).length for k in keys),3)
    hold=sh.Polygon(next(r['outline'] for r in N['structures'] if r['id']==422))
    assert paved.disjoint(hold) and line['4419'].intersects(hold)
    assert built.disjoint(line['2872']) and paved.disjoint(line['2872'])
    report=dict(teamCTriangles=count,commonsDisplayZ=.042,teamCOffsetM=1570,
                districtLinesChecked=len(focus) if district else 0,
                outfall422OverlapWithSurvey4419M=round(line['4419'].intersection(hold).length,3),
                navigationApproved=False,coveredAxis=totals,seams=seams,
                commonsFlatCapOverlayM2=round(attempt.intersection(built).area,4),
                commonsFlatCapWedgeM2=round(wedge.area,4),
                eastMissingFromCommonsM=missing(east),eastMissingFrom19M=missing(east[1:]),
                westMissingFrom19MExcludingGap=missing(west),
                westSurveyBreakM=off(line['2869a'].coords[0],line['4334'].coords[0]),
                rampToDeckBreakM=off(line['6127'].coords[-1],line['6128'].coords[-1]),
                gameToCityRampAndEastOffsetsM=[off(xy(*G['bike_anchors_uv'][0]),ramp),
                                               off(xy(*G['bike_anchors_uv'][-1]),deck)])
    return report,dict(commons=built,teamC=paved,lines=line,csv=rows,z=z,terrain=earth,
                       bridges=A['structures']+N['structures'],
                       details=[(tip,built,attempt,wedge),
                                (Point(line['4334'].coords[-1]),paved,clipped,missing_west)])


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('river','commons_glb','walk_hall','team_c_tiff','ground_csv'):
        ap.add_argument(key,type=Path)
    ap.add_argument('--plot',action='store_true')
    ap.add_argument('--district',type=Path,help='Check the archived DistrictXY.json lines and draw the river')
    args=ap.parse_args()
    result,state=analyze(args.river,args.commons_glb,args.walk_hall,args.team_c_tiff,args.ground_csv,args.district)
    out=Path(__file__).resolve().parent
    (out/'Summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    if args.plot:
        from plot import draw
        draw(result,state,out,args.district)
