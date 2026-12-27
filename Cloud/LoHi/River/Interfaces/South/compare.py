"""Read-only QA of the exported southern HALL meshes. All measurements in metres."""
import argparse
import json
from itertools import combinations
from pathlib import Path
import struct

import numpy as np
import shapely as sh
from shapely.ops import substring

DATUM={'W':1583.6213448815918, 'E':1580., 'G':1583.62}
NAMES={'W':'West','E':'East','G':'Gulch'}
SEAM=np.array([-634.361,1916.090])
DOWN=np.array([-1.888,6.903])
DOWN/=np.linalg.norm(DOWN)
ACROSS=DOWN[::-1]*[1,-1]

def read(path):
    """Single-section HALL with 35-byte vertices and clockwise top triangles."""
    dtype=np.dtype([('xyz','<f4',3),('attributes','u1',20),('rgb','u1',3)])
    with path.open('rb') as f:
        count,n,m=struct.unpack('<III',f.read(12))
        assert count==1 and m%3==0 and n*m and path.stat().st_size==12+n*35+m*4
        vertices=np.fromfile(f,dtype,n)
        idx=np.fromfile(f,'<u4',m).reshape(-1,3)
    assert idx.max()<n and np.isfinite(vertices['xyz']).all()
    return vertices['xyz'][idx].astype(float)/100,vertices['rgb'][idx[:,0]]

def upward(path):
    t,rgb=read(path)
    keep=np.cross(t[:,2]-t[:,0],t[:,1]-t[:,0])[:,2]>1e-10
    return t[keep],rgb[keep]

class Surface:
    def __init__(self,tri,key):
        self.xyz=tri
        self.name=key
        self.datum=DATUM[key[0]]
        self.faces=sh.polygons(tri[:,:,:2])
        self.plan=sh.coverage_union_all(self.faces)
        assert self.plan.is_valid
        self.index=None
    def tree(self):
        if self.index is None:
            self.index=sh.STRtree(self.faces)
        return self.index
    def height(self,points,idx):
        t=self.xyz[idx]
        v=t[:,1:]-t[:,:1]
        gradient=np.linalg.solve(v[:,:,:2],v[:,:,2,None])[:,:,0]
        return t[:,0,2]+((points-t[:,0,:2])*gradient).sum(axis=1)

def comparison(a,b):
    """Extrema over all vertices of intersecting triangle pairs, not point samples."""
    i,j=b.tree().query(a.faces,predicate='intersects')
    polygons=sh.intersection(a.faces[i],b.faces[j])
    area=sh.area(polygons)
    active=area>1e-11
    poly=polygons[active]
    if not len(poly):
        return {'area_m2':0}
    i,j=i[active],j[active]
    xy,idx=sh.get_coordinates(poly,return_index=True)
    dz=a.height(xy,i[idx])-b.height(xy,j[idx])+a.datum-b.datum
    c=sh.get_coordinates(sh.centroid(poly))
    diff=a.height(c,i)-b.height(c,j)+a.datum-b.datum
    return dict(area_m2=round(float(area[active].sum()),7),
        dz_min_m=round(float(dz.min()),6),dz_max_m=round(float(dz.max()),6),
        mean_signed_dz_m=round(float(np.average(diff,weights=area[active])),6),
        largest_abs_dz_xy=xy[np.abs(dz).argmax()].round(4).tolist())

