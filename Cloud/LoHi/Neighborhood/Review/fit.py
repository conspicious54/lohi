"""Compare horizontal areas in local metres. No inference of real street appearance."""
import json,sys
from pathlib import Path
from shapely.geometry import box,Polygon
from shapely.ops import unary_union
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import sections
base=Path(__file__).resolve().parent
data=json.loads((base/'city.json').read_text())
parcels={p['SITUS_ADDRESS_LINE1'].split()[0]:Polygon(p['rings'][0]) for p in data['parcels']['records']}
buildings={r['BUILDING_I']:Polygon(r['rings'][0]) for r in data['outlines']['records']}
reference={'2220':buildings[50691].intersection(parcels['2220']),'2232':buildings[50689],'pair':buildings[50629]}
def shape(file):
    _,vertices,faces=next(sections(file))
    xy=vertices['pos'][:,:2].astype('float64')*.01
    surfaces=[Polygon(xy[t]) for t in faces]
    return unary_union([r for r in surfaces if r.area>1e-5])
def compare(ref,model):
    return dict(reference_m2=round(ref.area,2),model_m2=round(model.area,2),
                overlap_m2=round(ref.intersection(model).area,2),
                overlap_over_union=round(ref.intersection(model).area/ref.union(model).area,5))
def scores():
    model={k:shape(base/'FlatStudy'/(k+'.hall')) for k in reference}
    region=unary_union(list(reference.values()))
    overview=unary_union(list(model.values()))
    old=box(-380.481,-457.724,-360.253,-439.075)
    return dict(measure='Projected shell triangles, including exterior steps, compared with municipal roof outlines. Shape 50691 clipped at the 2220 parcel split.',
                template=compare(region,old),study=compare(region,overview),buildings={k:compare(reference[k],v) for k,v in model.items()})
if __name__=='__main__':print(json.dumps(scores(),indent=2))
