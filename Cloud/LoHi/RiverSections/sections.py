"""Separate four horizontal walk surveys into non-overlapping work lists."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from shapely.geometry import LineString, Polygon

PLAN = {
    'fishback': ('South', ['west']),
    'centennial': ('South', ['east', 'east_outer', 'first_street']),
    'cuernavaca': ('North', ['park_loop', 'north_bend']),
    'gulch': ('South', ['gulch', 'west', 'colfax_access']),
}
SOURCE = {
    'South': '71ac80215efc9c427b1370166bdf61c4136e810a6d5ad9cf7371a33a6da93515',
    'North': '03cacc088e8ebfad0cfea9d9071f2657ac6c28aff7d35603bb3df95c365d8f84',
}
SHARED = {'5714c', '5714b', '5714a', '5713', '1585'}

def read(folder, name):
    raw = (folder/name/(name+'.json')).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE[name]:
        raise ValueError('Check the revised survey before reusing this allocation')
    return json.loads(raw)

def allocate(folder):
    data = {name:read(folder, name) for name in SOURCE}
    result = {}
    assigned = {}
    for area, (reach, routes) in PLAN.items():
        src = data[reach]
        segments = {}
        for route in routes:
            last = None
            for token in src['routes'][route]['sequence']:
                key = token.lstrip('-')
                row = src['lines'][key]
                pts = row['xy'][::-1] if token.startswith('-') else row['xy']
                if last and last != pts[0]:
                    raise ValueError('Broken route '+route)
                last = pts[-1]
                if (area == 'gulch') != (key in SHARED):
                    continue
                if assigned.setdefault((reach, key), area) != area:
                    raise ValueError('Duplicate ownership '+key)
                if key in segments:
                    continue
                path = LineString(pts)
                if not 0 < row['width_m'] < 20 or abs(path.length-row['length_m']) > .02:
                    raise ValueError('Check plan dimensions for '+key)
                overlaps = [b['id'] for b in src['structures'] if path.intersects(Polygon(b['outline']))]
                streets = [b['id'] for b in src.get('road_crossings', []) if b['key']==key]
                segments[key] = dict(xy=pts, trail=row['id'], width=row['width_m'],
                                    surface=row['surface'], length=round(path.length,3),
                                    structures=overlaps, street_checks=streets)
        result[area] = segments
    if set(result['gulch']) != SHARED:
        raise ValueError('Unassigned shared southern path')
    junction = result['gulch']['5714c']['xy'][0]
    if any(result[a][k]['xy'][-1] != junction for a,k in [('fishback','5714d'),('centennial','3544f')]):
        raise ValueError('Recheck the shared stadium junction')
    return result

def publish(area, rows, folder):
    folder.mkdir(parents=True, exist_ok=False)
    notes = {'area':area,'branch':'team-c/'+area,'axes':'X east, Y south. Plan metres only.',
             'elevation':None,'unreal_verified':False,'segments':rows}
    (folder/'Segments.json').write_text(json.dumps(notes, separators=(',',':'))+'\n')
    n = 0
    with (folder/'Walk.csv').open('x', newline='') as f:
        table = csv.writer(f,lineterminator='\n')
        table.writerow(['key','direction','distance_m','east_m','south_m','mapped_width_m'])
        for key, row in rows.items():
            line = LineString(row['xy'])
            count = math.ceil(line.length / 2)
            for name,reverse in [('out',False),('back',True)]:
                for i in range(count+1):
                    s = (i / count) * line.length
                    # Negative positions index from the far end in Shapely.
                    # Use the same integer station in both directions.
                    station = count-i if reverse else i
                    pt = line.interpolate((station / count) * line.length)
                    table.writerow([key,name,round(s,4),round(pt.x,4),round(pt.y,4),row['width']])
                    n += 1
    print(area, len(rows), 'segments,', round(sum(row['length'] for row in rows.values()),2),
          'horizontal metres,', n, 'two-way positions')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('river',type=Path)
    parser.add_argument('area',choices=PLAN)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    publish(args.area,allocate(args.river)[args.area],args.out)
