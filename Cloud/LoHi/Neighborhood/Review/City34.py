"""Refresh only the relevant geometric and structural fields from Denver Open Data."""
import math, json
from urllib.parse import urlencode
from urllib.request import urlopen
from pathlib import Path
N=111320
E=N*math.cos(math.radians(39.76018))
def project(lon,lat):
    return [round((lon+105.0093008)*E,3),round((39.76018-lat)*N,3)]
def geo(x,y):
    return [-105.0093008+x/E,39.76018-y/N]
def query(name,layer,fields):
    q=dict(geometry=','.join(map(str,geo(-385,-446)+geo(-356,-456))),
           geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,
           outFields=fields,returnGeometry='true',f='json')
    url=f'https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_{name}_A/FeatureServer/{layer}/query?'+urlencode(q)
    result=json.load(urlopen(url, timeout=20))
    if result.get('exceededTransferLimit'):raise ValueError('Incomplete survey')
    return {'source':url,'records':[{**f['attributes'],'rings':[[project(*p) for p in ring] for ring in f['geometry']['rings']]} for f in result['features']]}
if __name__=='__main__':
    parcels=query('PARCELS',245,'SITUS_ADDRESS_LINE1,RES_ORIG_YEAR_BUILT,RES_ABOVE_GRADE_AREA')
    footprints=query('BUILDINGOUTLINES',111,'BUILDING_I,BLDG_HEIGH,GROUND_ELE')
    assert sorted(f['BUILDING_I'] for f in footprints['records'])==[50629,50689,50691]
    assert sorted(f['SITUS_ADDRESS_LINE1'].split()[0] for f in parcels['records'])==['2220','2232','2240','2242']
    data={'source':'City and County of Denver, Building Outlines 2022 and Parcels','units':'district metres east and south, building heights in feet','parcels':parcels,'outlines':footprints}
    print(json.dumps(data,indent=2))
