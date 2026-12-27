"""Apply the Open Image Denoise RT filter when Cycles ships without it."""
import argparse
from pathlib import Path
from PIL import Image
import numpy as np
import oidn

def finish(src, dst):
    pixels=np.asarray(Image.open(src).convert('RGB'),dtype=np.float32)/255.
    pixels=np.ascontiguousarray(pixels**2.2)
    result=np.empty_like(pixels)
    h,w,_=pixels.shape
    device=oidn.NewDevice()
    oidn.CommitDevice(device)
    filt=oidn.NewFilter(device,'RT')
    try:
        for name,data in [('color',pixels),('output',result)]:
            oidn.SetSharedFilterImage(filt,name,data,oidn.FORMAT_FLOAT3,w,h)
        oidn.CommitFilter(filt)
        oidn.ExecuteFilter(filt)
        error=oidn.GetDeviceError(device)
        if error or not np.isfinite(result).all():raise ValueError(f'RT filter failed {error}')
        if src.resolve()==dst.resolve():raise ValueError("Use different input and output files")
        Image.fromarray(np.rint(255*np.clip(result,0,1)**(1/2.2)).astype(np.uint8)).save(dst)
    finally:
        oidn.ReleaseFilter(filt)
        oidn.ReleaseDevice(device)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    finish(a.input,a.output)
