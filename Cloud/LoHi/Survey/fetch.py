"""Fetch Denver data for the same bounding box. Run from this folder. Python 3.10+."""
import json,urllib.request as u,urllib.parse as p,time,datetime as dt
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
BBOX=(-105.026,39.738,-104.988,39.771)
layers={
"Trees":("f90e355dd3874744a25c30fd2ddfd45b",241,"SITE_ID,SPECIES_COMMON,SPECIES_BOTANIC,DIAMETER,STEMS,CONDITION,LOCATION_NAME,INVENTORY_DATE"),
"Trails":("8f9ab04f80024198aa74457014d803bd",140,"LOCATION,TRAIL_NAME,TYPE_CLASS,SURFACE_TYPE,WIDTH_FT"),
"Land":("21e0b05bf43f4121a765cedf76a1d1bd",418,"LOCATION,LANDSCAPE_TYP,HAB_TYPE,IRRIGATION,VEGCOV_TREE,VEGCOV_SHRUB,VEGCOV_FORB,VEGCOV_GRASS,DOMTREE1,DOMSHRUB1,DOMFORB1,DOMGRASS1,BANKMATERIAL,Mapping_Yr"),
"Parks":("e752556524024fbfac700b35f33c0f2c",87,"LOCATION,FORMAL_NAME,PARK_CLASS"),
"Streets":("8174a75527d0464fa49d24be32646bb1",145,"FULLNAME,VOLCLASS,STATUS"),
"Water":("6a3599fc36c145e796b2d647f4532fb7",1,"gnis_name,ftype,fcode"),
"Bridges":("3baa7e654681491e9612d7e398ad9915",129,"STRUCTURE_NUM,BRIDGE_NAM,YEARBUILT,PRIMARY_ON,STRUCTURE_TYPE,LENGTH_FT,WIDTH_FT"),
}
D=Path('Source')
def get(url,**params):
 for tries in range(4):
  try:
   req=u.Request(url+'?'+p.urlencode(params))
   resp=json.load(u.urlopen(req,timeout=24))
   if 'error' in resp:raise ValueError(resp['error'])
   return resp
  except Exception:
   if tries==3:raise
   time.sleep(tries+1)
def download(k):
 id,n,fields=layers[k]
 meta=get('https://www.arcgis.com/sharing/rest/content/items/'+id,f='json')
 url=meta['url'].split('/FeatureServer')[0]+'/FeatureServer/'+str(n)
 layer=get(url,f='json')
 base=dict(geometry=','.join(map(str,BBOX)),geometryType='esriGeometryEnvelope',inSR=4326,spatialRel='esriSpatialRelIntersects',where='1=1')
 count=get(url+'/query',f='json',**base,returnCountOnly='true')['count']
 print(k,'expected',count)
 fs=[]
 while len(fs)<count:
  batch=get(url+'/query',f='geojson',**base,outSR=4326,outFields='OBJECTID,'+fields,orderByFields='OBJECTID ASC',geometryPrecision=8,returnGeometry='true',resultOffset=len(fs),resultRecordCount=1500)
  assert batch.get('features'),k
  fs+=batch['features']
 assert len(fs)==count==len({x['properties']['OBJECTID'] for x in fs}),k
 m={fld:meta.get(fld) for fld in ['id','url','title','licenseInfo','accessInformation','modified']}
 m.update(layer=url,queried=dt.datetime.now(dt.timezone.utc).isoformat(),bbox=BBOX,features=count,domains={fld['name']:fld['domain']['codedValues'] for fld in layer['fields'] if fld['name'] in fields.split(',') and fld.get('domain') and 'codedValues' in fld['domain']})
 (D/(k+'.geojson')).write_text(json.dumps({'type':'FeatureCollection','features':fs},ensure_ascii=False,separators=(',',':')))
 (D/(k+'_metadata.json')).write_text(json.dumps(m,ensure_ascii=False,indent=2))
 print(k,'saved',count)
if __name__=='__main__':
 import sys
 D.mkdir(exist_ok=True)
 with ThreadPoolExecutor(4) as pool:list(pool.map(download,sys.argv[1:] or layers))
