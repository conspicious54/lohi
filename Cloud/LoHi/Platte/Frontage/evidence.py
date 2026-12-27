"""Optional online refresh of five public parcel references. The model builds offline."""
import argparse
import json
import sys
from pathlib import Path
import shapely as sh
from shapely.geometry import shape
from frontage import PROFILES

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--corridor',type=Path,default=root.parent)
args=p.parse_args()
sys.path.insert(0,str(args.corridor))
import fetch

records=json.loads((args.corridor/'Corridor.json').read_text())['layers']['footprints']
lots={1054728:'2401 15TH ST',1054515:'1537 PLATTE ST',1054230:'1549 PLATTE ST',
      1054300:'1553 PLATTE ST',1054514:'1615 PLATTE ST'}
fetch.sources['frontage']=('PROP_PARCELS_A',245,'OBJECTID,SITUS_ADDRESS_LINE1',
                           'OBJECTID IN ('+','.join(map(str,lots))+')')
url,rows=fetch.fetch('frontage')
assert {p['OBJECTID']:p['SITUS_ADDRESS_LINE1'] for p,g in rows}==lots,'review changed city parcel records'
result={}
for item in records:
    key=item['props']['OBJECTID']
    if key not in PROFILES:
        continue
    polygon=shape(item['geometry'])
    shares=[]
    for props, parcel in rows:
        overlap=polygon.intersection(parcel).area
        if overlap>2:
            shares.append(dict(parcel=props['OBJECTID'],address=props['SITUS_ADDRESS_LINE1'],
                               percentOfFootprint=round(100*overlap/polygon.area,2)))
    assert sum(r['percentOfFootprint'] for r in shares)>97,'review footprint-to-address match'
    result[key]=shares
assert set(result)==set(PROFILES)
(root/'Parcels.json').write_text(json.dumps(dict(query=url,buildings=result),indent=2)+'\n')
print(result)
