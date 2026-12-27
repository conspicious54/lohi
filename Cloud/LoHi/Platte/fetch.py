"""Refresh the corridor using public City and County of Denver features. Requires Shapely 2."""
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
from urllib.parse import urlencode
from pathlib import Path
import math, json
import shapely as sh
from shapely.geometry import shape, mapping

E=111320*math.cos(math.radians(39.76018))
def xy(lon,lat): return (lon+105.0093008)*E,(39.76018-lat)*111320
def geo(x,y): return [-105.0093008+x/E,39.76018-y/111320]
base='https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_'
sources={
 'streets':('TRANS_STREET_L',145,'OBJECTID,FULLNAME,STATUS',"FULLNAME='PLATTE ST'"),
 'footprints':('PROP_BUILDINGOUTLINES_A',111,'OBJECTID,BUILDING_I,BLDG_HEIGH,GROUND_ELE,BLDG_TYPE','1=1'),
 'rei':('PROP_PARCELS_A',245,'SITUS_ADDRESS_LINE1',"SITUS_ADDRESS_LINE1='1416 PLATTE ST'"),
 'historic':('HIST_LANDMARKSTRUCTURE_P',69,'OBJECTID,LDMK_NUM,LDMK_NAME,AKA_NAME,ORD_YEAR,YEAR_BUILT',"LDMK_NUM=24"),
 'walks':('TRANS_SIDEWALKS_L',143,'OBJECTID,SIDEWALKTYPE,STREETNAME,Z_LEV,CROSSINGTYPE','1=1')}
def fetch(k):
    service,layer,fields,where=sources[k]
    q=dict(geometry=','.join(map(str,geo(-200,700)+geo(550,-120))),geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',outSR=4326,where=where,outFields=fields,orderByFields='OBJECTID ASC',geometryPrecision=8,returnGeometry='true',f='geojson')
    url=f'{base}{service}/FeatureServer/{layer}/query?'+urlencode(q)
    with urlopen(url,timeout=40) as stream: data=json.load(stream)
    if 'features' not in data or data.get('exceededTransferLimit') or data.get('properties',{}).get('exceededTransferLimit'):raise ValueError(str(data)[:200])
    records=[]
    for f in data['features']:
        g=sh.set_precision(sh.transform(shape(f['geometry']),xy,interleaved=False),.001)
        records.append((f['properties'],g))
    return (url,records)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool: layers=dict(zip(sources,pool.map(fetch,sources)))
    align=sh.line_merge(sh.union_all([g for p,g in layers['streets'][1]]))
    assert align.geom_type=='LineString' and len(layers['streets'][1])==4
    parcel=layers['rei'][1][0][1]
    result={'source':'City and County of Denver','coordinates':'district XY metres, east and south','queries':{},'layers':{}}
    for key,(url,records) in layers.items():
        result['queries'][key]=url
        out=[]
        for p,g in records:
            if key=='footprints' and g.distance(align)>45 and g.intersection(parcel).area<20: continue
            if key=='walks' and g.distance(align)>24 and not g.intersects(parcel):continue
            out.append(dict(props=p,geometry=mapping(g)))
        result['layers'][key]=out
        print(key,len(records),len(out))
    Path('Corridor.json').write_text(json.dumps(result,separators=(',',':')))
