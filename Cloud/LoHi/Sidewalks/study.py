"""Read an archived Platte corridor. Write a static inspection sheet and measurements."""
import argparse
import csv
import json
import math
from pathlib import Path

import shapely as sh
from shapely.geometry import shape
from shapely.ops import nearest_points

RADIUS = 1.0  # ranking aid only, in metres
NOTES = {
    41460: "Check where the 3.08 m walk stub ends. Its first node equals an outline vertex. Confirm the structure and any entrance before treating this as an obstruction.",
    28964: "Check the closest REI corner, then follow the frontage back to the three-way sidewalk junction. Locate the wall base and any overhead edge separately.",
    1318884: "Check the projecting corner and both short sections. They lie on one sidewalk with a break between them.",
    32770: "Trace the wall along the diagonal walk. Check the closest corner and the rest of the long parallel section separately.",
    1507993: "Check the sustained offset along this frontage, including changes in the outline. One point measurement will miss most of the close approach.",
    30125: "Inspect the two branching sidewalk nodes. Five records approach the same structure. Check whether each branch actually reaches the building.",
    36712: "The nearest point is at the end of the sidewalk record. Check the continuation beyond this node and the preceding parallel run.",
    1318703: "Check the identity and base of this small mapped feature before adding a blocking volume."
}

def uv(p):
    x,y = p
    return ((x-y+205.573)/math.sqrt(2), (x+y-206.377)/math.sqrt(2))

def gps(p):
    x,y = p
    return (-105.0093008 + x/(111320*math.cos(math.radians(39.76018))), 39.76018-y/111320)

def coords(p,n=4):
    return [round(float(v),n) for v in p]

def feature(data,name):
    return [(row['props'], shape(row['geometry'])) for row in data['layers'][name]]

def study(data):
    if data['coordinates'] != 'district XY metres, east and south':
        raise ValueError('Expected district XY metres')
    walks, buildings = feature(data,'walks'), feature(data,'footprints')
    if len(walks)!=67 or len(buildings)!=37:
        raise ValueError('Check source coverage before using this shortlist.')
    grouped = []
    for prop, b in buildings:
        bid = prop['BUILDING_I']
        halo = b.buffer(RADIUS,quad_segs=256)
        rows = []
        for wp, w in walks:
            if w.distance(b) > RADIUS:
                continue
            if w.intersection(b).length > 0:
                raise ValueError('Recheck the survey. A line now enters or follows an outline.')
            for seg in sh.get_parts(w.intersection(halo)):
                if seg.geom_type != 'LineString' or not seg.length:
                    raise ValueError('Inspect isolated radius tangencies')
                start, end = sorted(w.project(sh.Point(pt)) for pt in (seg.coords[0],seg.coords[-1]))
                a,z = nearest_points(seg,b)
                p = a.coords[0]
                station = w.project(a)
                rows.append(dict(walk_id=wp['OBJECTID'],outline_id=prop['OBJECTID'],building_id=bid,
                    kind=wp['SIDEWALKTYPE'], axis_offset_m=round(a.distance(z),5),
                    position='endpoint' if min(station,w.length-station)<1e-7 else 'interior',
                    point_touch=seg.intersects(b), walk_xy=coords(p), outline_xy=coords(z.coords[0]),
                    walk_uv=coords(uv(p)), walk_lon_lat=coords(gps(p),8),
                    station_m=round(station,4), from_m=round(start,4), to_m=round(end,4),
                    length_m=round(seg.length,4), interval_xy=[coords(q) for q in seg.coords]))
        if rows:
            rows.sort(key=lambda a:(a['axis_offset_m'],a['walk_id'],a['station_m']))
            grouped.append(dict(building_id=bid,outline_id=prop['OBJECTID'],
                label='REI' if bid==28964 else str(bid), review=NOTES[bid],
                sum_m=round(sum(r['length_m'] for r in rows),4), intervals=rows))
    grouped.sort(key=lambda a:a['intervals'][0]['walk_uv'][0])
    for i,g in enumerate(grouped):
        g['site']=chr(65+i)
    return dict(source='City and County of Denver / Corridor.json', axes='District X east, Y south, metres',
        radius_m=RADIUS, meaning='Axis to outline in plan. No sidewalk widths, confirmed overhangs, ground-level walls, elevations or collision results.',
        station='Metres along each original sidewalk record from its first vertex.',groups=grouped)

