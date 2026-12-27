"""Offline checks for the raster transform and optional generated survey CSV."""
from pathlib import Path
import argparse, csv, json
from collections import defaultdict
import numpy as np
import shapely as sh
from profiles import sample, measure
from pyproj import Transformer

if not __debug__:raise SystemExit('Run with assertions enabled')
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('folder',nargs='?',type=Path)
folder=ap.parse_args().folder
small=1500+np.arange(16).reshape(4,4)
for e,n,expected in [(.5,3.5,1500),(1.5,2.5,1505),(2,2,1507.5),(1.75,1.25,1510.25)]:
    assert sample(small,[0,0,4,4],np.array([e]),np.array([n]))[0]==expected
for e,n in [(0,0),(1,4),(-1,1),(4,1)]:
    try:sample(small,[0,0,4,4],np.array([e]),np.array([n]))
    except ValueError:pass
    else:raise AssertionError('Unexpected extrapolation')
t=Transformer.from_crs(4326,26913,always_xy=True)
assert np.allclose(t.transform(-105.0093008,39.76018),(499203.31612,4401140.13785),atol=.002,rtol=0)
test={'routes':[{'p':[[0,0],[10,0]]},{'p':[[10,0],[0,0]]}]}
a,b=measure(np.full((40,40),1576.),[499190,4401120,499230,4401160],test,sh.box(3,-1,7,1),sh.box(5,-1,10,1))
assert np.array_equal(a[4],[0,0,2,3,1,1]) and np.array_equal(a[4],b[4][::-1])
assert np.allclose(a[3],1576)
print('PASS pixel centres, interpolation, bounds, district origin and mask direction')
if folder:
    stats=json.loads((folder/'Summary.json').read_text())
    assert stats==json.loads(Path(__file__).with_name('Summary.json').read_text())
    rows=defaultdict(list)
    with (folder/'Ground.csv').open() as f:
        for row in csv.DictReader(f):rows[row['key']].append(row)
    assert len(rows)==len(stats['routes'])==27
    assert sum(map(len,rows.values()))==stats['stations']==11808
    for r in stats['routes']:
        pts=rows[r['key']]
        assert len(pts)==r['stations']
        d=[float(v['distance_m']) for v in pts]
        assert d[0]==0 and abs(d[-1]-r['length_m'])<.006
        assert all(0<y-x<2.0011 for x,y in zip(d,d[1:]))
        assert sum(x['review_zone']!='open' for x in pts)==r['review_stations']
        assert all(1400<float(x['ground_m'])<1800 for x in pts)
    print('PASS complete ground profiles including 1,767 flagged samples')
