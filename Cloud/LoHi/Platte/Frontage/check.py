"""Verify the actual GLB buffers, surface orientation, survey extents and mapped setbacks."""
import argparse
from pathlib import Path
import json
import math
import struct
import numpy as np
import shapely as sh
from frontage import selected

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--kit',type=Path,default=root.parent/'work/kit.json')
a=p.parse_args()
kit=json.loads(a.kit.read_text())
models=selected(kit)
mapped={m['oid']:sh.Polygon(m['rings'][0], m['rings'][1:]) for m in kit['buildings']}
walk=sh.union_all([sh.LineString(r) for r in kit['walks']])
street=sh.LineString(kit['street'])
assert len(kit['walks'])==67
with (root/'Frontage.glb').open('rb') as f:
    magic,v,length=struct.unpack('<4sII',f.read(12))
    assert magic==b'glTF' and v==2
    n,k=struct.unpack('<II',f.read(8))
    assert k==0x4e4f534a
    gl=json.loads(f.read(n))
    n,k=struct.unpack('<II',f.read(8))
    assert k==0x004e4942
    raw=f.read(n)
    assert len(raw)==n and f.tell()==length and not f.read()
assert not (set(gl)&{'cameras','animations','textures','images','skins'})
assert len(gl['buffers'])==1 and 'uri' not in gl['buffers'][0]
assert len(gl['scenes'])==1 and len(gl['nodes'])==len(gl['meshes'])
assert sorted(gl['scenes'][0]['nodes'])==list(range(len(gl['nodes'])))
def array(idx):
    accessor=gl['accessors'][idx]
    view=gl['bufferViews'][accessor['bufferView']]
    dtype=np.dtype({5123:'<u2',5125:'<u4',5126:'<f4'}[accessor['componentType']])
    cols={'VEC3':3,'SCALAR':1}[accessor['type']]
    assert view.get('byteStride',cols*dtype.itemsize)==cols*dtype.itemsize
    offset=view.get('byteOffset',0)+accessor.get('byteOffset',0)
    return np.frombuffer(raw,dtype=dtype,count=accessor['count']*cols,offset=offset).reshape(-1,cols)

# glTF stores Commons U, height, V. Switching to U,V isolates the map check.
bodies={}
details={key:[] for key in models}
count=0
names=set()
for node in gl['nodes']:
    assert not set(node)&{'children','rotation','matrix','scale','translation'}
    name=node['name']
    assert name not in names
    names.add(name)
    key,label=name.split(' ',1)
    key=int(key)
    model=models[key]
    tris=[]
    for part in gl['meshes'][node['mesh']]['primitives']:
        assert part.get('mode',4)==4
        pos=array(part['attributes']['POSITION']).astype(float)
        indices=array(part['indices']).reshape(-1,3)
        assert np.isfinite(pos).all() and len(pos)>0
        assert pos[:,1].min()>=-1e-5 and pos[:,1].max()<=model['h']+1e-5
        tri=pos[indices]
        normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert np.linalg.norm(normal,axis=1).min()>1e-9,(key,label)
        stored=array(part['attributes']['NORMAL'])[indices[:,0]]
        assert np.einsum('ij,ij->i',normal,stored).min()>0
        tris.append(tri)
    triangles=np.concatenate(tris)
    count+=len(triangles)
    if label=='Survey':
        bodies[key]=triangles
    else:
        details[key].append(triangles)
assert set(bodies)==set(models)
report={}
for key,model in models.items():
    poly=mapped[key]
    top=bodies[key]
    top=top[np.isclose(top[:,:,1],model['h']).all(axis=1)]
    cap=sh.union_all(sh.polygons(top[:,:,[0,2]]))
    assert poly.symmetric_difference(cap).area<.002
    assert min(bodies[key][:,:,1].ravel())==0.
    arr=np.concatenate(details[key])
    plans=sh.convex_hull(sh.multipoints(arr[:,:,[0,2]]))
    low=arr[:,:,1].min(axis=1)<2.4
    assert low.any()
    nearby=sh.union_all([p for oid,p in mapped.items() if oid!=key and poly.distance(p)<1]).buffer(-.001)
    assert not sh.intersects(nearby,plans).any(),(key,'other footprint')
    extension=sh.distance(poly,sh.points(arr[:,:,[0,2]].reshape(-1,2))).max()
    assert extension<.615
    dw=sh.distance(walk,plans)
    ds=sh.distance(street,plans)
    assert dw.min()>1 and ds.min()>9
    report[key]=dict(building=model['building'],heightM=model['h'],footprintM2=round(cap.area,3),
                     originalWalkAxisM=round(poly.distance(walk),3),
                     detailWalkAxisM=round(float(dw.min()),3),
                     detailBelow2_4WalkAxisM=round(float(dw[low].min()),3),
                     detailStreetAxisM=round(float(ds.min()),3),
                     maxProjectionM=round(float(extension),3))
result=dict(objects=len(names),triangles=count,walkAxes=len(kit['walks']),outlines=len(mapped),
            components=report,collisionOrAccessApproved=False)
matched=json.loads((root/'Matched.json').read_text())
assert count==matched['triangles'] and len(names)==matched['meshes']
for view,params in matched['cameras'].items():
    images=[]
    for phase in ('Before','After'):
        png=(root/(view+phase+'.png')).read_bytes()
        assert struct.unpack('>II',png[16:24])==tuple(params[k]*params['percentage']//100 for k in ('width','height'))
        images.append(png)
    assert images[0]!=images[1]
result['matchedViews']=list(matched['cameras'])
(root/'Checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
