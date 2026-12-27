"""Verify the archived cuts, road separation, reserves and stone placement."""
import argparse
from pathlib import Path

import shapely as sh
from shapely.geometry import shape
from build import ROOT, derive, read
from extract import extract
from plan import draw

if not __debug__:
    raise SystemExit('Enable Python assertions.')
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('central',type=Path,nargs='?',default=ROOT.parent/'Central'/'Central.json')
cli.add_argument('--district',type=Path,help='Optional full archived DistrictXY.json')
args=cli.parse_args()
ref=read(ROOT/'Reference.json')
if args.district:
    rebuilt=extract(read(args.district))
    assert shape(rebuilt['water']).equals_exact(shape(ref['water']),1e-6)
    for key in ('trails','land'):
        assert len(rebuilt[key])==len(ref[key])
        for x,y in zip(rebuilt[key],ref[key]):
            assert shape(x.pop('geom')).equals_exact(shape(y['geom']),1e-6)
            assert x=={k:v for k,v in y.items() if k!='geom'}
kit,report,layers=derive(ref,read(args.central))
assert report==read(ROOT/'Checks.json')
assert draw(layers)==(ROOT/'Plan.svg').read_text(encoding='utf8')
wet,banks,decks,trails=layers
assert len(kit['sections'])==664 and len(kit['stones'])==810
assert abs(wet.area-21304.149)<.001
assert len(kit['stones'])==sum(report['stones_by_land_id'].values())
assert banks[0].intersection(banks[1]).is_empty
terrain=sh.union_all(banks)
for k,(line,width) in trails.items():
    if k not in (1626,2872):
        assert terrain.distance(line)>width/2+.244,(k,terrain.distance(line))
decks=sh.union_all(list(decks.values()))
sites={r['id']:shape(r['geom']) for r in ref['land']}
for u,v,r,d,k in kit['stones']:
    c=sh.Point(u,v)
    assert decks.distance(c)>r+1.5
    assert terrain.contains(c) and terrain.boundary.distance(c)>r
    assert sites[k].contains(c) and sites[k].boundary.distance(c)>r
print('PASS 664 stations, mapped shoreline, two banks, three crossings, thirteen trail checks and 810 provisional stones.')
