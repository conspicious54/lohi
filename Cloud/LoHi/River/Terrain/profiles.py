"""Compare horizontal survey paths against USGS ground. Never writes game coordinates."""
import argparse,csv,json,math,sys
from pathlib import Path
from html import escape
import numpy as np
from pyproj import Transformer
import shapely as sh
from shapely.geometry import LineString, Polygon, shape

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Atlas'))
from build import build

def sample(grid,bounds,east,north):
    x0,y0,x1,y1=bounds
    if grid.shape!=(y1-y0,x1-x0):
        raise ValueError('Expected one metre cells')
    a,b=east-x0-.5,y1-north-.5
    if not np.all(np.isfinite([a,b])): raise ValueError('Bad coordinates')
    x,y=np.floor(a).astype(int),np.floor(b).astype(int)
    if x.min()<0 or x.max()+1>=grid.shape[1] or y.min()<0 or y.max()+1>=grid.shape[0]:
        raise ValueError('Outside survey crop')
    u,v=a-x,b-y
    z=(1-v)*((1-u)*grid[y,x]+u*grid[y,x+1])+v*((1-u)*grid[y+1,x]+u*grid[y+1,x+1])
    if not np.isfinite(z).all() or z.min()<1400 or z.max()>1800:
        raise ValueError('Missing ground sample')
    return z

def measure(grid,bounds,atlas,water,bridges):
    transformer=Transformer.from_crs(4326,26913,always_xy=True)
    east_scale=111320*math.cos(math.radians(39.76018))
    groups=[]
    for route in atlas['routes']:
        line=LineString(route['p'])
        s=np.linspace(0,line.length,1+math.ceil(line.length/2))
        xy=sh.get_coordinates(sh.line_interpolate_point(line,s))
        x,y=xy.T
        e,n=transformer.transform(-105.0093008+x/east_scale,39.76018-y/111320)
        z=sample(grid,bounds,e,n)
        wet=sh.intersects_xy(water,x,y)
        deck=sh.intersects_xy(bridges,x,y)
        categories=deck.astype(int)+wet.astype(int)*2
        groups.append((route,s,xy,z,categories))
    return groups

def run(dem,maskfile,out):
    out.mkdir(exist_ok=False,parents=True)
    atlas=build(None,None)
    masks=json.loads(maskfile.read_text())
    if masks['origin']!=[-105.0093008,39.76018] or masks['axes']!=['east','south']:
        raise ValueError('Expected district XY')
    def layer(k):
        parts=[shape(dict(zip(('type','coordinates'),r['geom']))) for r in masks['layers'][k]]
        result=sh.union_all(parts).buffer(2)
        sh.prepare(result)
        return result
    with np.load(dem,allow_pickle=False) as f:
        if int(f['crs'])!=26913:raise ValueError('Unexpected projection')
        data=measure(f['grid'],f['extent'],atlas,layer('Water'),layer('Bridges'))
    labels=['open','structure','water','both']
    summary=[];figs=[]
    with (out/'Ground.csv').open('x',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['key','distance_m','east_m','south_m','ground_m','review_zone'])
        for r,s,xy,z,c in data:
            for d,(x,y),h,k in zip(s,xy,z,c):
                writer.writerow([r['key'],round(d,3),round(x,3),round(y,3),round(h,3),labels[k]])
            clean=z[c==0]
            summary.append(dict(key=r['key'],length_m=round(float(s[-1]),2),stations=len(s),
                 review_stations=int(np.count_nonzero(c)),minimum_open_m=round(float(clean.min()),2) if len(clean) else None,
                 maximum_open_m=round(float(clean.max()),2) if len(clean) else None))
            low,high=math.floor(z.min())-1,math.ceil(z.max())+1
            path=[]
            xx=60+800*s/s[-1];yy=22+157*(high-z)/(high-low)
            for i in range(len(s)-1):
                ink='#aa5023' if c[i] or c[i+1] else '#036f66'
                path.append(f'<path stroke="{ink}" d="M{xx[i]:.2f} {yy[i]:.2f} L{xx[i+1]:.2f} {yy[i+1]:.2f}"/>')
            lines=[]
            for i in range(5):
                y=22+157*i/4
                lines.append(f'<path d="M60 {y} H860" stroke="#d6ded6"/><text x="53" y="{y+4}" text-anchor="end">{high-(high-low)*i/4:g}</text>')
            for x,amount in [(60,0),(460,.5),(860,1)]:
                lines.append(f'<text x="{x}" y="203" text-anchor="middle">{s[-1]*amount:.0f} m</text>')
            figs.append(f'<article><div><b>{escape(r["name"])}</b><small>{escape(r["group"])} · {s[-1]:,.1f} m</small></div><svg viewBox="0 0 920 215" aria-label="Ground profile">{"".join(lines)}<g fill="none" stroke-width="2.8" stroke-linecap="round">{"".join(path)}</g></svg><p>{np.count_nonzero(c):,} of {len(s):,} positions near water or a structure. Ranges refer to bare ground.</p></article>')
    page="""<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>LoHi · South Platte terrain profiles</title>
<style>body{max-width:1000px;margin:30px auto;padding:0 18px;background:#eff1e9;color:#173a35;font:16px/1.5 system-ui}h1{font:normal 38px Georgia;margin:0}header{padding-bottom:18px}
article{background:#fffefa;border:1px solid #d4dacf;border-radius:12px;padding:16px;margin:0 0 14px}article div{display:flex;justify-content:space-between;gap:6px;flex-wrap:wrap}
svg{display:block;width:100%;min-width:555px}text{font:13px system-ui;fill:#405b55}p{margin:8px 0;color:#405b55}article{overflow:auto}article p{font-size:13px}
select{padding:10px;font:inherit;border:1px solid #9bb2a6;border-radius:7px;max-width:100%}</style>
<header><small>LOHI &nbsp; / &nbsp; USGS 3DEP · 2020 PROJECT</small><h1>South Platte ground profiles</h1>
<p>The paths are sampled every two metres or less. The vertical axis shows bare-earth elevation in metres. Each chart uses its own vertical scale. Follow the route from left to right.</p>
<p><b style="color:#aa5023">Orange</b> marks stations in or within 2 m of mapped water or structures. A bare-earth model may trace the bank or water under a bridge. <b style="color:#036f66">Teal</b> shows the remaining ground samples. Verify trail grades, decks, steps and clearance separately in Unreal.</p>
<select aria-label="Select a profile"><option value="">All 27 routes</option></select></header>"""
    script="""<script>const picker=document.querySelector('select'),rows=[...document.querySelectorAll('article')];rows.forEach((row,i)=>picker.add(new Option(row.querySelector('b').textContent,i)));picker.onchange=()=>rows.forEach((row,i)=>row.hidden=!!picker.value&&+picker.value!==i)</script></html>"""
    (out/'Ground.html').write_text(page+''.join(figs)+script,encoding='utf8')
    stats=dict(stations=sum(d['stations'] for d in summary),review_stations=sum(d['review_stations'] for d in summary),routes=summary)
    (out/'Summary.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(len(summary),'routes',stats['stations'],'stations',stats['review_stations'],'masked')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('dem',type=Path)
    ap.add_argument('district',type=Path)
    ap.add_argument('out',type=Path)
    args=ap.parse_args()
    run(args.dem,args.district,args.out)
