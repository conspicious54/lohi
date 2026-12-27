"""Refresh the three venue outline records, no private project path needed."""
import json, urllib.parse, urllib.request, math
from pathlib import Path
base='https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/query'
q=dict(f='json',where='OBJECTID IN (2239739,2239740,2239741)',outFields='OBJECTID,BLDG_HEIGH',outSR=4326)
url=base+'?'+urllib.parse.urlencode(q)
d=json.load(urllib.request.urlopen(url,timeout=15))['features']
anchor=(-104.93986439,39.707674257)
def point(x,y):return [round((x-anchor[0])*111320*math.cos(math.radians(anchor[1])),3),round((anchor[1]-y)*111320,3)]
out={}
for f in d:
 p=f['attributes'];ring=[point(*t[:2])for t in f['geometry']['rings'][0]]
 out[p['OBJECTID']]=dict(raw_height=p['BLDG_HEIGH'],outline_xy_m=ring)
assert sorted(out)==[2239739,2239740,2239741]
Path('Evidence.json').write_text(json.dumps(dict(source=url,origin_lon_lat=anchor,axes='east, south',features=out),indent=2))
