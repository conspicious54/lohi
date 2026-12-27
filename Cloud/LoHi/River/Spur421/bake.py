"""Bake the ungraded 421 pavement study into an empty output directory."""
from pathlib import Path
import argparse, json, math, struct
from collections import Counter
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import nearest_points

HERE=Path(__file__).resolve().parent

def geometry(data):
    routes={x['id']: x for x in data['paths']}
    stem=LineString(routes[421]['uv'])
    main=LineString(routes[233]['uv'])
    assert routes[421]['widthFt']==5 and routes[233]['widthFt']==6
    pad=Polygon(data['pad421'])
    assert pad.is_valid and pad.contains(Point(stem.coords[-1]))
    plan=sh.set_precision(stem.buffer(.762,cap_style='flat').union(pad),.001)
    plan=plan.simplify(.014,preserve_topology=True)
    assert plan.is_valid and plan.geom_type=='Polygon' and not plan.interiors
    a,b=nearest_points(stem,main)
    assert abs(a.distance(b)-10.353)<.002
    gap=plan.distance(main.buffer(.9144))
    assert 2.5<gap<2.8 and not plan.intersects(main)
    assert all(plan.contains(stem.interpolate(d)) for d in np.linspace(.2,stem.length,380))
    u,v=nearest_points(plan,main.buffer(.9144))
    return plan,dict(path=421,adjacent=233,centerDistanceM=round(a.distance(b),3),
                     modelEdgeGapM=round(gap,3),edgeUV=[list(map(lambda f: round(f,3),p.coords[0])) for p in [u,v]],
                     widthM=1.524,surfaceM2=round(plan.area,3),throughLink=False,
                     origin='district XY metres, flat study Z=0. No game elevation assigned.')

def bake(plan):
    # Bottom, rim and upper surface are closed. HALL uses clockwise faces.
    q=math.sqrt(.5)
    tris=[]
    def vec(p,h):
        u,v=p
        return np.array([.402+(u+v)*q,205.975+(v-u)*q,h])
    def emit(a,b,c,colour):
        normal=np.cross(c-a,b-a)
        assert np.linalg.norm(normal)>1e-8
        normal=normal/np.linalg.norm(normal)
        tris.append((a,b,c,normal,colour))
    faces=sh.constrained_delaunay_triangles(plan)
    assert abs(sum(g.area for g in faces.geoms)-plan.area)<1e-6
    for tri in faces.geoms:
        a,b,c=list(sh.orient_polygons(tri).exterior.coords)[:3]
        emit(vec(a,0),vec(c,0),vec(b,0),(141,126,103))
        emit(vec(a,-.11),vec(b,-.11),vec(c,-.11),(78,65,52))
    ring=sh.orient_polygons(plan).exterior.coords
    for a,b in zip(ring,ring[1:]):
        emit(vec(a,0),vec(b,0),vec(b,-.11),(95,80,62))
        emit(vec(a,0),vec(b,-.11),vec(a,-.11),(95,80,62))
    n=len(tris)*3
    mesh=bytearray(struct.pack('<3I',1,n,n))
    edges=Counter()
    for a,b,c,normal,rgb in tris:
        xyz=np.asarray([a,b,c],dtype=np.float64)
        # Validate topology and winding after actual float32 centimetre conversion.
        encoded=(xyz*100).astype('<f4')
        x,y,z=encoded.astype('f8')
        assert np.dot(normal,np.cross(z-x,y-x))>0
        for i,p in enumerate(encoded):
            edges[tuple(p),tuple(encoded[(i+1)%3])]+=1
            mesh.extend(struct.pack('<8f3B',*p,*normal,*xyz[i,:2],*rgb))
    assert all(n==1 and edges[b,a]==1 for (a,b),n in edges.items())
    mesh.extend(np.arange(n,dtype='<u4').tobytes())
    return mesh,len(tris)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    data=json.loads((HERE.parent/'Commons'/'Routes.json').read_text())
    plan,report=geometry(data)
    mesh,report['triangles']=bake(plan)
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/'Spur421.hall').write_bytes(mesh)
    (args.out/'Spur421.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))
