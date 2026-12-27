"""Highland local metres to the district. Optional check against Survey/fetch.py output."""
import json
import math
from pathlib import Path
import sys

# City and County of Denver. End faces of D-04-BOST-060, WGS84 lon/lat,
# and the two crossing segments from Street Centerlines. See README for terms.
FACES = (
    ((-105.00920816, 39.75828938), (-105.00924241, 39.75826906)),
    ((-105.00834851, 39.75769512), (-105.00843231, 39.75763114)),
)
I25 = {
    345670: ((-105.00905050, 39.75802479), (-105.00797419, 39.75879403)),
    340844: ((-105.00898478, 39.75785243), (-105.00777110, 39.75872551)),
}
LENGTH, WIDTH = 321 * 0.3048, 12 * 0.3048


def district(lon, lat):
    return ((lon + 105.0093008) * 111320 * math.cos(math.radians(39.76018)),
            (39.76018 - lat) * 111320)


def midpoint(a, b):
    return tuple((x + y) / 2 for x, y in zip(a, b))


WEST, EAST = [midpoint(district(*a), district(*b)) for a, b in FACES]
ORIGIN = midpoint(WEST, EAST)
ANGLE = math.atan2(EAST[1] - WEST[1], EAST[0] - WEST[0])
C, S = math.cos(ANGLE), math.sin(ANGLE)


def xy(station, left=0):
    return ORIGIN[0] + C * station + S * left, ORIGIN[1] + S * station - C * left


def local(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return C * dx + S * dy, S * dx - C * dy


def check_snapshot(folder):
    def features(layer):
        data = json.loads((folder / (layer + '.geojson')).read_text())
        return {f['properties']['OBJECTID']: f for f in data['features']}

    bridge = features('Bridges')[441]
    p = bridge['properties']
    assert (p['STRUCTURE_NUM'], p['LENGTH_FT'], p['WIDTH_FT']) == ('D-04-BOST-060', 321, 12)
    ring = bridge['geometry']['coordinates'][0]
    streets = features('Streets')

    def has_segment(points, ends):
        return any(max(math.dist(p1, p2) for p1, p2 in zip(pair, ends)) < 1e-7
                   for a, b in zip(points, points[1:]) for pair in ((a, b), (b, a)))

    for face in FACES:
        assert has_segment(ring, face)
    for oid, segment in I25.items():
        assert streets[oid]['properties']['FULLNAME'] == 'INTERSTATE 25'
        assert has_segment(streets[oid]['geometry']['coordinates'], segment)
    print('Matched both end faces and both I-25 segments in the supplied survey.')


def check():
    if not __debug__:
        raise RuntimeError('Run without Python optimization')
    distance = math.dist(WEST, EAST)
    assert abs(distance - 99.035) < 0.002
    assert math.dist(xy(-LENGTH / 2), (6.893, 212.008)) < 0.005
    assert math.dist(xy(LENGTH / 2), (77.476, 279.764)) < 0.005
    print(f'District center {ORIGIN}, axis {math.degrees(ANGLE):.5f} deg south of east')
    print(f'End midpoint distance {distance:.3f} m, length residual {distance - LENGTH:+.3f} m')
    for oid, (a, b) in I25.items():
        x, y = local(*district(*a))
        u, v = local(*district(*b))
        assert y * v < 0
        station = x + (u - x) * y / (y - v)
        assert -LENGTH / 2 < station < LENGTH / 2
        assert abs(station - {345670: -18.540, 340844: -0.695}[oid]) < 0.002
        print(f'I-25 {oid} intersects at station {station:.3f} m')


if __name__ == '__main__':
    check()
    if len(sys.argv) == 2:
        check_snapshot(Path(sys.argv[1]))
