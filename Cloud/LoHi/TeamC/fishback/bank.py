"""Cut the dry bank around the walk. Build separate illustrative vegetation and rails."""
import math

import numpy as np
import shapely as sh
from shapely.geometry import Polygon
from shapely.ops import substring

from reference import SEAM, DOWN, ACROSS
from surface import write


def refine(points, faces):
    """Bisect shared long edges on both incident faces, preserving short walk edges."""
    while True:
        edges = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]], axis=2)
        edges, ids = np.unique(edges.reshape(-1, 2), axis=0, return_inverse=True)
        long = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1) > 2.9
        if not long.any():
            return points, faces
        mids = np.full(len(edges), -1)
        mids[long] = len(points) + np.arange(long.sum())
        points = np.vstack([points, points[edges[long]].mean(axis=1)])
        mid = mids[ids].reshape(-1, 3)
        count = (mid >= 0).sum(axis=1)
        parts = [faces[count == 0]]
        a, b, c = faces[count == 3].T
        x, y, z = mid[count == 3].T
        parts.extend(np.array(t).T for t in ((a,x,z), (x,b,y), (z,y,c), (x,y,z)))
        for k in range(3):
            a, b, c = np.roll(faces, -k, axis=1).T
            x, y, z = np.roll(mid, -k, axis=1).T
            for mask, group in [
                ((x >= 0) & (count == 1), [(a,x,c), (x,b,c)]),
                ((x >= 0) & (y >= 0) & (count == 2), [(x,b,y), (a,x,y), (a,y,c)])
            ]:
                parts.extend(np.array(t).T[mask] for t in group)
        faces = np.vstack(parts)


def bank(site, grade):
    # Limit dry ground to nearby park habitat and the western trail corridor.
    limits = site.area.intersection(site.walk.buffer(57)).union(site.walk.buffer(19))
    end = Polygon([SEAM - 60*ACROSS, SEAM + 60*ACROSS,
                   SEAM + 60*ACROSS + 50*DOWN, SEAM - 60*ACROSS + 50*DOWN])
    limits = limits.difference(end).difference(site.water).difference(site.decks)
    limits = limits.difference(site.gap.buffer(9)).difference(site.roads.buffer(4))
    # Keep a narrow shoulder beneath the road spans, never the road itself.
    limits = limits.union(site.walk.buffer(1.5).intersection(site.overhead))
    limits = limits.difference(site.water).difference(site.decks)
    # Remove fragments isolated by water or street cuts.
    limits = sh.union_all([g for g in sh.get_parts(limits) if g.intersects(site.walk)])
    dry = sh.set_precision(limits, .001).difference(site.walk)
    faces = sh.get_parts(sh.constrained_delaunay_triangles(dry.segmentize(1.25)))
    corners = sh.get_coordinates(faces).reshape(-1, 4, 2)[:, :3, :]
    xy, indices = np.unique(corners.reshape(-1, 2), axis=0, return_inverse=True)
    xy, indices = refine(xy, indices.reshape(-1, 3))
    xyz = np.column_stack([xy, grade.terrain(xy)])
    samples = xy
    border = sh.distance(sh.points(samples), site.water)
    tint = np.tile([70, 73, 34], (len(xy), 1))
    for k in (730, 1797, 1798, 1037, 1235, 1792, 1793, 1790, 1791, 729, 747, 1796):
        color = ([43, 72, 23] if k in (730, 1797, 1798, 1037, 1235)
                 else [88, 81, 33] if k in (1792, 1793)
                 else [46, 62, 26])
        tint[sh.contains_xy(site.land[k][1], *samples.T)] = color
    tint[border < 2.8] = [103, 81, 50]
    tint[border < .9] = [61, 46, 27]
    tint[sh.contains_xy(site.walk.buffer(.47), *samples.T)] = [117, 97, 63]
    tint = np.rint(tint * np.random.default_rng(4).uniform(.91, 1.09, (len(xy), 1)))
    # Extend the silt face down below the private water reference at the NHD line.
    # Select mesh boundary edges only. Keep every interior edge out of the skirt.
    edges = indices[:, [[0,1], [1,2], [2,0]]].reshape(-1,2)
    _, first, counts = np.unique(np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True)
    boundary = edges[first[counts == 1]]
    a, b = boundary[(border[boundary] < .002).all(axis=1)].T
    bottom = len(xyz)
    extras = np.vstack([xyz[a], xyz[b]]) - [0,0,1.]
    i = bottom + np.arange(len(a))
    j = i + len(a)
    faces = np.vstack([indices, np.column_stack([b,a,i]), np.column_stack([i,j,b])])
    return dry, np.vstack([xyz, extras]), faces, np.vstack([tint, np.tile([47,34,23], (len(extras),1))])


