"""Build private StreetData studies of the east bank and Centennial Gardens."""
import argparse
import json
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh
from shapely.geometry import Point
from shapely.ops import substring

from east import East, download, load_dem, profile, sample

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import VERTEX


def hall(folder, name, triangles, colors):
    """Clockwise district XYZ faces, stored as float32 centimetres with linear RGB."""
    points = (np.asarray(triangles)*100).astype('<f4')
    u, v, w = points.astype(float).transpose(1, 0, 2)
    normals = np.cross(w-u, v-u)
    size = np.linalg.norm(normals, axis=1)
    assert np.isfinite(points).all() and size.min() > 2e-6, (name, size.min())
    vertices = np.empty((len(points), 3), dtype=VERTEX)
    vertices['pos'] = points
    vertices['norm'] = (normals/size[:, None])[:, None, :]
    vertices['rgb'] = np.clip(colors, 0, 255).astype('u1')[:, None, :]
    vertices['uv'] = points[:, :, :2]*.01
    with (folder/(name+'.hall')).open('xb') as f:
        f.write(struct.pack('<3I', 1, vertices.size, vertices.size))
        vertices.tofile(f)
        np.arange(vertices.size, dtype='<u4').tofile(f)
    print(name, len(triangles), 'faces', flush=True)


def pavement(folder, east, heights):
    poly = sh.get_parts(sh.constrained_delaunay_triangles(east.plan))
    xy = sh.get_coordinates(sh.orient_polygons(poly, exterior_cw=True)).reshape(-1, 4, 2)[:, :3]
    z = sample(heights, xy.reshape(-1, 2)).reshape(-1, 3, 1)
    cap = np.concatenate((xy, z), axis=2)
    skirt = []
    for ring in sh.get_rings(sh.orient_polygons(east.plan)):
        xy = sh.get_coordinates(ring)
        rim = np.column_stack((xy, sample(heights, xy)))
        floor = rim - [0, 0, .16]
        skirt.extend(zip(rim[:-1], rim[1:], floor[1:]))
        skirt.extend(zip(rim[:-1], floor[1:], floor[:-1]))
    gravel = sh.contains_xy(east.garden, *cap[:, :, :2].mean(1).T)
    rgb = np.where(gravel[:, None], [135, 95, 52], [159, 149, 129])
    hall(folder, 'Walk', np.concatenate((cap, cap[:, ::-1]-[0, 0, .16], skirt)),
         np.concatenate((rgb, rgb*.5, np.tile([90, 79, 62], (len(skirt), 1)))))


def bank(folder, east, heights, dem, rng):
    # An east-side strip to the hydrographic edge and a narrow ribbon of water for context.
    # Avoid opposite-bank land, road work, and both deck ends.
    water = east.water
    shore = east.walks['lower'].buffer(43)
    region = (east.parks | east.plan.buffer(7) | (shore & water.buffer(10))) & east.plan.buffer(44)
    # The City park boundary stops short of the NHD strip in places. Span that
    # unsurveyed land with DEM only, before cutting out decks and open water.
    region = sh.Polygon(max(sh.get_parts(region), key=lambda g: g.area).exterior)
    region = region - east.decks.buffer(.15)
    water_band = water - water.buffer(-7)
    region = (region - water) | (region & water_band)
    # Restrict to the connected reach around the trail.
    region = max(sh.get_parts(region), key=lambda g: g.area)
    x0, y0, x1, y1 = region.bounds
    sh.prepare(region)
    sh.prepare(east.plan)
    sh.prepare(water)
    # Sample the hydrographic break and each cut edge explicitly. Keep interior
    # detail finer than the 2.8 m pavement shoulder used for blending below.
    beach = water.buffer(2)
    def contour(geometry):
        return sh.get_coordinates(geometry.boundary.intersection(region).segmentize(.85))
    rim = sh.get_coordinates(region.simplify(.04).segmentize(.85))
    shore = contour(water)
    sand = contour(beach)
    x, y = np.meshgrid(np.arange(x0, x1, 1.1), np.arange(y0, y1, 1.1))
    clear = region.buffer(-.42) - (water.boundary.buffer(.42) | beach.boundary.buffer(.42))
    inside = sh.contains_xy(clear, x, y)
    vertices = np.vstack((rim, shore, sand, np.column_stack((x[inside], y[inside]))))
    # Use the final centimetre encoding before triangulation. Near-coincident
    # cartographic vertices can otherwise collapse only after serialization.
    vertices = (vertices*100).astype('<f4').astype(float)*.01
    tin = sh.delaunay_triangles(sh.MultiPoint(vertices), tolerance=.003)
    tris = sh.get_coordinates(sh.get_parts(tin)).reshape(-1, 4, 2)[:, :3]
    centre = tris.mean(axis=1)
    size = np.linalg.norm(tris-np.roll(tris, 1, axis=1), axis=2).max(axis=1)
    area = sh.area(sh.get_parts(tin))
    tris = tris[sh.contains_xy(region, *centre.T) & (size < 2.7) & (area > 1e-8)]
    xy, indices = np.unique(tris.reshape(-1, 2), axis=0, return_inverse=True)
    faces = indices.reshape(-1, 3)[:, ::-1]
    pts = sh.points(xy)
    idx = sh.STRtree(sh.get_parts(sh.get_rings(east.plan)))
    ids, distances = idx.query_nearest(pts, return_distance=True, all_matches=False)
    d = np.empty(len(pts))
    d[ids[0]] = distances
    d[sh.covers(east.plan, pts)] = 0
    t = np.clip((d-2.8)/5, 0, 1)
    t = t*t*(3-2*t)
    z = (1-t)*(sample(heights, xy)-.055) + t*sample(dem, xy)
    mesh = np.column_stack((xy, z))
    mid = mesh[faces, :2].mean(1)
    colors = np.tile([71., 90., 33.], (len(mid), 1))
    for i, color in {684: (120, 125, 53), 685: (118, 115, 50), 686: (59, 94, 31),
                     1034: (79, 99, 48), 1035: (105, 110, 45), 1788: (139, 122, 55)}.items():
        colors[sh.contains_xy(east.land[i][1], *mid.T)] = color
    channel = sh.contains_xy(water, *mid.T)
    edge = sh.contains_xy(beach, *mid.T) & ~channel
    # Soften unsurveyed transitions between habitat patches.
    for _ in range(2):
        tally = np.bincount(faces.ravel(), minlength=len(xy))[:, None]
        shades = np.zeros((len(xy), 3))
        for corner in faces.T:
            np.add.at(shades, corner, colors)
        colors = (shades/tally)[faces].mean(1)
    colors[edge] = [130, 111, 78]
    colors[channel] = [18, 73, 78]
    colors *= rng.uniform(.94, 1.06, (len(colors), 1))
    hall(folder, 'Bank', mesh[faces], colors)
    return region, mesh, faces, edge


