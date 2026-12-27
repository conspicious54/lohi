"""Check roof coverage offline. Add --city to compare live Denver outlines."""
import argparse
import json
import math
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely import Polygon, union_all

from plans import TOWERS, perimeter

LAYER = ('https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/'
         'ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111')
# See Neighborhood/Review/City34.py. No additional rotation or grid correction.
WEST, NORTH = -105.0093008, 39.76018
LAT = 111320
LON = LAT * math.cos(math.radians(NORTH))


def neighbors(bounds):
    x0, y0, x1, y1 = bounds
    box = [WEST + (x0-2)/LON, NORTH - (y1+2)/LAT, WEST + (x1+2)/LON, NORTH - (y0-2)/LAT]
    query = urlencode(dict(geometry=','.join(map(str, box)), geometryType='esriGeometryEnvelope',
                           inSR=4326, outSR=4326, returnGeometry='true', f='json',
                           outFields='OBJECTID,BUILDING_I,BLDG_HEIGH,GROUND_ELE'))
    with urlopen(LAYER + '/query?' + query, timeout=30) as response:
        data = json.load(response)
    assert not data.get('exceededTransferLimit') and 'features' in data
    for feature in data['features']:
        rings = [[((x-WEST)*LON, (NORTH-y)*LAT) for x, y in ring]
                 for ring in feature['geometry']['rings']]
        yield feature['attributes'], Polygon(rings[0], rings[1:])


def check(tower, city):
    def polygon(loop):
        p = Polygon([tower.corners[i] for i in loop])
        assert p.is_valid and p.exterior.is_ccw
        return p

    roofs = [(key, h, polygon(loop)) for key, h, loop in tower.roofs]
    footprint = polygon(perimeter(tower, 0))
    assert abs(sum(p.area for _, _, p in roofs) - footprint.area) < 1e-6
    for _, high, _ in roofs:
        layer = polygon(perimeter(tower, high))
        assert layer.equals(union_all([p for _, h, p in roofs if h >= high]))
    print(f'Roof sections {len(roofs)}, {footprint.area:.2f} m², top {max(h for _, h, _ in roofs)} m')
    if not city:
        return

    targets = {oid for oid, _, _ in roofs}
    measured = {}
    adjacent = []
    for record, p in neighbors(footprint.bounds):
        oid = record['OBJECTID']
        if oid not in targets:
            adjacent.append(p)
            continue
        assert record['BUILDING_I'] == tower.building_id and record['GROUND_ELE'] == tower.ground_ft
        selected = [(h, q) for key, h, q in roofs if key == oid]
        assert abs(min(h for h, _ in selected) - 0.3048 * record['BLDG_HEIGH']) < 1.3
        q = union_all([shape for _, shape in selected])
        assert q.intersection(p).area / q.union(p).area > 0.94
        measured[oid] = p
    assert set(measured) == targets
    ref = union_all(list(measured.values()))
    fit = footprint.intersection(ref).area / footprint.union(ref).area
    assert fit > 0.98
    # Near piers stand 7 cm proud. An 8 cm buffer covers even their free edges.
    assert all(footprint.buffer(0.08).disjoint(p) for p in adjacent)
    print(f'{fit:.2%} plan IoU, {len(adjacent)} retained outline parts clear')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--city', action='store_true')
    args = parser.parse_args()
    for name, tower in TOWERS.items():
        print(name)
        check(tower, args.city)
