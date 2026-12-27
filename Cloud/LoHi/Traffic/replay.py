"""Read LoHi yield logs or the reduced integration excerpts and build a portable replay."""
import ast, json, math, re, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent

def cycles(seq):
    # Count rolling eight-stop matches, then combine overlapping matches for display.
    starts=[i for i in range(len(seq)-7) if seq[i:i+4]==seq[i+4:i+8]]
    spans=[]
    for i in starts:
        if spans and i<=spans[-1][1]-7:
            spans[-1][1]=i+8
        else: spans.append([i,i+8])
    return spans

def read(text):
    summary=re.findall(r'YieldSummary ([^\n]+)',text)
    if len(summary)!=1: raise ValueError('Expected one YieldSummary per replay')
    fields={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',summary[0])}
    for k in ['hz','walks','stops','releases','early','overlap','waiting']:
        if k not in fields: raise ValueError('Missing metric '+k)
    seq={}
    for pid,spot,stay,visits in re.findall(r'UmatillaStop id=(\d+) spot=(-?\d+) stay=([\d.]+) visits=(\d+)',text):
        visits=int(visits)
        steps=seq.setdefault(pid,[])
        if visits!=len(steps)+1 or not (14<=float(stay)<=54): raise ValueError('Incomplete stop order or invalid hold')
        steps.append(int(spot))
    if not seq and '{' in summary[0]:
        table=ast.literal_eval(summary[0][summary[0].index('{'):])
        seq={str(int(pid)):list(map(int,row)) for pid,row in table.items()}
    if len(seq)!=2: raise ValueError('Requires two complete Umatilla walkers')
    if re.search(r'YieldCheck \w+ FAIL',text): raise ValueError('Yield check failed')
    for row in seq.values():
        if not row or any(g<0 or g>6 for g in row): raise ValueError('Unexpected stop')
        if any((p>=3)==(q>=3) for p,q in zip(row,row[1:])): raise ValueError('Check consecutive stops on the same side')
    return dict(stats=fields,rows=[dict(id=pid,seq=seq[pid],loops=cycles(seq[pid])) for pid in sorted(seq,key=int)])

def geometry():
    # World centimetres in UmatillaStops.h and the project's uma.inc native probe.
    def deck(x,y):
        t=math.radians(45.19)
        return [-20337+x*math.cos(t)-y*math.sin(t),22584+x*math.sin(t)+y*math.cos(t)]
    base=[[-20718,21860],deck(-428,-206)]
    return [[[-22122,20710]],[[-22122,22160]],[[-22191,20519]],[[-20816,22320]],[[-20660,22480]],
            base+[deck(-116,-112),deck(-58,-95),deck(55,-95)],
            base+[deck(-221,-319),deck(40,-379),deck(480,-379),deck(680,-292),deck(1530,-292)]]

def build(paths):
    runs=[read(Path(p).read_text(errors='replace')) for p in paths]
    for r in runs:
        print(r['stats'])
        for a in r['rows']:
            print(a['id'], a['seq'], 'repeat spans (inclusive, one-based)', [(s+1,e) for s,e in a['loops']])
    data=dict(routes=geometry(),runs=runs)
    return (HERE/'viewer.html.in').read_text().replace('__DATA__',json.dumps(data,separators=(',',':')))

if __name__=='__main__':
    paths=sys.argv[1:] or [HERE/'evidence'/f'BYield{hz}.txt' for hz in (30,60)]
    Path('Umatilla.html').write_text(build(paths))
