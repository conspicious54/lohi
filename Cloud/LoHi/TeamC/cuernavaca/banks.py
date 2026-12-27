"""Shape the bank to the NHD margin and 3DEP terrain. All context is visual-only."""
import math

import numpy as np
import shapely as sh

from mesh import Surface, overlap, triangulate, write, write_top


def grid(poly, step):
    x0, y0, x1, y1 = poly.bounds
    x, y = np.mgrid[x0:x1:step, y0:y1:step].reshape(2, -1)
    boxes = sh.box(x, y, x+step, y+step)
    sh.prepare(poly)
    use = boxes[sh.intersects(poly, boxes)]
    parts = sh.intersection(use, poly, grid_size=.01)
    return triangulate(parts)


def banks(reach, dem, walk, out, rng):
    mask = reach.paving.buffer(17).simplify(.3)
    garden = reach.park.intersection(sh.box(540, -326, 890, -12))
    mask = mask.union(garden)
    river = reach.water.intersection(sh.box(485, -850, 1823.5, -3))
    # Close narrow slivers between path shoulders and both banks before
    # cutting water, road holds and outfalls out of this visual-only layer.
    extent = mask.union(river.buffer(16)).buffer(18).buffer(-18).difference(reach.omit)
    extent = extent.difference(reach.streets[339472].buffer(3).difference(reach.paving.buffer(1)))
    extent = extent.intersection(sh.box(485, -850, 1823.5, -3))
    # Estimate the water surface from interior DEM pixels. Outside the
    # hydrographic polygon, roll the terrain smoothly into its banks.
    xy, f = grid(extent.intersection(river), 4)
    channel = sh.contains_xy(river.buffer(-4), *xy.T)
    x = xy[channel, 0]
    z = dem(xy[channel])
    knots = np.arange(x.min(), x.max(), 25)
    levels = np.array([np.median(z[np.abs(x-k) < 35]) for k in knots if np.any(np.abs(x-k) < 35)])
    knots = np.array([k for k in knots if np.any(np.abs(x-k) < 35)])
    levels = np.minimum.accumulate(levels)

    def stage(pts):
        return np.interp(pts[:, 0], knots, levels)

    def tint(base, count, delta):
        return np.clip(base + rng.uniform(-delta, delta, (count, 1)), 0, 255)

    water = Surface(np.column_stack((xy, stage(xy))), f)
    write_top(out / 'Water.hall', water, tint([13, 53, 60], len(xy), 5))
    ground = extent.difference(reach.water).difference(reach.paving.buffer(-.15))
    xy, f = grid(ground, 3)
    distance = sh.distance(sh.points(xy), reach.water)
    h = stage(xy)
    raw = dem(xy)
    near = np.minimum(1, distance/3)
    z = (1-near)*(h+.045) + near*np.maximum(h+.045, raw)
    wz, d = walk.sample(xy)
    mix = np.clip((d-.25)/2.8, 0, 1)
    z = (1-mix)*(wz-.035) + mix*z
    color = np.full((len(xy), 3), [113., 98., 64.])
    for i, value in [(704, [54, 93, 31]), (705, [60, 101, 36]), (699, [112, 108, 44]),
                     (698, [100, 109, 52]), (1804, [91, 99, 48]), (702, [72, 89, 40]),
                     (701, [59, 78, 32]), (700, [65, 94, 34])]:
        color[sh.contains_xy(reach.land[i][1], *xy.T)] = value
    color[distance < 2] = [82, 64, 43]
    color[distance < .5] = [60, 45, 32]
    color[d < .35] = [116, 103, 78]
    # Leave at least 15 mm under the finished concrete. A local DEM spike
    # otherwise penetrates a few edge triangles even with a 35 mm shoulder.
    rows, dz = overlap(Surface(np.column_stack((xy, z)), f), walk)
    drop = np.zeros(len(z))
    for k in range(3):
        np.maximum.at(drop, f[rows, k], dz+.015)
    bank = Surface(np.column_stack((xy, z-drop)), f)
    write_top(out / 'Bank.hall', bank, tint(color, len(xy), 9))
    return bank


class Detail:
    """Small faceted round solids, with flat normals for the study material."""
    def __init__(self):
        self.triangles = []
        self.colors = []

    def add(self, verts, indices, rgb):
        self.triangles.append(verts[indices])
        self.colors.append(np.broadcast_to(rgb, (len(indices), 3, 3)))

    def rod(self, p, q, radii, rgb, sides=7):
        p, q = np.asarray(p), np.asarray(q)
        v = (q-p) / np.linalg.norm(q-p)
        a = np.cross(v, [0, 0, 1] if abs(v[2]) < .95 else [0, 1, 0])
        a /= np.linalg.norm(a)
        b = np.cross(v, a)
        i = np.arange(sides)
        j = (i+1) % sides
        theta = (i*2*math.pi/sides)[:, None]
        ring = a*np.cos(theta) + b*np.sin(theta)
        verts = np.vstack([p+radii[0]*ring, q+radii[1]*ring, p, q])
        n = sides
        indices = np.vstack([np.c_[i, i+n, j], np.c_[j, i+n, j+n],
                             np.c_[i, j, 2*n+i*0], np.c_[j+n, i+n, 2*n+1+i*0]])
        self.add(verts, indices, rgb)

    def save(self, path):
        xyz = np.vstack(self.triangles).reshape(-1, 3)
        write(path, xyz, np.arange(len(xyz)).reshape(-1, 3), np.vstack(self.colors).reshape(-1, 3))


