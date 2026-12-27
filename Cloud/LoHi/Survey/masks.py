"""Encode reference-only cover percentages on local XY grids. No Z or game surfaces."""
from pathlib import Path
from PIL import Image
import numpy as np
import json
from shapely.geometry import Polygon
from shapely import contains_xy,prepare

# Upper left XY outer edges (metres), pixel side (metres), raster pixels per side.
targets={'Corridor':(-1792,-1408,1,4096),'Commons':(-128,-160,.25,4096)}
def bake():
    output=Path('Masks')
    output.mkdir(exist_ok=True)
    patches=json.load(open('GroundXY.json'))
    summary={}
    for tag,(ox,oy,step,n) in targets.items():
        a=np.zeros((n,n,3),np.uint8)
        for r in patches:
            p=Polygon(r['xy'][0],r['xy'][1:])
            prepare(p)
            x0,y0,x1,y1=p.bounds
            i=max(int((x0-ox)//step),0)
            j=max(int((y0-oy)//step),0)
            k=min(int((x1-ox)//step)+1,n)
            l=min(int((y1-oy)//step)+1,n)
            if i>=k or j>=l:continue
            x=ox+(np.arange(i,k)+.5)*step
            y=oy+(np.arange(j,l)+.5)*step
            hit=contains_xy(p,x[None,:],y[:,None])
            sub=a[j:l,i:k]
            cover=np.array([round(255*r['vegcov_'+s]/100) for s in ['grass','shrub','forb']],np.uint8)
            sub[hit]=np.maximum(sub[hit],cover)
        file=output/(tag+'.png')
        Image.fromarray(a).save(file,compress_level=6)
        check=np.asarray(Image.open(file))
        assert np.array_equal(check,a)
        summary[tag]=dict(x_min=ox,y_min=oy,x_max=ox+n*step,y_max=oy+n*step,meters_per_pixel=step,pixels=n,
                   channels=['grass','shrub','forb'],nonzero_texels=[int(np.count_nonzero(c))for c in np.moveaxis(a,2,0)])
        print(tag,summary[tag])
    (output/'Grids.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':bake()
