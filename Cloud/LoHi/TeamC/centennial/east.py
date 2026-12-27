"""East bank inputs. District XY metres, south positive. Elevations are a fitted study."""
import json
import math
from collections import Counter
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
from PIL import Image
import shapely as sh
from shapely.geometry import LineString, Point, shape
from shapely.ops import substring

LON, LAT = -105.0093008, 39.76018
E, N = 111320 * math.cos(math.radians(LAT)), 111320
X0, Y0, NX, NY = -690, 635, 900, 1350
DATUM = 1580
GARDEN = """
385 469 470 471 472 474 475 476 477 478 479 480 481 482 483 484 485 486 487
488 489 490 491 492 493 494 495 496 818 819 820 821 823 824 825 830 835 836
837 838 840 843 910 913 915 916 1699 1700 1701 1702 1703 1704 1705 1706
1707 1708 1709 1710 1711 1712 1713 1714 1715 1716 1717 1718 1719 1941
1942 1943 1944 1945 1946 2050 2051 2052 2053 2054 2055 2056 2057 2058
2059 2060 2061 2062 2063 2064 2065
""".split()
THROUGH = "-6189a -918 917 914 473 3544a 3544b 3544d 3544e 3544f"
WALKS = {
    "upper": THROUGH,
    "lower": THROUGH.replace("3544b", "3544c"),
    "gardens": "-916 -840 -487 486 1700 -1702 1701 -471 -476 478 -1712 -385 1706 469",
    "parterre": "-1943 -2053 2055 -913 -910 -838 -823 821 -1944 -1710 -470 -1702 1701 -471 -476 478 -1712",
    "north entrance": "-916 915",
    "north approach": "-3543 3542",
    "south approach": "3545 3542",
}


def download(path):
    coords = (LON + X0/E, LAT - (Y0+NY)/N, LON + (X0+NX)/E, LAT - Y0/N)
    params = dict(bbox=','.join(f'{v:.9f}' for v in coords), bboxSR=4326,
                  imageSR=4326, size=f'{NX},{NY}', format='tiff', pixelType='F32',
                  interpolation='RSP_BilinearInterpolation', adjustAspectRatio='false', f='image')
    service = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
    with urlopen(service + '?' + urlencode(params), timeout=120) as response:
        data = response.read()
    with path.open('xb') as output:
        output.write(data)


def load_dem(path):
    with Image.open(path) as image:
        assert image.mode == "F" and image.size == (NX, NY)
        lon, lat = image.tag_v2[33922][3:5]
        dx, dy = image.tag_v2[33550][:2]
        assert abs((lon-LON)*E-X0) < .001 and abs((LAT-lat)*N-Y0) < .001
        assert abs(dx*E-1) < 1e-5 and abs(dy*N-1) < 1e-5
        dem = np.asarray(image, float) - DATUM
        assert np.isfinite(dem).all() and dem.min() > -20 and dem.max() < 60
        return dem


def layer(survey, name):
    return {r['props']['OBJECTID']: (r['props'], shape(dict(type=r['geom'][0], coordinates=r['geom'][1])))
            for r in survey['layers'][name]}


