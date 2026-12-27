"""Prepare a removable 16th Street crossing study. Values are in metres."""
from pathlib import Path
import argparse
import json
import math
import numpy as np
from pyproj import Transformer
import shapely as sh

HERE = Path(__file__).resolve().parent
X, Y = 190.4234, 396.2204
YAW = math.radians(45.138)
C, S = math.cos(YAW), math.sin(YAW)
END = 242 * .3048
MIN_S, MAX_S, HALF_T = -24, 100, 41
Q = math.sqrt(.5)


def district(s, t):
    return X + C*s + S*t, Y + S*s - C*t


def local(x, y):
    return (x-X)*C + (y-Y)*S, (x-X)*S - (y-Y)*C


def banks(u, v):
    return local(.402 + (u+v)*Q, 205.975 + (v-u)*Q)


def ease(a):
    r = np.clip(a, 0, 1)
    return r*r*(3-2*r)


def load_dem(path):
    tr = Transformer.from_crs(4326, 26913, always_xy=True)
    with np.load(path) as src:
        grid = src['grid']
        x0, y0, x1, y1 = src['extent']
        assert int(src['crs']) == 26913 and grid.shape == (y1-y0, x1-x0)

    def sample(s, t):
        x, y = district(*np.broadcast_arrays(s, t))
        e, n = tr.transform(-105.0093008+x/(111320*math.cos(math.radians(39.76018))),
                            39.76018-y/111320)
        a, b = e-x0-.5, y1-n-.5
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        assert i.min() >= 0 and j.min() >= 0 and i.max()+1 < grid.shape[1] and j.max()+1 < grid.shape[0]
        u, v = a-i, b-j
        h = (1-v)*((1-u)*grid[j, i]+u*grid[j, i+1])+v*((1-u)*grid[j+1, i]+u*grid[j+1, i+1])
        assert h.min() > 1500 and h.max() < 1700
        return h
    return sample


def shore(kit):
    u, w, e, _, _ = np.array(kit['sections']).T
    curves = [banks(u, v) for v in (w, e)]
    for s, t in curves:
        assert np.all(np.diff(t) > 0) and t.min() < -HALF_T and t.max() > HALF_T
    return lambda t: tuple(np.interp(t, ty, sx) for sx, ty in curves)


def lines():
    data = json.loads((HERE.parents[1]/'Central'/'Central.json').read_text())['lines']
    defs = [('west', ['2869c', '2869b']), ('east', ['126', '230', '226']),
            ('loop', ['2870']), ('park', ['225'])]
    result = {}
    for key, ids in defs:
        parts = [data[k] for k in ids]
        w = parts[0]['width_m']
        assert all(l['width_m'] == w for l in parts)
        ln = sh.line_merge(sh.MultiLineString([[local(*xy) for xy in l['xy']] for l in parts]))
        ln = ln.intersection(sh.box(MIN_S, -HALF_T, MAX_S, HALF_T))
        assert ln.geom_type == 'LineString'
        if key in ('west', 'east') and ln.coords[0][1] > 0:
            ln = ln.reverse()
        if key == 'park':
            ln = sh.LineString(ln.coords[1:])
            assert math.dist(ln.coords[0], (80.794, .205)) < .002
        result[key] = ln, w
    # End of the surveyed Promenade segment extended to the edge of this crop.
    result['upper'] = sh.LineString([(-24, -.099), (-10, .0392)]), 9.144
    return result


