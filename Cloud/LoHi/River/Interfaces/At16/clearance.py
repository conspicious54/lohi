"""Full-width vertical gaps for the two lower trails in the At16 review GLB.

Run clearance.py Crossing16.glb --fit fit.json --raise-m .05. The two alternative
uniform trail lifts are sensitivity checks only. Positive lifts reduce headroom.
"""
import argparse
import json
from pathlib import Path
import struct

import numpy as np
import shapely as sh


def transform(node):
    if 'matrix' in node:
        return np.array(node['matrix'],float).reshape(4,4).T
    x,y,z,w=node.get('rotation',[0,0,0,1])
    matrix=np.eye(4)
    matrix[:3,:3]=np.array([
        [1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],
        [2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],
        [2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])*node.get('scale',[1,1,1])
    matrix[:3,3]=node.get('translation',[0,0,0])
    return matrix


def read(path):
    blob=path.read_bytes()
    magic,version,total,n,kind=struct.unpack_from('<4s4I',blob)
    assert (magic,version,total,kind)==(b'glTF',2,len(blob),0x4e4f534a)
    doc=json.loads(blob[20:20+n])
    size,tag=struct.unpack_from('<II',blob,20+n)
    assert tag==0x004e4942 and size+28+n==total
    def get(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        cols={'SCALAR':1,'VEC3':3}[a['type']]
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
        off=28+n+view.get('byteOffset',0)+a.get('byteOffset',0)
        assert not view['buffer'] and 'sparse' not in a
        stride=view.get('byteStride',cols*dt.itemsize)
        return np.ndarray((a['count'],cols),dt,blob,off,(stride,dt.itemsize))
    meshes={}
    def visit(index,parent):
        node=doc['nodes'][index]
        matrix=parent@transform(node)
        name=node.get('name','')
        if name=='Trails' or name.startswith('River16_'):
            assert name not in meshes
            faces=[]
            for part in doc['meshes'][node['mesh']]['primitives']:
                assert part.get('mode',4)==4
                points=get(part['attributes']['POSITION'])@matrix[:3,:3].T+matrix[:3,3]
                local=points[:,[0,2,1]]*[1,-1,1]
                faces.append(local[get(part['indices']).reshape(-1,3)])
            meshes[name]=np.concatenate(faces)
        for j in node.get('children',[]):visit(j,matrix)
    for j in doc['scenes'][doc.get('scene',0)]['nodes']:visit(j,np.eye(4))
    walk=meshes.pop('Trails')
    assert len(meshes)==9
    return walk,meshes


def clip(poly):
    # Clip in the three barycentric half-spaces of the trail triangle.
    # This keeps vertical steel faces whose plan projection is only a line.
    for k in range(3):
        result=[]
        for i,b in enumerate(poly):
            a=poly[i-1]
            if (a[k]<0)!=(b[k]<0):
                t=a[k]/(a[k]-b[k])
                result.append([u+t*(v-u) for u,v in zip(a,b)])
            if b[k]>=0:result.append(b)
        poly=result
    return poly


def clearance(paths,decks,station):
    # The two study windows contain entire bank ribbons, without the upper approaches.
    lo=paths[:,:,:2].min(axis=1)
    hi=paths[:,:,:2].max(axis=1)
    active=(lo[:,1]<9)&(hi[:,1]>-9)&(lo[:,0]<station+7)&(hi[:,0]>station-7)
    paths=paths[active]
    assert np.max(abs(paths[:,:,0]-station))<7
    assert np.max(abs(paths[:,:,1]))<=9.00001
    plan=sh.polygons(paths[:,:,:2])
    band=sh.union_all(plan)
    assert band.geom_type=='Polygon' and not band.interiors and band.contains(sh.Point(station,0))
    assert abs(band.area-sh.area(plan).sum())<1e-6
    assert np.allclose(band.bounds[1::2],[-9,9],atol=1e-6,rtol=0)
    # This strip must contain the entire transverse extent of every member.
    assert all(np.max(np.abs(v[:,:,1]))<9 for v in decks.values())
    index=sh.STRtree(plan)
    inv=np.linalg.inv(paths[:,1:,:2]-paths[:,:1,:2])
    hits={}
    for name,steel in decks.items():
        projected=sh.convex_hull(sh.multipoints(steel[:,:,:2]))
        i,j=index.query(projected,predicate='intersects')
        if not len(i):continue
        uv=(steel[i,:,:2]-paths[j,:1,:2])@inv[j]
        weights=np.concatenate([1-uv.sum(axis=2,keepdims=True),uv],axis=2)
        gaps=steel[i,:,2]-np.einsum('ijk,ik->ij',weights,paths[j,:,2])
        packets=np.concatenate([weights,steel[i],gaps[:,:,None]],axis=2)
        candidates=[]
        for packet in packets.tolist():
            poly=clip(packet)
            if poly and max(v[-1] for v in poly)>=0:
                candidates.append(min(poly,key=lambda v:v[-1]))
        if candidates:hits[name]=min(candidates,key=lambda v:v[-1])
    winner=min(hits,key=lambda k:hits[k][-1])
    s,t,z,dz=hits[winner][3:]
    return dict(minimumGapM=round(dz,7),criticalMesh=winner,
                localST=[round(s,6),round(t,6)],trailZM=round(z-dz,6),memberZM=round(z,6),
                signedMarginTo2_5m=round(dz-2.5,6),pavementFaces=len(paths),
                bandAreaM2=round(band.area,5),bandT=[-9,9],
                perMeshMinM={k:round(v[-1],6) for k,v in hits.items()})


def check(glb,raise_m=.05,fit=None):
    paths,objects=read(glb)
    result={}
    refs=json.loads(fit.read_text())['underpasses'] if fit else {}
    for name,station in [('west',12.519),('east',63.134)]:
        row=clearance(paths,objects,station)
        row['uniformRaiseM']=raise_m
        row['gapAfterRaiseM']=round(row['minimumGapM']-raise_m,6)
        if refs:
            shift=refs[name]['raw_dem_m']-refs[name]['path_proxy_m']
            row['rawMinusProxyAtAxisM']=round(shift,6)
            row['gapIfDeltaAppliedUniformlyM']=round(row['minimumGapM']-shift,6)
        result[name]=row
    return result


if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('glb',type=Path)
    parser.add_argument('--raise-m',type=float,default=.05)
    parser.add_argument('--fit',type=Path)
    args=parser.parse_args()
    print(json.dumps(check(args.glb,args.raise_m,args.fit),indent=2,allow_nan=False))
