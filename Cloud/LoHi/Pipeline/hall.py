"""Read a LoHiAvanti StreetData asset using Blender's included numpy or CPython."""
from pathlib import Path
import argparse, json, struct
import numpy as np

VERTEX=np.dtype([("pos","<f4",3),("norm","<f4",3),("uv","<f4",2),("rgb","u1",3)])
assert VERTEX.itemsize==35

def sections(path):
    with Path(path).open('rb') as file:
        def read(n):
            chunk=file.read(n)
            if len(chunk)!=n:
                raise ValueError(f'{path}: truncated file at byte {file.tell()}')
            return chunk
        size=Path(path).stat().st_size
        count,=struct.unpack('<I',read(4))
        if not 1<=count<=64: raise ValueError(f'{path}: invalid section count {count}')
        for section in range(count):
            n,m=struct.unpack('<II',read(8))
            if not n or not m or m%3 or 35*n+4*m>size-file.tell():
                raise ValueError(f'{path} section {section}: invalid size {n}, {m}')
            vertices=np.fromfile(file,VERTEX,n)
            faces=np.fromfile(file,'<u4',m).reshape((-1,3))
            if len(faces)*3!=m or len(vertices)!=n or faces.max()>=n:
                raise ValueError(f'{path} section {section}: index outside mesh')
            if any(not np.isfinite(vertices[f]).all() for f in ('pos','norm','uv')):
                raise ValueError(f'{path} section {section}: non-finite attribute')
            yield section, vertices, faces
        if file.read(1): raise ValueError(f'{path}: unexpected trailing bytes')

def commons(pos):
    x,y,z=pos.T
    return np.column_stack(((x-y+205.573)*2**-.5,(x+y-206.377)*2**-.5,z))

def inspect(path):
    result=[]
    for i,v,f in sections(path):
        p=v['pos'].astype('f8')*.01
        zero=wrong=0
        min_area=float('inf')
        for start in range(0,len(f),100000):
            rows=f[start:start+100000]
            a,b,c=p[rows].transpose(1,0,2)
            # Project indices are clockwise when viewed along a face normal in XYZ.
            normal=np.cross(c-a,b-a)
            area=np.linalg.norm(normal,axis=1)*.5
            min_area=min(min_area,area.min())
            zero+=int((area<1e-10).sum())
            wrong+=int(((normal*v['norm'][rows[:,0]]).sum(axis=1)<-1e-10).sum())
        result.append(dict(section=i,vertices=len(v),triangles=len(f),degenerate=zero,
                           opposed_normals=wrong,min_area_m2=float(min_area),
                           min_xyz=p.min(axis=0).round(5).tolist(),max_xyz=p.max(axis=0).round(5).tolist()))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets',nargs='+',type=Path)
    parser.add_argument('--strict',action='store_true',help='Fail for zero area or reversed normals.')
    args=parser.parse_args()
    data={str(p):inspect(p) for p in args.assets}
    print(json.dumps(data,indent=2))
    if args.strict and any(r['degenerate'] or r['opposed_normals'] for t in data.values() for r in t):
        raise SystemExit(1)