class Props:
    """Small indexed primitives collected by purpose, then expanded for flat shading."""
    def __init__(self, rng):
        self.rng = rng
        self.faces, self.colors = [], []

    def tube(self, a, b, r0, r1, color, sides=7):
        direction = b-a
        direction = direction/np.linalg.norm(direction)
        ref = [0., 0., 1.] if abs(direction[2]) < .8 else [1., 0., 0.]
        u = np.cross(direction, ref)
        u /= np.linalg.norm(u)
        v = np.cross(direction, u)
        angle = np.arange(sides)*2*np.pi/sides
        rim = np.outer(np.cos(angle), u) + np.outer(np.sin(angle), v)
        low, high = a + rim*r0, b + rim*r1
        for i in range(sides):
            j = (i+1) % sides
            self.faces.extend(((low[i], high[j], low[j]), (low[i], high[i], high[j]),
                               (a, low[i], low[j]), (b, high[j], high[i])))
            self.colors.extend([color]*4)

    def tuft(self, center, radius, color, sides=6):
        angles = (np.arange(sides) + self.rng.random())*2*np.pi/sides
        ring = np.column_stack((np.cos(angles), np.sin(angles), self.rng.uniform(-.18, .18, sides)))
        ring = center + ring*radius*self.rng.uniform(.8, 1.1, (sides, 1))
        peak, base = center + [0, 0, radius[2]], center - [0, 0, radius[2]*.7]
        for i in range(sides):
            self.faces.extend(((peak, ring[i], ring[i-1]), (base, ring[i-1], ring[i])))
            self.colors.extend((color, np.asarray(color)*.68))

    def write(self, folder, name):
        hall(folder, name, self.faces, np.array(self.colors))


def rails(folder, east, heights, rng):
    rail = Props(rng)
    metal, bronze = [19, 28, 25], [114, 71, 31]
    for k in ('3543', '3545'):
        for side in (-1, 1):
            line = east.lines[k].offset_curve(side*(east.radius[k]+.25))
            run = substring(line, 5, 15)
            xy = sh.get_coordinates(sh.line_interpolate_point(run, np.linspace(0, run.length, 7)))
            base = np.column_stack((xy, sample(heights, xy)))
            for p in base:
                rail.tube(p-[0, 0, .16], p+[0, 0, .90], .042, .033, metal)
                rail.tube(p-[0, 0, .10], p+[0, 0, .015], .077, .077, bronze)
            for a, b in zip(base, base[1:]):
                for dz, radius, color in ((.90, .021, bronze), (.43, .015, metal)):
                    rail.tube(a+[0, 0, dz], b+[0, 0, dz], radius, radius, color, 10)
    rail.write(folder, 'Rail')


