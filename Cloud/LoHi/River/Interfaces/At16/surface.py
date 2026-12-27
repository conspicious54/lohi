"""Check all At16 Trails faces against Ground in local s,t,z metres.

Run from At16 with python3 -B surface.py Crossing16.glb --central ../../Central/Central.json
Write JSON to stdout, elapsed time to stderr. Exit 1 for any touch or protrusion.
The optional loop attribute uses the archived 2870 centerline and width.
This checks the two height fields only. It cannot certify a bridge or a route.
"""
from pathlib import Path
import argparse
import json
import struct
import sys
import time
import math

import numpy as np
import shapely as sh


def meshes(path):
    raw=path.read_bytes()
    magic,ver,length,n,kind=struct.unpack_from('<4s4I',raw)
    assert (magic,ver,length,kind)==(b'glTF',2,len(raw),0x4e4f534a)
    doc=json.loads(raw[20:20+n])
    size,tag=struct.unpack_from('<II',raw,20+n)
    assert tag==0x004e4942 and 28+n+size==length
    def array(key):
        a=doc['accessors'][key]
        view=doc['bufferViews'][a['bufferView']]
        off=28+n+a.get('byteOffset',0)+view.get('byteOffset',0)
        dtype=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']])
        cols={'SCALAR':1,'VEC3':3}[a['type']]
        assert view.get('buffer',0)==0 and view.get('byteStride',cols*dtype.itemsize)==cols*dtype.itemsize
        return np.frombuffer(raw,dtype,count=a['count']*cols,offset=off).reshape(-1,cols)
    for label in ('Ground','Trails'):
        (j,node),=[(j,n) for j,n in enumerate(doc['nodes']) if n.get('name')==label]
        assert j in doc['scenes'][doc.get('scene',0)]['nodes']
        assert not set(node)&{'matrix','translation','rotation','scale'}
        faces=[]
        for part in doc['meshes'][node['mesh']]['primitives']:
            assert part.get('mode',4)==4
            xyz=array(part['attributes']['POSITION'])[:,[0,2,1]].astype(float)
            xyz[:,1]*=-1
            faces.append(xyz[array(part['indices']).reshape(-1,3)])
        yield np.concatenate(faces)


def loop_2870(central):
    path=json.loads(central.read_text())['lines']['2870']
    angle=math.radians(45.138)
    c,s=math.cos(angle),math.sin(angle)
    local=(np.asarray(path['xy'])-[190.4234,396.2204])@np.array([[c,s],[s,-c]])
    return sh.LineString(local).buffer(path['width_m']/2,cap_style='flat')


def below(gap,xy,part,limit):
    # Clip convex overlap faces by the affine height-difference plane.
    pieces=[]
    for pair in np.unique(part[gap<limit]):
        a,b=np.searchsorted(part,[pair,pair+1])
        pts=xy[a:b-1]
        values=gap[a:b-1]-limit
        ring=[]
        for k,v in enumerate(values):
            u=values[k-1]
            if (v<0)!=(u<0):
                ring.append(pts[k-1]+u/(u-v)*(pts[k]-pts[k-1]))
            if v<0:ring.append(pts[k])
        if len(ring)>2:
            poly=sh.Polygon(ring)
            if poly.area>0:pieces.append(poly)
    return sh.union_all(pieces,grid_size=1e-8)


def audit(ground,paths,central=None):
    soil=sh.polygons(ground[:,:,:2])
    paving=sh.polygons(paths[:,:,:2])
    i,j=sh.STRtree(paving).query(soil)
    # Ignore shared edges with no plan area. Positive-area slivers remain in the test.
    lo=np.maximum(ground.min(1)[i,:2],paths.min(1)[j,:2])
    hi=np.minimum(ground.max(1)[i,:2],paths.max(1)[j,:2])
    ok=(hi>lo).all(1)
    i,j=i[ok],j[ok]
    overlap=sh.intersection(soil[i],paving[j])
    ok=sh.area(overlap)>0
    i,j,overlap=i[ok],j[ok],overlap[ok]
    # The difference is affine on each common polygon. Its minimum must be at
    # a vertex, including vertices where projected triangle edges cross.
    xy,part=sh.get_coordinates(overlap,return_index=True)
    def evaluate(tri,idx):
        delta=tri[:,1:]-tri[:,:1]
        slope=np.linalg.solve(delta[:,:,:2],delta[:,:,2:])[:,:,0]
        face=idx[part]
        return tri[face,0,2]+np.einsum('ij,ij->i',xy-tri[face,0,:2],slope[face])
    gap=evaluate(paths,j)-evaluate(ground,i)
    # Every paving triangle must be covered in full, not only at its centroid.
    areas=sh.area(paving)
    assert (areas>0).all() and np.isfinite(gap).all()
    assert np.allclose(np.bincount(j,weights=sh.area(overlap),minlength=len(paths)),
                       areas,rtol=1e-8,atol=1e-11)
    bad=below(gap,xy,part,0)
    result=dict(soilFaces=len(ground),trailFaces=len(paths),overlapPolygons=len(overlap),
                pavementM2=round(float(sum(areas)),6),
                minimumSeparationMM=round(float(gap.min()*1000),5),
                worstST=xy[gap.argmin()].round(6).tolist(),
                soilAboveM2=round(bad.area,8),patches=[])
    if central:
        loop=loop_2870(central)
        result['soilAboveInside2870M2']=round(bad.intersection(loop).area,8)
        result['soilAboveOutside2870M2']=round(bad.difference(loop).area,8)
    for region in sorted(sh.get_parts(bad),key=lambda g:-g.area):
        affected=sh.intersects_xy(region.buffer(1e-7),*xy.T)
        minimum=gap[affected].min()
        result['patches'].append(dict(areaM2=round(region.area,8),
            boundsST=np.round(region.bounds,6).tolist(),depthMM=round(float(-1000*minimum),4)))
    result['conflictCount']=len(result['patches'])
    return result


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb',type=Path)
    parser.add_argument('--central',type=Path,help='Optional Central.json for path 2870 attribution')
    args=parser.parse_args()
    t=time.perf_counter()
    result=audit(*meshes(args.glb),args.central)
    print(json.dumps(result,indent=2,allow_nan=False))
    print(f'{time.perf_counter()-t:.2f} s',file=sys.stderr)
    if result['minimumSeparationMM']<=0:
        raise SystemExit(1)
