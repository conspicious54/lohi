"""Check route ownership, reversible stationing and model handoffs."""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from shapely.geometry import LineString
from sections import allocate

if not __debug__:
    raise SystemExit('Enable assertions')
root = Path(sys.argv[1])
folder = Path(sys.argv[2])
d = json.loads((folder/'Segments.json').read_text())
keys = allocate(root)
assert keys[d['area']] == d['segments']
assert sum(map(len, keys.values())) == 41
assert len({k for area in keys.values() for k in area})==41
assert not d['unreal_verified'] and d['elevation'] is None
groups = defaultdict(list)
with (folder/'Walk.csv').open() as f:
    for point in csv.DictReader(f):
        key = point['key']
        assert point['direction'] in ('out', 'back')
        assert float(point['mapped_width_m']) == d['segments'][key]['width']
        groups[key,point['direction']].append([float(point[k]) for k in ('distance_m','east_m','south_m')])
assert len(groups)==2*len(d['segments'])
for key,row in d['segments'].items():
    path=LineString(row['xy'])
    out=groups[key,'out']
    back=groups[key,'back']
    assert out[0][1:]==row['xy'][0] and out[-1][1:]==row['xy'][-1]
    assert len(out)==len(back)==math.ceil(path.length/2)+1
    for seq in [out,back]:
        assert seq[0][0]==0 and abs(seq[-1][0]-path.length)<.0001
        assert all(0 < b[0]-a[0] <= 2.0001 for a,b in zip(seq,seq[1:]))
    for a,b in zip(out, reversed(back)):
        assert abs(a[0]+b[0]-path.length)<.00011
        assert math.dist(a[1:],b[1:])<.00016
        assert math.dist(a[1:],path.interpolate(a[0]).coords[0])<.00016
print('PASS', d['area'], 'direction, spacing, ownership and source geometry')
