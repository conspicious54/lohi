"""Read the survey window of four public USGS one-metre DEM tiles."""
from concurrent.futures import ThreadPoolExecutor
import argparse, io, json, time
from pathlib import Path
import urllib.request
import numpy as np
import tifffile

BASE = 'https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/CO_DRCOG_2020_B20/TIFF/'
IDS = {'49y440':'620de525d34e6c7e83baa064','49y441':'620de524d34e6c7e83baa062',
       '50y440':'620de50fd34e6c7e83baa04a','50y441':'620de50ed34e6c7e83baa048'}
X0,Y0,X1,Y1=497700,4398600,501100,4402400

def block(url,a,b,tag=None):
    headers={'Range':f'bytes={a}-{b-1}','Accept-Encoding':'identity'}
    if tag: headers['If-Match']=tag
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=35) as r:
                if r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {a}-{b-1}/'):
                    raise ValueError('Server did not return the requested window')
                if tag and r.headers.get('ETag')!=tag:
                    raise ValueError('Tile version changed')
                buf=r.read(b-a+1)
                if len(buf)!=b-a: raise ValueError('Short window')
                return buf,r.headers['ETag']
        except OSError:
            if i==2: raise
            time.sleep(1+i)

def tile(name,grid):
    e,n=[int(x)*10000 for x in name.split('y')]
    url=BASE+'USGS_1M_13_x'+name+'_CO_DRCOG_2020_B20.tif'
    header,tag=block(url,0,16384)
    with tifffile.TiffFile(io.BytesIO(header)) as f:
        page=f.pages[0]
        ox,oy=page.tags[33922].value[3:5]
        if (abs(ox-e+6)>.001 or abs(oy-n-6)>.001 or page.shape!=(10012,10012)
            or page.tags[33550].value[:2]!=(1.,1.) or 26913 not in page.tags[34735].value
            or not page.is_tiled or page.dtype!=np.float32):
            raise ValueError('Unexpected projection, raster alignment or resolution')
        ox,oy=round(ox), round(oy)
        left,right=max(e,X0),min(e+10000,X1)
        bottom,top=max(n-10000,Y0),min(n,Y1)
        w,h=page.tilewidth,page.tilelength
        columns=(page.imagewidth+w-1)//w
        rows=range((oy-top)//h,(oy-bottom-1)//h+1)
        cols=range((left-ox)//w,(right-ox-1)//w+1)
        decode=page.decode
        for row in rows:
            lo=row*columns+cols.start
            last=row*columns+cols.stop-1
            begin=page.dataoffsets[lo]
            end=page.dataoffsets[last]+page.databytecounts[last]
            buf,_=block(url,begin,end,tag)
            for col in cols:
                i=row*columns+col
                at=page.dataoffsets[i]-begin
                raw=buf[at:at+page.databytecounts[i]]
                data=decode(raw,i)[0][0,:,:,0]
                x=ox+col*w
                y=oy-row*h
                l,r=max(x,left),min(x+w,right)
                b,t=max(y-h,bottom),min(y,top)
                grid[Y1-t:Y1-b,l-X0:r-X0]=data[y-t:y-b,l-x:r-x]
    print(name,len(cols)*len(rows),'blocks',flush=True)
    return dict(url=url,sourceId=IDS[name],etag=tag)

def main(out):
    # The six-pixel collars are excluded, so the four threads write disjoint slices.
    grid=np.full((Y1-Y0,X1-X0),np.nan,dtype=np.float32)
    with ThreadPoolExecutor(4) as pool:
        meta=list(pool.map(lambda k:tile(k,grid),IDS))
    if not np.isfinite(grid).all() or grid.min()<1400 or grid.max()>1800:
        raise ValueError('Missing or unexpected elevations')
    with out.open('xb') as stream:
        np.savez_compressed(stream,grid=grid,extent=[X0,Y0,X1,Y1],crs=26913,sources=json.dumps(meta))
    print(grid.shape,grid.min(),grid.max())
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    main(ap.parse_args().out)
