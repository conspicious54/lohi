"""Read the South extract, local Denver survey and USGS 3DEP bare earth."""
import csv
import hashlib
import json
import math
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import shapely as sh
from PIL import Image
from scipy.ndimage import map_coordinates
from shapely.geometry import LineString, Point, shape
from shapely.ops import substring

WEST = "-1857a -4887 4877 -4773 -4771 -2864 1029 -207 -206 -3613 -5714d".split()
FISHBACK = [3472, 4772, *range(4774, 4784), 4872, 4873, 4874, 4876, *range(4878, 4886)]
GATES = [205, *range(905, 910), 932, 933, 934, 1030, 1045, 1046, 3612, 3614, 3615, 7418]
SEAM = np.array([-634.361, 1916.09])
DOWN = np.array([-1.888, 6.903])
DOWN /= np.linalg.norm(DOWN)
ACROSS = np.array([DOWN[1], -DOWN[0]])
DEM_URL = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'


def download(path):
    """Fetch one fixed geographic window, one nominal district metre per pixel."""
    lon, lat = -105.0093008, 39.76018
    east = 111320 * math.cos(math.radians(lat))
    bbox = (lon - 720/east, lat - 1950/111320, lon + 60/east, lat - 610/111320)
    params = dict(bbox=','.join(f'{n:.9f}' for n in bbox), bboxSR=4326, imageSR=4326,
                  size='780,1340', format='tiff', pixelType='F32',
                  interpolation='RSP_BilinearInterpolation', adjustAspectRatio='false', f='image')
    with urllib.request.urlopen(DEM_URL + '?' + urllib.parse.urlencode(params), timeout=90) as r:
        data = r.read()
    with path.open('xb') as dest:
        dest.write(data)


class Ground:
    def __init__(self, path):
        with Image.open(path) as img:
            assert img.size == (780, 1340) and img.mode == 'F'
            assert np.allclose(img.tag_v2[33922][3:5], [-105.01771449, 39.754700302], rtol=0)
            assert np.allclose(img.tag_v2[33550][:2], [1.16856808e-5, 8.98311194e-6], atol=1e-12)
            self.data = np.array(img, float)
        assert 1500 < self.data.min() < self.data.max() < 1700
        self.digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.datum = float(self([SEAM])[0])

    def __call__(self, xy):
        x, y = np.asarray(xy).T
        assert min(x) >= -720 and max(x) < 60 and min(y) >= 610 and max(y) < 1950
        return map_coordinates(self.data, (y - 610.5, x + 719.5), order=1, mode='nearest')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def layer(source, name):
    return {r['props']['OBJECTID']: (r['props'], shape(dict(type=r['geom'][0], coordinates=r['geom'][1])))
            for r in source['layers'][name]}


class Site:
    def __init__(self, survey, south, dem):
        src, routes = read(survey / 'DistrictXY.json'), read(south)
        assert src['axes'] == ['east', 'south'] and src['origin'] == [-105.0093008, 39.76018]
        assert src['units'] == 'm' and routes['routes']['west']['sequence'][:11] == WEST
        assert len(routes['gaps']) == 3 and not any(g['enabled'] for g in routes['gaps'])
        self.ground = Ground(dem)
        with (survey/'Review.csv').open() as file:
            self.trees = [dict(site_id=int(t['site_id']), species=t['species'],
                               x=float(t['x']), y=float(t['y']), diameter_class=t['diameter_class'])
                          for t in csv.DictReader(file) if t['screen'] == 'review']
        self.land = layer(src, 'Land')
        self.parks = layer(src, 'Parks')
        self.water = sh.union_all([g for _, g in layer(src, 'Water').values()])
        self.bridges = {k: g for k, (_, g) in layer(src, 'Bridges').items()}
        self.decks = sh.union_all([self.bridges[k] for k in [276, 423, 707]])
        self.overhead = sh.union_all([self.bridges[k] for k in [277, 278, 610]])
        self.roads = sh.union_all([g for _, g in layer(src, 'Streets').values()])
        trails = layer(src, 'Trails')
        self.paths, self.widths = {}, {}
        points = []
        for name in WEST:
            key = name.lstrip('-')
            row = routes['lines'][key]
            xy = row['xy'][::-1] if name.startswith('-') else row['xy']
            assert not points or points[-1] == xy[0]
            points.extend(xy[bool(points):])
            line = LineString(xy)
            props, raw = trails[row['id']]
            assert props['SURFACE_TYPE'] == row['surface'] == 'Concrete'
            assert abs(props['WIDTH_FT'] * .3048 - row['width_m']) < 1e-6
            assert raw.buffer(.001).covers(line)
            if key == '5714d':
                # Match Gulch's perpendicular section at the shared endpoint.
                line = LineString([*xy[:-1], SEAM - 2 * DOWN, SEAM])
            if key == '2864':
                hit = line.intersection(self.bridges[423])
                a, b = sorted(line.project(Point(p)) for p in (hit.coords[0], hit.coords[-1]))
                assert 7.55 < b - a < 7.56
                self.gap = substring(line, a - .6, b + .6)
                self.paths['2864N'] = substring(line, 0, a - .6)
                self.paths['2864S'] = substring(line, b + .6, line.length)
                self.widths['2864N'] = self.widths['2864S'] = row['width_m']
            else:
                self.paths[key], self.widths[key] = line, row['width_m']
        self.west = LineString(points)
        assert np.array_equal(points[-1], SEAM)
        for code in FISHBACK + GATES:
            props, line = trails[code]
            assert props['SURFACE_TYPE'] == 'Concrete' and line.is_simple
            assert props['LOCATION'] in ('Gates Crescent Park', 'Fishback Park')
            self.paths[str(code)] = line
            self.widths[str(code)] = props['WIDTH_FT'] * .3048
        self.held = {k: trails[k][1] for k in (4886, 4888, 6524, 3544)}
        self.area = sh.union_all([self.parks[k][1] for k in (2882, 27572)])
        # Flat caps preserve open ends. Fill seams only at surveyed shared nodes.
        parts, nodes = [], {}
        for name, line in self.paths.items():
            r = self.widths[name]/2
            parts.append(line.buffer(r, cap_style='flat', join_style='round'))
            for p in (line.coords[0], line.coords[-1]):
                nodes.setdefault(p, []).append(r)
        parts.extend(Point(p).buffer(min(r)) for p, r in nodes.items() if len(r) > 1)
        self.walk = sh.set_precision(sh.union_all(parts).simplify(.001), .001)
        assert len(sh.get_parts(self.walk)) == 2 and self.walk.disjoint(self.decks)
        assert self.walk.disjoint(self.water)
