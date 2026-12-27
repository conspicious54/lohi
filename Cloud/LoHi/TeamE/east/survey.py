"""Optional private input for the skyline study. Run with an output path outside Git."""
import argparse
import json
from math import cos, radians
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

URL = ('https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/'
       'ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/query?')
BOX = '-105.013,39.735,-104.977,39.764'
EAST = 111320 * cos(radians(39.76018))


def district(x, y):
    return [round((x + 105.0093008) * EAST, 3), round((39.76018 - y) * 111320, 3)]


def fetch():
    params = dict(geometry=BOX, geometryType='esriGeometryEnvelope', inSR=4326,
                  outSR=4326, outFields='OBJECTID,BUILDING_I,BLDG_HEIGH,GROUND_ELE',
                  returnGeometry='true', orderByFields='OBJECTID', resultRecordCount=1500, f='json')
    rows = []
    while True:
        with urlopen(URL + urlencode(dict(params, resultOffset=len(rows))), timeout=60) as f:
            page = json.load(f)
        if 'error' in page or not page.get('features'):
            raise ValueError(page.get('error', 'Empty survey page'))
        for feature in page['features']:
            rings = [[district(*p) for p in ring] for ring in feature['geometry']['rings']]
            rows.append(dict(feature['attributes'], rings=rings))
        if not page.get('exceededTransferLimit'):
            break
    ids = [row['OBJECTID'] for row in rows]
    if ids != sorted(set(ids)):
        raise ValueError('Survey pagination changed')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    data = fetch()
    with args.out.open('x') as f:
        json.dump(data, f)
    print(len(data), 'City and County of Denver roof records')