def port(surface,target,heading,clip=False,approach=None):
    """Read the cut vertices and a full interior section along the trail normal."""
    pts=np.unique(surface.xyz.reshape(-1,3),axis=0)
    origin=np.array(target)
    axis=heading/np.linalg.norm(heading)
    normal=axis[::-1]*[1,-1]
    diff=pts[:,:2]-origin
    match=abs(diff[:,1] if clip else diff@axis)<.0014
    ends=pts[match&(np.linalg.norm(diff,axis=1)<2.1)]
    ends=ends[np.argsort(ends[:,:2]@normal)]
    assert len(ends)>=2
    rim=ends[[0,-1]]
    center=origin-4*axis
    direction=normal
    if approach is not None:
        center=np.array(approach.interpolate(-4).coords[0])
        chord=np.diff(np.array(substring(approach,-4.05,-3.95).coords)[[0,-1]],axis=0)[0]
        direction=chord[::-1]*[1,-1]/np.linalg.norm(chord)
    cross=sh.LineString([center-3*direction,center+3*direction])
    width=cross.intersection(surface.plan).length
    offset=(ends[:,:2]-origin)@normal
    z=np.interp(0,offset,ends[:,2])
    assert abs(width-(3.6576 if np.linalg.norm(origin-[-4.921,647.668])<.01 else 3.048))<.01,(origin,width)
    return dict(target_xy=origin.tolist(),encoded_xyz=ends.round(8).tolist(),
        end_chord_m=round(float(np.linalg.norm(np.diff(rim[:,:2],axis=0))),6),
        width_4m_in_m=round(width,6),local_z_m=round(float(z),7),
        common_z_m=round(float(z+surface.datum),7))

def boundary_profile(ground_a,ground_b):
    def sample(surface,p):
        i=surface.tree().query(sh.Point(p),predicate='intersects')
        if len(i):
            return round(float(surface.height(np.array([p]),i[:1])[0]+surface.datum),5)
        return None
    data=[]
    for x in [-15,-12,-9,-6,-4,-3,-2,-1.8,1.8,2,2.5,3,3.5,4]:
        p=SEAM+x*ACROSS
        a=sample(ground_a,p-.02*DOWN)
        b=sample(ground_b,p+.02*DOWN)
        data.append(dict(across_m=x,west_m=a,gulch_m=b,gulch_minus_west_m=None if a is None or b is None else round(b-a,5)))
    return data