class East:
    def __init__(self, survey, extract):
        district = json.loads((survey/'DistrictXY.json').read_text())
        assert district['axes'] == ['east', 'south'] and district['units'] == 'm'
        assert district['origin'] == [LON, LAT]
        self.trees = json.loads((survey/'ReviewXY.json').read_text())
        self.land = layer(district, 'Land')
        self.water = layer(district, 'Water')[7153282][1]
        self.parks = sh.union_all([g for i, (_, g) in layer(district, 'Parks').items()
                                   if i in (3, 29187)])
        self.bridges = {k: g for k, (_, g) in layer(district, 'Bridges').items()}
        self.decks = self.bridges[276] | self.bridges[707]
        self.roads = layer(district, 'Streets')
        self.trails = layer(district, 'Trails')
        south = json.loads(extract.read_text())
        assert south['routes']['east']['sequence'][1:11] == THROUGH.split()
        assert south['routes']['east_outer']['sequence'][7] == '3544c'
        assert all(not gap['enabled'] for gap in south['gaps'])
        self.lines, self.radius, self.surface = {}, {}, {}
        for k in (THROUGH + ' 3544c 3542 3543 3545').split() + GARDEN:
            k = k.lstrip('-')
            if k in GARDEN:
                props, line = self.trails[int(k)]
                assert props['LOCATION'] == 'Centennial Park'
            else:
                piece = south['lines'][k]
                props, source = self.trails[piece['id']]
                line = LineString(piece['xy'])
                assert source.buffer(.002).covers(line)
                assert piece['width_ft'] == props['WIDTH_FT'] and piece['surface'] == props['SURFACE_TYPE']
            if k == '3544f':
                # Stop before the Broncos deck. A square pavement end also clears its oblique edge.
                hit = line.intersection(self.bridges[707])
                assert hit.geom_type == 'LineString' and 42 < hit.length < 42.2
                line = substring(line, 0, line.project(Point(hit.coords[0])) - .5)
            self.lines[k] = line
            self.radius[k] = props['WIDTH_FT'] * .1524
            self.surface[k] = props['SURFACE_TYPE']
        self.ends = Counter(t for line in self.lines.values() for t in (line.coords[0], line.coords[-1]))
        adjacency = {t: set() for t in self.ends}
        for line in self.lines.values():
            a, b = line.coords[0], line.coords[-1]
            adjacency[a].add(b)
            adjacency[b].add(a)
        seen, queue = set(), [next(iter(adjacency))]
        while queue:
            node = queue.pop()
            if node not in seen:
                seen.add(node)
                queue.extend(adjacency[node] - seen)
        assert len(seen) == len(adjacency), 'unconnected survey edges'
        self.walks = {name: self.chain(seq) for name, seq in WALKS.items()}
        self.plan = self.footprint()
        assert self.plan.geom_type == 'Polygon' and self.plan.is_valid
        assert self.plan.disjoint(self.decks) and self.plan.disjoint(self.water)
        self.garden = sh.union_all([g.buffer(self.radius[k]) for k, g in self.lines.items()
                                    if self.surface[k] == 'Crusher Fines'])

    def chain(self, seq):
        points = []
        for token in seq.split():
            xy = list(self.lines[token.lstrip('-')].coords)
            if token.startswith('-'):
                xy.reverse()
            assert not points or points[-1] == xy[0], token
            points.extend(xy[bool(points):])
        return LineString(points)

    def footprint(self):
        # Flat cut at every free end. Round only those ends that share an exact XY junction.
        parts = []
        for key, line in self.lines.items():
            parts.append(line.buffer(self.radius[key], cap_style='flat'))
            for tip in (line.coords[0], line.coords[-1]):
                if self.ends[tip] > 1:
                    parts.append(Point(tip).buffer(self.radius[key]))
        return sh.set_precision(sh.union_all(parts), .001).simplify(.004).segmentize(1.3)


def sample(grid, xy):
    """Bilinear values at district points. Grid origin refers to the top left corner."""
    points = np.asarray(xy) - [X0+.5, Y0+.5]
    ij = np.floor(points).astype(int)
    i, j = ij.T
    assert i.min() >= 0 and j.min() >= 0 and i.max() < NX-1 and j.max() < NY-1
    u, v = (points-ij).T
    return ((1-u)*grid[j, i]+u*grid[j, i+1])*(1-v) + ((1-u)*grid[j+1, i]+u*grid[j+1, i+1])*v


def profile(east, dem):
    """Smooth heights along nearby mapped walks, avoiding road/river heights between the walks."""
    points = np.concatenate([sh.get_coordinates(line.segmentize(.8)) for line in east.lines.values()])
    weights = np.zeros_like(dem)
    np.add.at(weights, tuple(np.floor(points[:, ::-1] - [Y0, X0]).astype(int).T), 1.)
    kernel = np.exp(-.5 * (np.arange(-128, 129) / 32.)**2)

    def smooth(grid):
        for axis in (0, 1):
            grid = np.apply_along_axis(lambda a: np.convolve(a, kernel, 'same'), axis, grid)
        return grid

    return smooth(weights * dem) / np.maximum(smooth(weights), 1e-8)