def planting(folder, east, region, mesh, faces, edge, rng):
    props = Props(rng)
    # Use the emitted bank triangles as the ground under tree bases, including on steep banks.
    polygons = sh.polygons(mesh[faces, :2])
    local = sh.STRtree(polygons)

    def ground(pt):
        hits = local.query(pt, predicate='covered_by')
        if not len(hits):
            return None
        a, b, c = mesh[faces[hits[0]]]
        u, v = np.linalg.solve(np.column_stack((b-a, c-a))[:2], [pt.x-a[0], pt.y-a[1]])
        return a + u*(b-a) + v*(c-a)

    blocked = sh.union_all([east.bridges[i] for i in (276, 277, 278, 610, 707, 486)]).buffer(4)
    # Candidate transforms only. Unreal provides the three real Grove variants
    # and their matching trunk geometry. No standalone trunks or crowns here.
    inventory, candidates, keepout = [], [], []
    for item in east.trees:
        point = Point(item['x'], item['y'])
        if not region.contains(point) or not east.parks.contains(point):
            continue
        record = dict(item, status='hold')
        inventory.append(record)
        p = ground(point)
        if not item['species'].startswith('Cottonwood'):
            record['reason'] = 'other species'
        elif p is None or blocked.intersects(point):
            record['reason'] = 'terrain or structure'
        else:
            rand = np.random.default_rng(int(item['site_id']))
            scale = round(rand.uniform(.9, 1.4), 4)
            if point.distance(east.plan) < 1.5 + .24*scale:
                record['reason'] = 'trunk margin'
                continue
            grove = rand.integers(0, 3)
            yaw = rand.integers(0, 360)
            candidates.append(f'{grove},{p[0]*100:.3f},{p[1]*100:.3f},{p[2]*100:.3f},{scale:.4f},{yaw}')
            record.update(status='candidate', row=len(candidates))
            keepout.append(point.buffer(1.6))
    (folder/'Centennial.trees').write_text('\n'.join(candidates)+'\n')
    (folder/'Centennial.sites.json').write_text(json.dumps(inventory, indent=2)+'\n')
    # Patch-specific grass and shrub proxies. Keep all out of every Denver path corridor.
    reserve = sh.union_all([g.buffer(.1524*(p['WIDTH_FT'] or 12)+1.0)
                            for p, g in east.trails.values() if g.intersects(region)])
    hold = reserve | blocked | east.water | east.plan.buffer(1.1) | sh.union_all(keepout)
    sh.prepare(hold)
    for i in (684, 685, 686, 1033, 1034, 1035, 1788, 1789):
        info, area = east.land[i]
        patch = area & region & east.parks
        if patch.is_empty:
            continue
        xmin, ymin, xmax, ymax = patch.bounds
        for _ in range(int((xmax-xmin)*(ymax-ymin)/6)):
            pt = Point(rng.uniform(xmin, xmax), rng.uniform(ymin, ymax))
            if not patch.contains(pt) or hold.intersects(pt):
                continue
            p = ground(pt)
            if p is None:
                continue
            shrub = rng.random()*100 < info['VEGCOV_SHRUB']
            h = rng.uniform(.46, 1.25) if shrub else rng.uniform(.09, .28)
            color = ([41, 90, 46] if i == 1034 else [106, 126, 49]) if shrub else [142, 139, 52]
            for j in range(3):
                base = p+[.16*np.cos(j*2.1), .16*np.sin(j*2.1), .25*h]
                props.tuft(base, [.45*h, .45*h, .75*h], np.array(color)*rng.uniform(.7, 1.22), 5)
    for tri in mesh[faces[edge]][::4]:
        p = tri.mean(0)
        pt = Point(*p[:2])
        if hold.intersects(pt) or pt.distance(east.plan) < 1.5:
            continue
        r = rng.uniform(.12, .46)
        props.tuft(p, [r, r*.73, r*.51], np.array([78, 69, 57])*rng.uniform(.55, 1.45))
    props.write(folder, 'Plants')


def inputs():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('south', type=Path)
    parser.add_argument('dem', type=Path)
    parser.add_argument('out', type=Path)
    return parser.parse_args()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable Python assertions.')
    args = inputs()
    east = East(args.survey, args.south)
    if not args.dem.exists():
        download(args.dem)
    dem = load_dem(args.dem)
    heights = profile(east, dem)
    args.out.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(3544)
    pavement(args.out, east, heights)
    rails(args.out, east, heights, rng)
    area = bank(args.out, east, heights, dem, rng)
    planting(args.out, east, *area, rng)
