"""Run a read-only comparison against the accepted corridor and inspection plan."""
from argparse import ArgumentParser
from pathlib import Path
from build import ROOT, compile_block, read
from plan import svg

if not __debug__:
    raise SystemExit('Run Python with assertions enabled.')
cli=ArgumentParser(description=__doc__)
cli.add_argument('base',type=Path,help='Platte/Corridor.json')
args=cli.parse_args()
base=read(args.base)
data=read(ROOT/'Snapshot.json')
report,kit=compile_block(base,data)
assert report==read(ROOT/'Checks.json')
assert svg(base,data,kit)==(ROOT/'Plan.svg').read_text(encoding='utf8')
assert report['openings']==2
assert report['base_overlap_m2']==0
assert round(sum(m['area_m2'] for m in kit['model']),2)==38212.86
assert sum(2*len(m['roof'])+2*sum(map(len,m['rings'])) for m in kit['model'])==5268
print('PASS 24 new solids, two openings, 5,268 expected triangles, source joins and inspection plan.')