def write_csv(out, groups):
    with (out/'Stations.csv').open('x',encoding='utf8',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow('site building_id outline_id walk_id point_touch position axis_offset_m from_m station_m to_m length_m x_m y_m outline_x_m outline_y_m u_m v_m longitude latitude'.split())
        for g in groups:
            for r in g['intervals']:
                writer.writerow([g['site'],g['building_id'],g['outline_id'],r['walk_id'],int(r['point_touch']),r['position'],
                    r['axis_offset_m'],r['from_m'],r['station_m'],r['to_m'],r['length_m'],*r['walk_xy'],*r['outline_xy'],*r['walk_uv'],*r['walk_lon_lat']])

def plan(data, groups, focus=None):
    # The overview rotates to Commons UV. Each close-up uses north-up district XY.
    if focus:
        W,H=480,278
        x,y,X,Y=sh.MultiPoint([q for r in focus['intervals'] for q in r['interval_xy']]).bounds
        scale=min(24, (W-44)/(X-x+7), (H-42)/(Y-y+7))
        def screen(q):
            return W/2+scale*(q[0]-(x+X)/2), H/2+scale*(q[1]-(y+Y)/2)
        box=sh.box((x+X)/2-W/(2*scale),(y+Y)/2-H/(2*scale),(x+X)/2+W/(2*scale),(y+Y)/2+H/(2*scale))
        title='Site '+focus['site']+' · north up'
    else:
        W,H,scale=1090,338,1.1
        def screen(q):
            u,v=uv(q)
            return (u+446)*scale,(v-5)*scale
        box=None
        title='Platte Street · northeast to the right'
    s=[f'<svg role="img" aria-label="{title}" viewBox="0 0 {W} {H}"><title>{title}</title>']
    def pts(geom):
        return 'M'+' '.join('%.2f,%.2f'%screen(q) for q in geom.coords)
    def draw(geom,cl):
        for item in sh.get_parts(geom):
            if item.geom_type=='Polygon':
                path=''.join(pts(a)+'Z' for a in [item.exterior,*item.interiors])
            elif item.geom_type=='LineString':
                path=pts(item)
            else:
                continue
            s.append(f'<path class="{cl}" d="{path}"/>')
    for key,kind in [('footprints','building'),('streets','street'),('walks','walk')]:
        for p,g in feature(data,key):
            if box is not None and not box.intersects(g):
                continue
            target=kind=='building' and (p['OBJECTID']==focus['outline_id'] if focus else p['BUILDING_I']==28964)
            draw(g,'target' if target else kind)
    selected=[focus] if focus else groups
    for g in selected:
        r=g['intervals'][0]
        for part in g['intervals']:
            draw(sh.LineString(part['interval_xy']),'near')
        x,y=screen(r['walk_xy'])
        if focus:
            X,Y=screen(r['outline_xy'])
            s.append(f'<path class="pin" d="M{x},{y}L{X},{Y}"/><circle cx="{X}" cy="{Y}" r="3.6" fill="#192e42"/><circle cx="{x}" cy="{y}" r="5" class="point"/>')
        else:
            letter=g['site']
            dy=31 if letter in 'CEG' else -31
            s.append(f'<a href="#{letter}" aria-label="Site {letter}"><path class="pin" d="M{x},{y}v{dy}"/><circle cx="{x}" cy="{y}" r="3" class="point"/><circle cx="{x}" cy="{y+dy}" r="14" fill="#163c50"/><text x="{x}" y="{y+dy+5}" fill="white" text-anchor="middle">{letter}</text></a>')
    m=5 if focus else 100
    s.append(f'<g transform="translate(10 {H-34})"><rect width="{scale*m+60}" height="24" rx="5" fill="#fffefa"/><path class="pin" d="M8,9v6h{scale*m}v-6"/><text x="{scale*m+15}" y="17">{m} m</text></g>')
    angle=0 if focus else 45
    s.append(f'<g transform="translate({W-25} {H-28})"><circle r="22" fill="#fffefa"/><path transform="rotate({angle})" fill="#163c50" d="M0,-19L5,1L0,-2L-5,1Z"/><text x="-7" y="16">N</text></g></svg>')
    return ''.join(s)

def page(data,groups):
    cards=[]
    for g in groups:
        rows=g['intervals']
        r=rows[0]
        letter=g['site']
        title='REI · 28964' if g['building_id']==28964 else 'Building '+g['label']
        lon,lat=r['walk_lon_lat']
        badge='Endpoint contact' if r['point_touch'] else f"{r['axis_offset_m']:.3f} m"
        table=''.join(f"<tr><td>{q['walk_id']}</td><td>{q['from_m']:.2f}–{q['to_m']:.2f}</td><td>{q['station_m']:.2f}</td><td>{q['axis_offset_m']:.3f}</td></tr>" for q in rows)
        cards.append(f"""<article id="{letter}"><header><b>{letter}</b><h2>{title}</h2><strong>{badge}</strong></header>
{plan(data,groups,g)}
<section><p>{g['review']}</p><div class="meta">Nearest axis point &nbsp; {lat:.6f}°, {lon:.6f}°<br>XY &nbsp; {r['walk_xy'][0]:.3f}, {r['walk_xy'][1]:.3f} m &nbsp; · &nbsp; {r['position']}</div>
<table><thead><tr><th>Walk ID</th><th>From–to</th><th>Nearest</th><th>Offset</th></tr></thead><tbody>{table}</tbody></table>
<footer>{g['sum_m']:.2f} m of axis in review &nbsp; · &nbsp; <a href="#top">Overview ↑</a></footer></section></article>""")
    nav=''.join(f'<a href="#{g["site"]}">{g["site"]} &nbsp; {g["label"]}</a>' for g in groups)
    return (Path(__file__).with_name('sheet.in').read_text(encoding='utf8')
        .replace('__MAP__',plan(data,groups)).replace('__INDEX__',nav).replace('__CARDS__',''.join(cards)))

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('corridor',type=Path)
    a.add_argument('--out',required=True,type=Path)
    args=a.parse_args()
    data=json.loads(args.corridor.read_text(encoding='utf8'))
    result=study(data)
    text=page(data,result['groups'])
    args.out.mkdir(parents=True,exist_ok=True)
    for name,body in [('Review.json',json.dumps(result,indent=2,allow_nan=False)+'\n'),('Sidewalks.html',text)]:
        with (args.out/name).open('x',encoding='utf8') as f:
            f.write(body)
    write_csv(args.out,result['groups'])
