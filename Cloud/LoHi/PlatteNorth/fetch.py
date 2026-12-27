"""Optional public-record refresh. Build from the bundled snapshot for repeatable results."""
import argparse
import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import shapely as sh
from shapely.geometry import mapping, shape

CITY='https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_'
USGS='https://services5.arcgis.com/7weheFjxuNkGGiZi/arcgis/rest/services/National_Hydrography_Dataset_Plus_High_Resolution/FeatureServer/1'
LAYERS={
    'roads':('TRANS_STREET_L',145,'FULLNAME,STATUS,VOLCLASS'),
    'buildings':('PROP_BUILDINGOUTLINES_A',111,'BUILDING_I,BLDG_HEIGH,GROUND_ELE'),
    'bridges':('TRANS_BRIDGE_A',129,'BRIDGE_NAM,PRIMARY_ON,WIDTH_FT,LENGTH_FT'),
    'trails':('TRANS_PARKTRAILSWALKS_L',140,'TRAIL_NAME,WIDTH_FT'),
    'water':('',1,'gnis_name,ftype')
}
ROUTES={
    'Rockmont':[344009,340061,338691,337842,339472],
    '19th':[360984],
    '20th eastbound':[338566],
    '20th westbound':[340478],
    'Little Raven':[359396,356527,351458]
}
EAST=111320*math.cos(math.radians(39.76018))
def geo(x,y):
    return (-105.0093008+x/EAST,39.76018-y/111320)
def xy(lon,lat):
    return (lon+105.0093008)*EAST,(39.76018-lat)*111320
def query(key):
    name,layer,cols=LAYERS[key]
    base=USGS if key=='water' else f'{CITY}{name}/FeatureServer/{layer}'
    args=dict(geometry=','.join(map(str,geo(290,285)+geo(880,-450))),
              geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',
              where='1=1',outSR=4326,outFields='OBJECTID,'+cols,orderByFields='OBJECTID ASC',
              geometryPrecision=8,returnGeometry='true',f='geojson')
    url=base+'/query?'+urlencode(args)
    with urlopen(url,timeout=40) as stream:
        d=json.load(stream)
    if not d.get('features') or d.get('exceededTransferLimit') or d.get('properties',{}).get('exceededTransferLimit'):
        raise ValueError((key,str(d)[:200]))
    records=[]
    for row in d['features']:
        p=row['properties']
        g=sh.set_precision(sh.transform(shape(row['geometry']),xy,interleaved=False),.001)
        records.append((p,g))
    return url,records

def select(data,base):
    old=base['layers']['footprints']
    excluded={r['props']['BUILDING_I'] for r in old}
    occupied=sh.union_all([shape(r['geometry']) for r in old])
    road_ids={i for ids in ROUTES.values() for i in ids}
    roads={p['OBJECTID']:g for p,g in data['roads'][1] if p['OBJECTID'] in road_ids}
    if set(roads)!=road_ids:
        raise ValueError('Road identifiers changed. Inspect approach joins.')
    align=sh.union_all(list(roads.values()))
    out={}
    for key,(_,items) in data.items():
        rows=[]
        for p,g in items:
            if key=='roads':
                if p['OBJECTID'] not in road_ids:
                    continue
            elif key=='buildings':
                if p['BUILDING_I'] in excluded or align.distance(g)>110:
                    continue
                if occupied.intersection(g).area>.001:
                    raise ValueError('Footprint overlaps an existing block')
            elif key=='water':
                g=sh.set_precision(g.intersection(sh.box(300,-440,875,280)),.001)
                if g.is_empty:
                    continue
            elif key=='bridges':
                if align.distance(g)>8:
                    continue
            elif key=='trails':
                if align.distance(g)>40:
                    continue
            rows.append(dict(props=p,geometry=mapping(g)))
        out[key]=rows
    return dict(source='City and County of Denver / USGS NHDPlus HR',
            date_utc=datetime.now(timezone.utc).date().isoformat(),
            axes='district XY metres, east and south',origin=[-105.0093008,39.76018],
            routes=ROUTES,queries={k:u for k,(u,_) in data.items()},layers=out)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('base',type=Path,help='Platte/Corridor.json')
    cli.add_argument('out',type=Path,help='Fresh snapshot file')
    args=cli.parse_args()
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=dict(zip(LAYERS,pool.map(query,LAYERS)))
    filtered=select(data,json.loads(args.base.read_text(encoding='utf8')))
    with args.out.open('x',encoding='utf8') as f:
        json.dump(filtered,f,separators=(',',':'),allow_nan=False)
    for k,v in filtered['layers'].items():
        print(k,len(v))
