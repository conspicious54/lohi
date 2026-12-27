"""Probe the four closed-door approaches in a staged West 34th bake.

The probes start 35 mm inside the outer tread and end 150 mm from each wall.
They do not claim access from the street, balance, headroom or engine playability.
"""
from pathlib import Path
import sys, argparse, json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import sections
ENTRIES=[
 ('2220','2220',-356.612,-458.190,1.098,.362),
 ('2232','2232',-367.865,-458.075,1.240,.444),
 ('pair','2240',-379.521,-457.214,1.041,.356),
 ('pair','2242',-382.529,-456.180,1.041,.356)]
def surfaces(path):
    section,vertices,ix=next(sections(path))
    tri=vertices['pos'][ix].astype('float64')*.01
    # Pick only upward horizontal faces in the collidable section.
    start,side,end=tri.transpose(1,0,2)
    n=np.cross(end-start,side-start)
    return tri[(n[:,2]>1e-8)&(np.linalg.norm(n[:,:2],axis=1)<1e-6)]
def trace(rows,x,yy):
    # Intersect each projected triangle with the vertical probes.
    a,b,c=rows.transpose(1,0,2)
    u,v=b-a,c-a
    dx=x-a[:,0]
    dy=yy[:,None]-a[:,1]
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    beta=(dx*v[:,1]-dy*v[:,0])/det
    gamma=(dy*u[:,0]-dx*u[:,1])/det
    valid=(beta>=-1e-7)&(gamma>=-1e-7)&(beta+gamma<=1+1e-7)
    elevations=np.where(valid,a[:,2],-np.inf).max(axis=1)
    if not np.all(np.isfinite(elevations)):raise ValueError('Uncovered tread')
    return elevations
def run(dir):
    summary=json.loads((dir/'bounds.json').read_text())
    records=[]
    for key,name,x,y,landing,height in ENTRIES:
        z=next(a['base'] for a in summary['areas'] if a['id']==key)
        rows=surfaces(dir/(key+'.hall'))
        on_line=(rows[:,:,0].min(1)<x)&(rows[:,:,0].max(1)>x)
        inside=(rows[:,:,1].max(1)<=y+.01)&(rows[:,:,1].min(1)>y-3.51)
        first=rows[on_line&inside,:,1].min()+.035
        end=y-.15
        assert first<y-landing
        yy=np.linspace(first,end,int(np.ceil((end-first)*100))+1)
        heights=np.stack([trace(rows,x+dx,yy) for dx in [-.29,0,.29]])
        change=np.diff(heights,axis=1)
        assert change.min()>-.004 and change.max()<.154
        assert np.max(np.ptp(heights,axis=0))<.002
        assert abs(float(heights[0,-1])-z-height)<.002
        records.append({'entry':name,'probes':int(heights.size),'max_step_m':round(float(change.max()),5),
                        'x':x,'first_y':round(float(first),4),'end_y':end,'landing_z':round(z+height,5)})
    return {'flat':summary['flat'],'stair_probes':sum(r['probes'] for r in records),'entries':records}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    print(json.dumps(run(parser.parse_args().directory),indent=2))
