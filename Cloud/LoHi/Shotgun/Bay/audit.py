"""Offline measurements on the same recorded outline as the generator."""
import json,math,sys
from pathlib import Path
from shapely.geometry import LineString,Polygon
from shapely.ops import nearest_points
import shapely as sh
data=json.loads(Path('work/scene.json').read_text())
src=json.loads((Path(sys.argv[1])/'Evidence.json').read_text())['features']['2239740']
ref=LineString(src['outline_xy_m'][:29][::-1])
old=LineString(data['proxy'])
roof=next(x for x in data['detail']['pieces'] if x['group']=='Roof')
cur=LineString([v[:2] for v in roof["pts"][:29]][::-1])
assert ref.equals_exact(cur,1e-9)
for row in data['detail']['pieces']:
    pts=row['pts']
    xy=Polygon([p[:2] for p in pts[:len(pts)//2]])
    assert xy.is_valid and xy.area>1e-8,row['group']
    assert all(0<=z<=.3048*src['raw_height'] and y>9.6 for x,y,z in pts)
for key in ['original','reference']:
    for row in data[key]:
        assert min(row[4:7])>0
        assert row[3]-row[6]*.5>=-1e-6
checks={'feature':2239740,'reference_m':round(ref.length,4),'proxy_m':round(old.length,4),
        'after_m':round(cur.length,4),'proxy_chords':len(old.coords)-1,'after_chords':len(cur.coords)-1,
        'before_Hausdorff_m':round(sh.hausdorff_distance(old,ref,densify=.02),4),
        'after_Hausdorff_m':round(sh.hausdorff_distance(cur,ref,densify=.02),4),
        'min_new_y': round(min(p[1] for part in data['detail']['pieces'] for p in part['pts']),4),
        'height_limit':src['raw_height']*.3048,'parts':len(data['detail']['pieces']),
        'unchanged_study_boxes':len(data['reference'])}
print(checks)
Path('Fit.json').write_text(json.dumps(checks,indent=2)+'\n')
