"""Rebuild local product from archived ArcGIS source snapshots, offline."""
from pathlib import Path
import json, csv, math, collections
import shapely as sh
from shapely.geometry import shape, mapping
import numpy as np
from fetch import layers, D, BBOX

LON,LAT = -105.0093008,39.76018
E,N = 111320*math.cos(math.radians(LAT)),111320
Q = math.sqrt(.5)
def xy(lon,lat):
    return (lon-LON)*E,(LAT-lat)*N
def uv(x,y):
    return ((x-.402)-(y-205.975))*Q,((x-.402)+(y-205.975))*Q

extent=sh.box(*xy(BBOX[0],BBOX[3]),*xy(BBOX[2],BBOX[1]))
def read(layer):
    records=json.loads((D/(layer+'.geojson')).read_text())['features']
    assert len(records)==json.loads((D/(layer+'_metadata.json')).read_text())['features']
    for record in records:
        g=sh.transform(shape(record['geometry']),xy,interleaved=False)
        if not g.is_valid:g=sh.make_valid(g)
        g=g.intersection(extent)
        if not g.is_empty:
            yield record['properties'],g
def export(g):
    d=mapping(sh.set_precision(g,.001))
    def rounded(x):
        return [rounded(y) for y in x] if isinstance(x,(list,tuple)) else round(x,3)
    return [d['type'],rounded(d['coordinates'])]
def save_csv(name,rows):
    with open(name,'w',newline='',encoding='utf-8') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
def compact(d):
    return json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def save_json(name,data):
    Path(name).write_text(compact(data))
def summarize(records):
    return dict(records=len(records),species=len(set(r['species'] for r in records)),screened=sum(r['screen']=='review' for r in records),
        dates=collections.Counter((r['inventory_date'] or '?')[:4] for r in records),
        common=collections.Counter(r['species'] for r in records).most_common(12))

def build():
    data={k:list(read(k)) for k in layers}
    trees=data.pop('Trees')
    print('Input',len(trees),{k:len(v)for k,v in data.items()})
    water=sh.union_all([g for p,g in data['Water']])
    parks=sh.union_all([g for p,g in data['Parks']])
    streets=sh.union_all([g.buffer(dict(LOCAL=5,COLLECTOR=7,ARTERIAL=10).get(p['VOLCLASS'],7)) for p,g in data['Streets']])
    trails=sh.union_all([g.buffer(.1524*(p['WIDTH_FT'] or 12)) for p,g in data['Trails']])
    path_buffer=trails.buffer(2)
    masks=sh.union_all([water.buffer(3),streets,path_buffer])
    approved=[(p,g) for p,g in trees if p['CONDITION'] in ['Poor','Very Poor','Good','Fair','Excellent'] and not p['SPECIES_COMMON'].startswith(('_','ResCon'))]
    pts=np.array([g for p,g in approved])
    assert len(approved)==len(set(p['SITE_ID'] for p,g in approved))
    def within(poly):
        sh.prepare(poly)
        return sh.covers(poly,pts)
    park,river,street,trail=map(within,[parks,water.buffer(3),streets,path_buffer])
    close=sh.STRtree(pts).query(pts,predicate='dwithin',distance=2.0)
    neighbors=np.bincount(close[0],minlength=len(pts))-1
    rows=[]
    for i,(p,g) in enumerate(approved):
        x,y=g.x,g.y
        u,v=uv(x,y)
        flags=[label for test,label in [(not park[i],'outside_park'),(river[i],'water'),(street[i],'street'),(trail[i],'trail'),(neighbors[i]>0,'spacing'),(p['CONDITION'] in ('Very Poor','Poor'),'condition')] if test]
        row=dict(site_id=p['SITE_ID'],species=p['SPECIES_COMMON'],x=round(x,3),y=round(y,3),u=round(u,3),v=round(v,3),screen='hold' if flags else 'review',reasons='|'.join(flags),location=p['LOCATION_NAME'].strip(),botanical=p['SPECIES_BOTANIC'],diameter_class=p['DIAMETER'].strip(),condition=p['CONDITION'],inventory_date=p['INVENTORY_DATE'],lon=round(x/E+LON,8),lat=round(LAT-y/N,8))
        rows.append(row)
    cm=[r for r in rows if r['location']=='Commons Park']
    shortlist=[r for r in rows if r['screen']=='review']
    save_csv('Trees.csv',rows)
    save_csv('Commons.csv',cm)
    save_csv('Review.csv',shortlist)
    save_json('ReviewXY.json',[{k:r[k] for k in ['site_id','species','x','y']} for r in shortlist])
    # Inset habitat patches that retain recorded cover, excluding buffered alignments and tree bases.
    cut=sh.union_all([masks,sh.union_all(sh.buffer(pts[park],1.6,quad_segs=5))])
    patches=[]
    def polygon_parts(g):
        if g.geom_type=='Polygon':
            yield g
        elif hasattr(g,'geoms'):
            for part in g.geoms:yield from polygon_parts(part)
    for p,g in data['Land']:
        if not any(p[k] for k in ['VEGCOV_GRASS','VEGCOV_SHRUB','VEGCOV_FORB']):continue
        region=g.intersection(parks).buffer(-.5).difference(cut)
        for part in polygon_parts(sh.set_precision(region,.001)):
            if part.area>=12:
                patches.append(dict(land_id=p['OBJECTID'],park=p['LOCATION'],area_m2=round(part.area,2),**{k.lower():v for k,v in p.items() if k.startswith(('DOM','VEGCOV'))},xy=export(part)[1]))
    save_json('GroundXY.json',patches)
    print('Patches',len(patches),'CM',sum(p['park']=='Commons'for p in patches))
    report=dict(raw=len(trees),raw_commons=sum(p['LOCATION_NAME']=='Commons Park' for p,g in trees),
        all=summarize(rows),commons=summarize(cm),shortlist=summarize(shortlist),
        hold_reasons=collections.Counter(t for r in rows for t in r['reasons'].split('|') if t),
        parks_ground_pieces=collections.Counter(p['park'] for p in patches))
    Path('Summary.json').write_text(json.dumps(report,indent=2))
    print('Summary',report['all']['records'],report['commons'],len(shortlist))
    district={k:[dict(props=p,geom=export(g)) for p,g in v] for k,v in data.items()}
    save_json('DistrictXY.json',dict(units='m',axes=['east','south'],origin=[LON,LAT],layers=district))
    from alignment import make
    atlas=dict(bridge=make(),layers=district,keys=list(rows[0]),rows=[list(r.values())for r in rows],
               bounds=list(extent.bounds),patches=[p['xy']for p in patches],sources=[json.loads((D/(k+'_metadata.json')).read_text())['id'] for k in layers])
    if Path('template.html').exists():
        Path('Atlas.html').write_text(Path('template.html').read_text().replace('/*DATA*/',compact(atlas).replace('</','<\\/')))
if __name__=='__main__':build()
