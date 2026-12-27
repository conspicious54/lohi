"""Verify that the candidate only reorders triangle corners in the detail layer."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Pipeline'))
from hall import sections, inspect, commons

def compare(before,after):
    original=list(sections(before))
    candidate=list(sections(after))
    assert len(original)==len(candidate)==3
    assert [d['opposed_normals'] for d in inspect(before)]==[0,0,8]
    assert all(not d['degenerate'] and not d['opposed_normals'] for d in inspect(after))
    for (i,a,x),(j,b,y) in zip(original,candidate):
        assert i==j and np.array_equal(x,y)
        if i<2:
            assert a.tobytes()==b.tobytes()
            continue
        assert len(a)==len(b)
        changed=np.where(np.any(a[x]!=b[y],axis=1))[0]
        assert len(changed)==8
        assert np.array_equal(a[x[changed]][:,[0,2,1]],b[y[changed]])
        xyz=a[x[changed]]['pos'].mean(axis=1,dtype=float)/100
        positions=commons(xyz)
        assert np.all(np.isclose(positions[:,1,None],[156.31,156.345],atol=.0001,rtol=0).any(axis=1))
        print("Reversed corner order, zero-based detail triangle IDs",changed.tolist())
        print("Original packed vertices, attributes and collision preserved")
if __name__=='__main__':compare(*sys.argv[1:])