def fascia(walk, out):
    """Close visible slab edges against the cut terrain. Visual only."""
    sides = Detail()
    boundary = sh.coverage_union_all(walk.tris)
    for part in sh.get_parts(sh.orient_polygons(boundary)):
        for ring in (part.exterior, *part.interiors):
            xy = sh.get_coordinates(ring)
            z, _ = walk.sample(xy)
            top = np.c_[xy, z]
            n = len(top)
            i = np.arange(n-1)
            vertices = np.vstack([top, top-[0, 0, .45]])
            faces = np.vstack([np.c_[i, i+1, i+n], np.c_[i+n, i+1, i+n+1]])
            sides.add(vertices, faces, [111, 101, 83])
    sides.save(out / 'Edges.hall')


def guards(reach, bank, walk, out):
    rails = Detail()
    steel, grip = [30, 43, 45], [136, 86, 38]
    # Only on verified access/ramp stretches, well clear of deck and junction cuts.
    for key, start, end in [(2873, 17, 55), (2875, 6, 45), (2876, 85, 129), (2876, 151, 217)]:
        line = reach.trails[key][1]
        stations = np.linspace(start, end, 1+math.ceil((end-start)/1.85))
        path = sh.get_coordinates(sh.line_interpolate_point(line, stations))
        _, normal = reach.axes(path)
        for side in (-1, 1):
            edge = path + side*1.88*normal
            z, gap = walk.sample(edge)
            soil, miss = bank.sample(edge)
            if min(gap) < .2 or max(miss) > .01:
                raise ValueError(f'Review rail placement on ramp {key}')
            for (x, y), base, surface in zip(edge, soil, z):
                rails.rod([x, y, base-.1], [x, y, surface+.89], [.045, .038], steel)
                rails.rod([x, y, base-.02], [x, y, base+.055], [.095, .085], steel)
            for height, r, color in [(.42, .017, steel), (.9, .023, grip)]:
                xyz = np.c_[edge, z+height]
                for p, q in zip(xyz, xyz[1:]):
                    rails.rod(p, q, [r, r], color, 10)
    rails.save(out / 'Handrails.hall')


def planting(reach, bank, walk, out, rng):
    plants = Detail()
    structures = sh.union_all(list(reach.bridges.values()))
    # Deterministic clusters within DPR habitat, no invented inventory sites.
    lo, hi = bank.xyz[:, :2].min(axis=0), bank.xyz[:, :2].max(axis=0)
    patches = 0
    for key in (699, 700, 701, 702, 1804):
        props, poly = reach.land[key]
        x, y, u, v = poly.bounds
        cover = props['VEGCOV_SHRUB'] or 0
        n = int((u-x)*(v-y)*(.05+cover*.0015))
        xy = rng.uniform(np.maximum([x, y], lo), np.minimum([u, v], hi), (n, 2))
        xy = xy[sh.contains_xy(poly, *xy.T)]
        roots, off = bank.sample(xy)
        _, d = walk.sample(xy)
        keep = (off < .005) & (d > 1.55) & ~sh.intersects(sh.points(xy), structures)
        for p in np.c_[xy, roots][keep]:
            patches += 1
            if rng.random() < cover*.01:
                # Low coyote willow and rabbitbrush, represented by leafy sprays.
                for i in range(8):
                    a = i*2.4
                    tilt = np.array([math.cos(a), math.sin(a), 0])
                    stem = p + tilt*rng.uniform(.15, .58) + [0, 0, rng.uniform(.38, 1.03)]
                    plants.rod(p-[0, 0, .08], stem, [.035, .006], [70, 85, 23], 3)
                    side = np.array([-tilt[1], tilt[0], 0])*.09
                    leaves = np.array([.64*stem+.36*p, stem+side, stem-side, stem+[0, 0, .18]])
                    plants.add(leaves, [[0, 1, 2], [1, 3, 2]], [72, 116, 36])
            else:
                # Fine grass clumps with fanned blades.
                for a in range(4):
                    tip = p + [.24*math.cos(a*2.4), .24*math.sin(a*2.4), rng.uniform(.18, .51)]
                    plants.rod(p-[0, 0, .075], tip, [.043, .003], [122, 126, 49], 3)
    print(f'{patches} low habitat clusters')
    plants.save(out / 'Planting.hall')
