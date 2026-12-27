"""Conservative HALL screening of the staged W 34th replacement, with no writes.
Usage: python3 check_clearance.py Review/West34Candidate --against path.hall ...
Every supplied asset is assumed to be in district space and already transformed.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import sections

def check(stage,against):
    project=json.loads((stage/'bounds.json').read_text())
    result={}
    for area in project['areas']:
        file=stage/(area['id']+'.hall')
        batches=list(sections(file))
        assert len(batches)==3
        points=np.concatenate([v['pos'] for _,v,_ in batches]).astype('float64')*.01
        assert np.allclose(points.min(0),area['lo'],atol=.001,rtol=0)
        assert np.allclose(points.max(0),area['hi'],atol=.001,rtol=0)
        assert area['lo'][1]>-462 and area['hi'][1]<-438
        area['test_min']=np.array([*area['lo'][:2],area['base']+.48])
        area['test_max']=np.array(area['hi'])
        result[area['id']]={}
    for p in against:
        for section,v,idx in sections(p):
            xyz=v['pos'].astype('float64')*.01
            span=(xyz.min(0),xyz.max(0))
            relevant=[a for a in project['areas'] if np.all(span[1]>=a['test_min']) and np.all(span[0]<=a['test_max'])]
            if not relevant:continue
            for start in range(0,len(idx),100000):
                tri=xyz[idx[start:start+100000]]
                lo=tri.min(1);hi=tri.max(1)
                for area in relevant:
                    hits=np.logical_and((hi>=area['test_min']).all(1),(lo<=area['test_max']).all(1))
                    n=int(hits.sum())
                    if n:
                        d=result[area['id']]
                        key=f'{p} section {section}'
                        d[key]=d.get(key,0)+n
    return {'flat':project['flat'],'tested':[str(p) for p in against],'possible_conflicts':result}
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',type=Path)
    parser.add_argument('--against',type=Path,nargs='+',required=True)
    args=parser.parse_args()
    data=check(args.stage,args.against)
    print(json.dumps(data,indent=2))
    if any(data['possible_conflicts'].values()):raise SystemExit(2)
