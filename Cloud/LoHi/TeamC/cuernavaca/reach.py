"""Survey control for City of Cuernavaca Park and the South Platte north bend."""
import csv
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
from PIL import Image
import shapely as sh
from shapely.geometry import shape

ORIGIN = [-105.0093008, 39.76018]
SCALE = np.array([111320 * math.cos(math.radians(ORIGIN[1])), -111320])
BOUNDS = (-105.00365, 39.7600, -104.98790, 39.76785)
SIZE = (675, 437)
DATUM = 1570.0  # local display offset in metres
NORTH_SHA256 = '03cacc088e8ebfad0cfea9d9071f2657ac6c28aff7d35603bb3df95c365d8f84'


def fetch_dem(path):
    """Get floating-point elevations, never the server's default shaded map."""
    query = dict(f='image', bbox=','.join(map(str, BOUNDS)), bboxSR=4326, imageSR=4326,
                 format='tiff', size=','.join(map(str, SIZE)), pixelType='F32',
                 renderingRule='{"rasterFunction":"None"}', adjustAspectRatio='false',
                 interpolation='RSP_BilinearInterpolation')
    url = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage'
    with urlopen(url + '?' + urlencode(query), timeout=60) as response:
        data = response.read()
    if not data.startswith((b'II*\x00', b'MM\x00*')):
        raise ValueError('3DEP did not return a GeoTIFF')
    with path.open('xb') as f:
        f.write(data)


class Elevation:
    """Bilinear sampling at pixel centers in the district's approximate projection."""
    def __init__(self, path):
        with Image.open(path) as im:
            sx, sy = im.tag_v2[33550][:2]
            lon, lat = im.tag_v2[33922][3:5]
            bounds = [lon, lat - im.height * sy, lon + im.width * sx, lat]
            if (im.size != SIZE or im.mode != 'F'
                    or not np.allclose(bounds, BOUNDS, atol=1e-8, rtol=0)):
                raise ValueError('Expected the specified north bend 3DEP export')
            self.start = (np.array([lon, lat]) - ORIGIN) * SCALE
            self.step = np.array([sx, -sy]) * SCALE
            self.z = np.array(im, dtype=float) - DATUM
            if not ((self.z > -30) & (self.z < 50)).all():
                raise ValueError('Missing or implausible Denver heights')

    def __call__(self, xy):
        # The eastern cut and narrow margins of the context mesh use edge pixels.
        x, y = np.clip((xy - self.start) / self.step - .5, 0, np.array(SIZE) - 1.00001).T
        i, j = x.astype(int), y.astype(int)
        a, b = x-i, y-j
        return ((1-b) * ((1-a)*self.z[j, i] + a*self.z[j, i+1])
                + b * ((1-a)*self.z[j+1, i] + a*self.z[j+1, i+1]))


@dataclass
class Walk:
    name: str
    line: sh.LineString
    width: float


class Reach:
    def __init__(self, survey: Path, north: Path):
        raw = north.read_bytes()
        if hashlib.sha256(raw).hexdigest() != NORTH_SHA256:
            raise ValueError('Use the reviewed North.json. Recheck cuts before changing snapshots.')
        self.ref = json.loads(raw)
        district = json.loads((survey / 'DistrictXY.json').read_bytes())
        if (district['origin'], district['axes'], district['units']) != (ORIGIN, ['east', 'south'], 'm'):
            raise ValueError('Wrong survey projection')

        def layer(key):
            return {r['props']['OBJECTID']: (r['props'], shape(
                dict(type=r['geom'][0], coordinates=r['geom'][1]))) for r in district['layers'][key]}

        with (survey / 'Review.csv').open(encoding='utf-8') as f:
            self.trees = [dict(site_id=t['site_id'], species=t['species'], x=float(t['x']),
                               y=float(t['y']), diameter_class=t['diameter_class'],
                               inventory_date=t['inventory_date'])
                          for t in csv.DictReader(f) if t['screen'] == 'review']
        self.park = layer('Parks')[273][1]
        self.land = layer('Land')
        self.water = sh.union_all([g for _, g in layer('Water').values()])
        self.bridges = {i: g for i, (_, g) in layer('Bridges').items()}
        self.streets = {i: g for i, (_, g) in layer('Streets').items()}
        self.trails = layer('Trails')
        self.omit = sh.union_all([self.bridges[i] for i in (422, 1367, 1368)]
                                 + [self.streets[355467].buffer(6)])
        self.walks = list(self._walks())
        self.lines = np.array([w.line for w in self.walks])
        self.index = sh.STRtree(self.lines)
        # Round caps close real endpoint junctions. No extrapolation past dead ends.
        branches = {}
        for w in self.walks:
            for xy in (w.line.coords[0], w.line.coords[-1]):
                branches.setdefault(xy, []).append(w.width)
        joints = [sh.Point(xy).buffer(max(widths)/2) for xy, widths in branches.items()
                  if len(widths) > 1]
        strips = [w.line.buffer(w.width/2, cap_style='flat', join_style='mitre')
                  for w in self.walks]
        self.paving = sh.union_all(strips + joints, grid_size=.001).simplify(.012)

    def _walks(self):
        source = self.ref['lines']
        extras = {4331, *range(4416, 4445)} - {l['id'] for l in source.values()}
        # Hold the upper approaches clear of every deck. Keep 2874 underneath 290.
        upper = {2876: 290, 4428: 397, 4421: 397, 4331: 398, 4416: 398}
        for name in list(source) + list(map(str, sorted(extras))):
            key = source[name]['id'] if name in source else int(name)
            if key == 4332:  # entirely on deck 398
                continue
            props, line = self.trails[key]
            width = round(props['WIDTH_FT'] * .3048, 4)
            if name in source:
                record = source[name]
                ref = sh.LineString(record['xy'])
                if width != record['width_m'] or not line.buffer(.002).covers(ref):
                    raise ValueError(f'Trail {name} no longer matches the extract')
                line = ref
            if props['SURFACE_TYPE'] != 'Concrete' or not line.is_simple:
                raise ValueError(f'Review {name} before building')
            cut = self.omit
            if key in upper:
                cut = cut.union(self.bridges[upper[key]])
            for piece in sh.get_parts(line.difference(cut.buffer(width/2 + .1))):
                if piece.length < 2:
                    continue
                yield Walk(name, piece, width)

    def nearest(self, xy):
        pts = sh.points(xy)
        idx = self.index.nearest(pts)
        line = self.lines[idx]
        station = sh.line_locate_point(line, pts)
        return line, station

    def profile(self, xy, dem):
        # A low-pass centerline profile keeps raw bank slopes off the pavement.
        line, station = self.nearest(xy)
        samples = [dem(sh.get_coordinates(sh.line_interpolate_point(
            line, np.maximum(0, station+s)))) for s in range(-8, 9, 2)]
        return np.median(samples, axis=0) * .25 + np.mean(samples, axis=0) * .75

    def axes(self, xy):
        line, station = self.nearest(xy)
        a = sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(0, station-.5)))
        b = sh.get_coordinates(sh.line_interpolate_point(line, station+.5))
        tangent = (b-a) / np.linalg.norm(b-a, axis=1)[:, None]
        return tangent, tangent[:, ::-1] * [1, -1]