class Mesh:
    def __init__(self):
        self.v, self.f, self.colors = [], [], []

    def part(self, xyz, faces, color):
        self.f.extend(np.asarray(faces) + len(self.v))
        self.v.extend(xyz)
        self.colors.extend(np.broadcast_to(color, (len(faces), 3)))

    def beam(self, a, b, r, color, top=None, sides=7):
        a, b = np.asarray(a), np.asarray(b)
        w = (b-a)/np.linalg.norm(b-a)
        u = np.cross(w, [1,0,0] if abs(w[0]) < .8 else [0,1,0])
        u /= np.linalg.norm(u)
        v = np.cross(w, u)
        t = np.arange(sides)[:, None] * (2*math.pi/sides)
        ring = u*np.cos(t) + v*np.sin(t)
        faces = []
        for i in range(sides):
            j = (i+1) % sides
            faces.extend([(i,i+sides,j), (j,i+sides,j+sides)])
        for i in range(1, sides-1):
            faces.extend([(0,i,i+1), (sides,i+sides+1,i+sides)])
        self.part(np.vstack([a+r*ring, b+(top or r)*ring]), faces, color)

    def save(self, path):
        return write(path, self.v, self.f, np.rint(self.colors))


def rails(site, grade):
    """Removable study rails along downslope edges. No inventory of actual rails."""
    mesh = Mesh()
    for key, start, stop in [('4774', 3, 21), ('1029', 76, 101), ('3613', 48, 88)]:
        offset = -site.widths[key]/2 - .46
        line = substring(site.paths[key], start, stop).offset_curve(offset)
        xy = sh.get_coordinates(line.interpolate(np.linspace(0, line.length, math.ceil(line.length/1.8)+1)))
        posts = np.column_stack([xy, grade.terrain(xy)])
        for p in posts:
            mesh.beam(p-[0,0,.22], p+[0,0,1.06], .046, [18,24,23])
            mesh.beam(p-[0,0,.09], p+[0,0,.05], .113, [77,65,51])
        for a, b in zip(posts, posts[1:]):
            for h in (.23, .49, .89, 1.07):
                mesh.beam(a+[0,0,h], b+[0,0,h], .04 if h > 1 else .021, [23,31,30])
    return mesh


def planting(site, grade, dry):
    rng = np.random.default_rng(747)
    low = Mesh()
    plantable = dry.difference(site.overhead.buffer(5)).difference(site.decks.buffer(5))
    plantable = plantable.difference(site.roads.buffer(6)).difference(site.gap.buffer(12))
    # Coyote willow patches, mixed-grass tufts and moist silt along the NHD edge.
    mask = plantable.difference(site.walk.buffer(1.18))
    for k in (729, 1796, 747, 1790, 1792, 1793, 1794, 1795, 1962):
        props, poly = site.land[k]
        region = mask.intersection(poly)
        willow = props['DOMSHRUB1'] == 'Coyote Willow' and props['VEGCOV_SHRUB'] >= 5
        if region.is_empty:
            continue
        x0, y0, x1, y1 = region.bounds
        pts = rng.uniform([x0,y0], [x1,y1], (int((x1-x0)*(y1-y0)*.22),2))
        pts = pts[sh.contains_xy(region, *pts.T)]
        if not len(pts):
            continue
        for p in np.column_stack([pts, grade.terrain(pts)]):
            if willow and rng.random() < props['VEGCOV_SHRUB']/100:
                for _ in range(9):
                    tip = np.array([*rng.uniform(-.46,.46,2), rng.uniform(.58,1.35)])
                    side = np.array([*rng.uniform(-.12,.12,2), 0])
                    mid = p + tip*.52
                    low.part([p-[0,0,.18], mid+side, p+tip, mid-side],
                             [[0,1,2],[0,2,3],[2,1,0],[3,2,0]], [46,80,29])
            else:
                for _ in range(5):
                    v = np.array([*rng.uniform(-.28,.28,2),rng.uniform(.16,.51)])
                    low.part([p-[.04,0,.16], p+v, p+[.04,0,-.16]], [[0,1,2],[0,2,1]], [107,110,39])
    return low


def water_reference(site, path):
    """Private render context only. NHD outline and 3DEP samples are not a flow model."""
    mask = site.water.intersection(site.west.buffer(72)).intersection(sh.box(-719,611,59,1949))
    polys = sh.get_parts(sh.constrained_delaunay_triangles(mask.segmentize(4)))
    points = sh.get_coordinates(polys).reshape(-1,4,2)[:, :3, :]
    p, f = np.unique(points.reshape(-1,2), axis=0, return_inverse=True)
    p, f = refine(p, f.reshape(-1,3))
    return write(path, np.column_stack([p, site.ground(p)-site.ground.datum-.05]), f, [14,54,57])