def run(dem, kit, target):
    height, shores, paths = load_dem(dem), shore(kit), lines()
    left, right = shores(0.)
    assert max(abs(left-16.758), abs(right-50.323)) < .05
    refs = [float(np.median(height(s, np.arange(-1, 1.01, .25)))) for s in (-10., 80.794)]
    deck = sum(refs)/2
    # Use a single illustrative stage. Bare earth may be hydro-flattened.
    stage = float(np.median(height(np.arange(30., 43.)[:, None], [-10., -6., 6., 10.])))
    assert 5 < deck-stage < 6.5 and abs(refs[0]-refs[1]) < .2
    grid_s = np.linspace(MIN_S, MAX_S, 4*(MAX_S-MIN_S)+1)
    grid_t = np.linspace(-HALF_T, HALF_T, 8*HALF_T+1)
    sx, ty = np.meshgrid(grid_s, grid_t)
    terrain = height(sx, ty)
    xy = sh.points(sx, ty)
    audit = dict(deck_m=deck, landing_controls_m=refs, water_proxy_m=stage,
                 shore_stations_m=[left, right], underpasses={}, assumed_datum=True)
    ribbons, probes = {}, {}
    margins = np.full_like(terrain, 2000.)
    clip = sh.box(MIN_S, -HALF_T, MAX_S, HALF_T)
    # Two bank paths are independent of the upper landing surfaces.
    for name in ('upper', 'park', 'loop', 'east', 'west'):
        ln, width = paths[name]
        d = np.linspace(0., ln.length, math.ceil(ln.length*4)+1)
        x, y = sh.get_coordinates(sh.line_interpolate_point(ln, d)).T
        h = height(x, y)
        z = np.convolve(np.pad(h, 7, mode='edge'), np.ones(15)/15, mode='valid')
        if name in ('west', 'east'):
            assert np.all(np.diff(y) > 0)
            # Skip interpolated bridge pixels, especially the large eastern spike.
            ends = np.interp([-6., 6.], y, z)
            middle = np.abs(y) <= 6
            z[middle] = np.interp(y[middle], [-6., 6.], ends)
            crossing = float(np.interp(0, y, x))
            assert abs(crossing - (12.519 if name == 'west' else 63.134)) < .006
            audit['underpasses'][name] = dict(station_m=crossing, raw_dem_m=float(height(crossing, 0)),
                                             path_proxy_m=float(np.mean(ends)), reference_pair_m=ends.tolist())
            tt = np.linspace(-4., 4., 65)
            probes[name] = [[float(np.interp(t, y, x)+offset), float(t),
                             float(np.interp(t, y, z)-stage)]
                            for t in tt for offset in (-1., -.5, 0., .5, 1.)]
        elif name == 'park':
            z = deck + (z-deck)*ease(d/5)
        elif name == 'upper':
            z = deck + (z-deck)*ease((ln.length-d)/6)
        else:
            z = deck + (z-deck)*ease((ln.length-d)/5)
        distance = sh.distance(xy, ln)
        mask = distance < width/2+1.8
        proj = sh.line_locate_point(ln, xy[mask])
        # Keep the high switchback and adjacent low trail independent even
        # where their terrain blend radii overlap.
        ramp = ease((width/2+1.8-distance[mask])/1.5)
        influence = ease((margins[mask]-.05)/np.maximum(.01,margins[mask]+distance[mask]-width/2))
        ramp *= np.where((margins[mask]<2) & (distance[mask]>width/2),influence,1.)
        terrain[mask] += (np.interp(proj, d, z)-.04-terrain[mask])*ramp
        margins = np.minimum(margins,distance-width/2)
        # Continue each approach past the oblique path end, then cut perpendicular
        # to the deck. A flat cap normal to the path leaves a triangular hole.
        if name == 'park':
            ln = sh.LineString([(79.8,.205), *ln.coords])
        if name == 'upper':
            ln = sh.LineString([*ln.coords, (-9.,.0392)])
        ribbons[name] = ln.buffer(width/2, cap_style='flat').intersection(clip)
    # Recess the soil around each landing. Keep the walk meshes independently removable.
    landings = sh.union_all([sh.Polygon([(-10,-4.53279), (0,-1.8288), (0,1.8288), (-10,4.61121)]),
                              sh.Polygon([(END,-1.8288), (80.79392,-1.31893), (80.79392,1.72907), (END,1.8288)])])
    dist = sh.distance(xy, landings)
    terrain += (deck-.04-terrain)*ease((1.8-dist)/1.5)
    # Suppress bare-earth remnants protruding through the underside at either end.
    terrain = np.minimum(terrain, deck-.04-.69*ease((np.minimum(sx, END-sx)-.1)/1.1)
                         + 12*ease((np.abs(ty)-2.25)/1.8))
    w, e = shores(ty)
    offset = np.maximum(w-sx, sx-e)
    terrain = np.maximum(terrain-stage, .055*offset)*ease(offset/1.8)
    terrain = np.where(offset < 0, np.maximum(-.9, .55*offset), terrain)
    assert np.isfinite(terrain).all()
    # Triangulate one pavement skin to avoid duplicate strips at the 2870 junction.
    cover = sh.union_all(list(ribbons.values())).difference(landings)
    # Split along the same terrain diagonals as the exported triangles so
    # the soil cannot break through the walk near the tight switchback.
    tiles = sh.box(sx[:-1,:-1], ty[:-1,:-1], sx[1:,1:], ty[1:,1:])
    bounds = sh.bounds(tiles[sh.intersects(cover, tiles)])
    corners = bounds[:, [0,1,2,1,2,3,0,3]].reshape(-1,4,2)
    halves = np.vstack([corners[:,[0,1,2]], corners[:,[0,2,3]]])
    patches = sh.intersection(sh.polygons(halves), cover)
    triangles = sh.get_parts(sh.constrained_delaunay_triangles(patches))
    triangles = triangles[sh.area(triangles) > 1e-7]
    assert abs(sh.area(triangles).sum()-cover.area) < .001
    tris = sh.get_coordinates(sh.orient_polygons(triangles)).reshape(-1,4,2)[:, :3]
    audit['path_area_m2'] = cover.area
    audit['source'] = 'Offline study. Absolute deck, water and route elevations are assumptions.'
    target.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(target/'ground.npz', height=terrain, shore=np.array(shores(grid_t)),
                        limits=[MIN_S, MAX_S, HALF_T], tris=tris)
    (target/'fit.json').write_text(json.dumps(audit, indent=2)+'\n')
    (target/'probes.json').write_text(json.dumps(probes)+'\n')
    print(json.dumps(audit, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('dem', 'kit', 'output'):
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    run(a.dem, json.loads(a.kit.read_text()), a.output)