def run(root,south,central):
    surfaces={}
    for key,file in [('W','Walk'),('E','Walk'),('G','Concrete'),('W_water','WaterReference'),
        ('G_water','WaterReference'),('E_ground','Bank'),('G_ground','Banks'),('W_ground','Ground')]:
        pts,rgb=upward(root/NAMES[key[0]]/(file+'.hall'))
        if key=='E_ground':
            # Only the Centennial channel uses blue-green tint with red below 25.
            wet=rgb[:,0]<25
            assert ((rgb[wet,1]>60)&(rgb[wet,2]>65)).all()
            surfaces['E_water']=Surface(pts[wet],'E_water')
            pts=pts[~wet]
        surfaces[key]=Surface(pts,key)
    W,E,G=[surfaces[k] for k in 'WEG']
    assert [len(v.faces) for v in (W,E,G)]==[5587,6036,2151]
    lines={k:sh.LineString(r['xy']) for k,r in south['lines'].items()}
    structures={s['id']:sh.Polygon(s['outline']) for s in south['structures']}
    ports={}
    for k,study,code,back in [('276_W',W,'1857a',False),('276_E',E,'6189a',False),
                              ('south_5713',G,'5713',True),('south_5714',G,'5714a',True)]:
        xy=np.array(lines[code].coords)
        if back:
            xy=xy[::-1]
        ports[k]=port(study,xy[-1],xy[-1]-xy[-2],back,sh.LineString(xy))
    ports['stadium_W']=port(W,SEAM,DOWN)
    ports['stadium_G']=port(G,SEAM,-DOWN)
    east=lines['3544f']
    approach=substring(east,0,east.project(sh.Point(east.intersection(structures[707]).coords[0]))-.5)
    q=np.array(approach.coords)
    ports['707_E']=port(E,q[-1],q[-1]-q[-2],approach=approach)
    assert ports['stadium_W']['encoded_xyz']==ports['stadium_G']['encoded_xyz'][::-1]
    seam=W.plan.intersection(G.plan)
    assert abs(seam.length-3.048)<.001 and seam.area==0
    slab,_=read(root/'Gulch'/'SlabEdges.hall')
    edge=slab[np.abs((slab[:,:,:2]-SEAM)@DOWN).max(axis=1)<.001]
    assert len(edge)==6 and edge[:,:,2].max()==0
    transfers={}
    for end,code in [('276_W','1857lead'),('276_E','6189b')]:
        q=ports[end]
        line=central['lines'][code]
        assert line['xy'][0]==q['target_xy']
        origin=np.array(q['target_xy'])
        axis=np.array(line['xy'][1])-origin
        normal=axis[::-1]*[1,-1]/np.linalg.norm(axis)
        design=np.array([origin+sign*normal*line['width_m']/2 for sign in [-1,1]])
        ends=np.array(q['encoded_xyz'])[[0,-1],:2]
        delta=np.linalg.norm(ends-design,axis=1)
        transfers[end]=dict(central=code,width_m=line['width_m'],edge_miss_mm=(delta*1000).round(3).tolist())
    merged=sh.union_all([W.plan,G.plan])
    crossings={}
    paths={276:lines['6524'],707:substring(east,approach.length,east.length)}
    for k,line in paths.items():
        bridge=structures[k]
        west=merged if k==707 else W.plan
        z1=ports['276_W' if k==276 else 'stadium_W']['common_z_m']
        z2=ports[str(k)+'_E']['common_z_m']
        missing=line.difference(west.union(E.plan))
        crossings[str(k)]=dict(axis_m=round(line.length,5),missing_axis_m=round(missing.length,5),
            missing_off_deck_m=round(missing.difference(bridge).length,5),
            nearest_deck_edge_m=[round(west.distance(bridge),5),round(E.plan.distance(bridge),5)],
            east_minus_west_m=round(z2-z1,6),axis_inside_deck_m=round(line.intersection(bridge).length,5))
    overlap={}
    for a,b in combinations(surfaces,2):
        if a[0]==b[0]:
            continue
        x,y=surfaces[a],surfaces[b]
        area=x.plan.intersection(y.plan).area
        if area>1e-9:
            pair=comparison(x,y)
            assert abs(pair['area_m2']-area)<1e-5
            overlap[a+' minus '+b]=pair
    # Face projection test for all non-pavement hardware and vegetation against foreign walks.
    obstacles={}
    for k,files in [('W',['Rails','Meadow']),('E',['Rail','Plants']),('G',['Rails','Plants'])]:
        other=sh.union_all([surfaces[x].plan for x in 'WEG' if x!=k])
        for name in files:
            t,_=read(root/NAMES[k]/(name+'.hall'))
            shapes=sh.polygons(t[:,:,:2])
            idx=sh.STRtree(shapes)
            result=idx.query(other,predicate='intersects')
            hits={str(n):int(len(idx.query(l.buffer(1.524,cap_style='flat'),predicate='intersects'))) for n,l in paths.items()}
            obstacles[k+'_'+name]=dict(foreign_walk_hits=int(len(result)),transfer_strip_hits=hits)
    shoulder=boundary_profile(surfaces['W_ground'],surfaces['G_ground'])
    return dict(datum_m=DATUM,ports=ports,stadium_contact_m=round(seam.length,7),
        north_transfer=transfers,seam_skirt_faces=len(edge),seam_skirt_low_m=round(float(edge[:,:,2].min()),3),
        shoulder_20mm_insets=shoulder,
        western_seam_dz_mm=round(1000*(W.datum-G.datum),6),crossings=crossings,
        projected_overlaps=overlap,projected_props=obstacles), (surfaces,structures,paths)

def main():
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path,help='Folder containing West, East and Gulch exports')
    p.add_argument('south',type=Path,help='South.json route extract')
    p.add_argument('central',type=Path,help='Adjacent Central.json route extract')
    p.add_argument('out',type=Path)
    args=p.parse_args()
    data,context=run(args.work,json.loads(args.south.read_text()),json.loads(args.central.read_text()))
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'Report.json').open('x',encoding='utf8') as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write('\n')
    from plan import render
    with (args.out/'Plan.svg').open('x',encoding='utf8') as f:
        f.write(render(data,context))
    print('PASS measured study geometry. See Report.json for held crossings and overlapping surfaces.')
if __name__=='__main__':
    main()
