"""Measure a conservative plan clearance to city walk axes on this Blender GLB."""
import json,struct
from pathlib import Path
import shapely as sh
from shapely.geometry import LineString, MultiPoint, Polygon

ROOT=Path(__file__).resolve().parent
kit=json.loads((ROOT.parent/'work/kit.json').read_text())
walks=[LineString(p) for p in kit['walks']]
body=Polygon(next(i for i in kit['buildings'] if i['building']==28964)['rings'][0])
with open(ROOT/'Powerhouse.glb','rb') as f:
    assert f.read(4)==b'glTF'
    f.seek(12)
    n,t=struct.unpack('<II',f.read(8));assert t==0x4e4f534a
    g=json.loads(f.read(n))
    n,t=struct.unpack('<II',f.read(8));assert t==0x004e4942
    raw=f.read(n)
def array(k,mode):
    a=g['accessors'][k];view=g['bufferViews'][a['bufferView']]
    fmt='<'+mode;step=struct.calcsize(fmt)
    off=view.get('byteOffset',0)+a.get('byteOffset',0)
    assert view.get('byteStride',step)==step
    return list(struct.iter_unpack(fmt,raw[off:off+a['count']*step]))
areas=[]
for node in g['nodes']:
    assert not {'translation','rotation','matrix','scale'}&node.keys()
    for prim in g['meshes'][node['mesh']]['primitives']:
        pos=prim['attributes']['POSITION']
        assert g['accessors'][pos]['componentType']==5126
        points=array(pos,'fff')
        ii=prim['indices'];idx=[k for k, in array(ii,{5123:'H',5125:'I'}[g['accessors'][ii]['componentType']])]
        for i in range(0,len(idx),3):
            tri=[points[k] for k in idx[i:i+3]]
            if min(v[1] for v in tri)<=2.4:
                areas.append((MultiPoint([(x,z) for x,y,z in tri]).convex_hull,node['name']))
axes=sh.union_all(walks)
closest=min((geom.distance(axes),name) for geom,name in areas)
assert closest[0]>.75
metrics={'axisDistanceM':round(body.distance(axes),4),'detailDistanceM':round(closest[0],4),'nearest':closest[1],
         'trianglesChecked':len(areas),'screenHeightM':2.4,'pedestrianClearanceApproved':False}
(ROOT/'Access.json').write_text(json.dumps(metrics,indent=2)+'\n')
print(metrics)
