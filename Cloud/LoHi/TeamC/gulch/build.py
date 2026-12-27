"""Build private HALL meshes in a new directory. No files are fetched or installed."""
import argparse
import math
from pathlib import Path
import random
import struct
import sys

import numpy as np
from PIL import Image
import shapely as sh

from geometry import (CHANNEL, DATUM, HOLDS, LAND, LIMIT, PATHS, PROFILE, RIVER,
                      STRUCTURE, WALK, grade, triangulate)

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Pipeline"))
import hall
import groves

rng = random.Random(5715)


def save(out, name, xyz, colors):
    # Project HALL is clockwise, with positions encoded as float centimetres.
    tri = (np.array(xyz)*100).astype("<f4").astype("f8")
    norm = np.cross(tri[:, 2] - tri[:, 0], tri[:, 1] - tri[:, 0])
    size = np.linalg.norm(norm, axis=1)
    if np.min(size) < 2e-6:
        raise ValueError(f"{name} has collapsed faces")
    v = np.zeros((len(tri), 3), dtype=hall.VERTEX)
    v["pos"] = tri
    v["uv"] = tri[:, :, :2] / 300
    v["norm"] = (norm/size[:, None])[:, None]
    rgb = np.clip(colors, 0, 255).astype("u1")
    v["rgb"] = rgb[:, None] if rgb.ndim == 2 else rgb
    with (out / f"{name}.hall").open("xb") as file:
        file.write(struct.pack("<III", 1, v.size, v.size))
        v.tofile(file)
        np.arange(v.size, dtype="<u4").tofile(file)
    print(name, len(tri), "triangles")
    return tri*.01


def lift(tri, z):
    return np.dstack([tri, z.reshape(-1, 3)])


def skirt(tri, drop, only_water=False):
    """Join open edges to the shoulder or down to the water reference."""
    sides = []
    a0 = tri.reshape(-1, 3)
    b0 = np.roll(tri, -1, axis=1).reshape(-1, 3)
    _, nodes = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    rows = nodes.reshape(-1, 3)
    pairs = np.column_stack((rows.ravel(), np.roll(rows, -1, axis=1).ravel()))
    _, first, counts = np.unique(np.sort(pairs, axis=1), axis=0,
                                 return_index=True, return_counts=True)
    ids = first[counts == 1]
    if only_water:
        edges = sh.linestrings(np.stack((a0[ids, :2], b0[ids, :2]), axis=1))
        ids = ids[sh.covers(RIVER.buffer(.001), edges)]
    for a, b in zip(a0[ids], b0[ids]):
        low_a, low_b = a.copy(), b.copy()
        low_a[2], low_b[2] = drop(a), drop(b)
        sides.extend([(a, low_b, b), (a, low_a, low_b)])
    return sides


def walk_mesh(out):
    tri = triangulate(WALK, 1.1)
    z, _ = grade(tri.reshape(-1, 2))
    colors = [[153 + c, 142 + c, 121 + c] for c in
              (rng.randrange(-4, 5) for _ in tri)]
    slab = lift(tri, z)
    save(out, "Concrete", slab, colors)
    sides = skirt(slab, lambda p: p[2] - .16)
    save(out, "SlabEdges", sides, [[106, 96, 77]]*len(sides))


class Terrain:
    def __init__(self, path):
        self.raster = None
        if path:
            with Image.open(path) as im:
                if (im.mode != "F" or im.size != (515, 657) or
                        not np.allclose(im.tag_v2[33922][3:5], [-105.022, 39.7434],
                                        rtol=0, atol=1e-8)):
                    raise ValueError("Expected the specified 3DEP F32 extent")
                self.raster = np.asarray(im)

    def height(self, xy):
        z, edge = grade(xy)
        # Blend the earth between the two different grades rather than snapping
        # each grid vertex to whichever centreline is a little nearer.
        at_ramp = (xy[:, 0] < -730) & (xy[:, 0] > -750) & (xy[:, 1] > 2265) & (xy[:, 1] < 2314)
        if at_ramp.any():
            p = sh.points(xy[at_ramp])
            ramp = PATHS["1585"]
            gap1 = np.maximum(0, sh.distance(p, ramp) - 1.2192)
            gap2 = np.maximum(0, sh.distance(p, PATHS["5714c"]) - 1.524)
            a, b = np.asarray([ramp.coords[0], ramp.coords[-1]])
            between = np.clip(((xy[at_ramp] - a) @ (b-a)) / np.linalg.norm(b-a), 0, 45)
            rise = np.interp(between, *zip(*PROFILE["1585"])) - DATUM
            lower = np.interp(sh.line_locate_point(PATHS["5714c"], p),
                              *zip(*PROFILE["5714c"])) - DATUM
            weight = np.clip((gap1-.4)/np.maximum(gap1+gap2-.8, .001), 0, 1)
            blend = rise + weight*(lower-rise)
            between_paths = (gap1+gap2) < 6.8
            z[at_ramp] = np.where(between_paths, blend, z[at_ramp])
        if self.raster is not None:
            x, y = xy.T
            lon = -105.0093008 + x/(111320*math.cos(math.radians(39.76018)))
            lat = 39.76018 - y/111320
            u = np.floor((lon + 105.022)*515/.006).astype(int)
            v = np.floor((39.7434-lat)*657/.0059).astype(int)
            sample = self.raster[v, u] - DATUM
            if not np.all(np.isfinite(sample) & (abs(sample) < 20)):
                raise ValueError("3DEP no-data or invalid sample")
            z += np.clip((edge-.5)/3, 0, 1) * (sample - z)
        else:
            river = sh.distance(sh.points(xy), RIVER)
            creek = sh.distance(sh.points(xy), CHANNEL)
            z -= np.clip((edge - .5)/3, 0, 1) * 1.6 * np.clip(1 - np.minimum(river, creek)/4, 0, 1)
        return z - .055


def ground_mesh(out, terrain):
    # Limit setting to the reach. Trim around deck holds and disputed overlaps.
    start, following = np.array(PATHS["5714c"].coords[:2])
    along = (following-start)/np.linalg.norm(following-start)
    across = np.array([-along[1], along[0]])
    window = sh.Polygon([start + i*along + j*across
                         for i, j in ((0, -600), (0, 600), (950, 600), (950, -600))])
    crop = (WALK.buffer(16) & LIMIT & window) - HOLDS.buffer(.2)
    roads = STRUCTURE[230] | STRUCTURE[587]
    bank = (crop - WALK - RIVER) - (roads - WALK.buffer(1))
    # A narrow piece of the opposite bank falls in the crop near the junction.
    bank = sh.union_all([part for part in sh.get_parts(bank) if part.intersects(WALK)])
    # Clip each cell so the scene mesh has no ground triangles beneath the walk.
    x, y = np.mgrid[-1080:-600:1.5, 1900:2470:1.5].reshape(2, -1)
    use = sh.intersects_xy(bank.buffer(1.2), x + .75, y + .75)
    x, y = x[use], y[use]
    pieces = sh.get_parts(sh.intersection(sh.box(x, y, x+1.5, y+1.5), bank, grid_size=.001))
    faces = sh.get_parts(sh.constrained_delaunay_triangles(pieces))
    tri = sh.get_coordinates(faces[sh.area(faces) > 1e-7]).reshape(-1, 4, 2)[:, :3]
    points, inv = np.unique(tri.reshape(-1, 2), return_inverse=True, axis=0)
    z = terrain.height(points)[inv]
    x, y = points.T
    colors = np.tile([73, 79, 40], (len(points), 1))
    for k, color in [(871, [101, 108, 38]), (872, [47, 72, 23]),
                     (873, [69, 97, 35]), (874, [123, 89, 51])]:
        colors[sh.contains_xy(LAND[k], x, y)] = color
    colors[sh.contains_xy(WALK.buffer(.12), x, y)] = [91, 81, 57]
    colors[sh.contains_xy(RIVER.buffer(.65), x, y)] = [79, 67, 49]
    colors += np.random.default_rng(5713).integers(-5, 6, (len(points), 1))
    soil = lift(tri, z)
    exported = save(out, "Banks", soil, colors[inv].reshape(-1, 3, 3))
    groves.export(out, exported)
    # Near the ramp the bank is narrow. Continue the clipped edge to below water.
    sides = skirt(soil, lambda p: min(p[2]-.08, 1577.8-DATUM), True)
    save(out, "Shore", sides, [[63, 51, 38]]*len(sides))
    # Render reference only. Clip the Platte to the review corridor.
    water = triangulate(sh.set_precision(crop & RIVER, .01).simplify(.03), 1.8)
    level = (1578.6 - DATUM) + (water[:, :, 1] - 2320) * .0008
    save(out, "WaterReference", lift(water, level), [[16, 58, 67]]*len(water))
    return bank, roads


class Details:
    def __init__(self):
        self.faces, self.colors = [], []

    def tube(self, a, b, radius, color, sides=7):
        a, b = np.array(a), np.array(b)
        axis = b - a
        u = np.cross(axis, [0, 1, 0] if abs(axis[2]) > .01 else [0, 0, 1])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)/np.linalg.norm(axis)
        for i in range(sides):
            p, q = [radius * (math.cos(t)*u + math.sin(t)*v)
                    for t in (i*math.tau/sides, (i+1)*math.tau/sides)]
            self.faces.extend([[a+p, b+q, a+q], [a+p, b+p, b+q],
                               [a, a+p, a+q], [b, b+q, b+p]])
            self.colors.extend([color]*4)

    def tuft(self, center, radius, height, color):
        # Tapered clumps for grasses and low willow thickets.
        x, y, z = center
        top = (x+.15*radius, y, z+height)
        mid = [(x+radius*math.cos(t), y+radius*math.sin(t),
                z+height*rng.uniform(.29, .67)) for t in np.arange(6)*math.tau/6]
        for a, b in zip(mid, mid[1:] + mid[:1]):
            self.faces.extend([[center, a, b], [top, b, a]])
            self.colors.extend([color, np.array(color)*1.13])


def rails(out):
    # Two separate handrails. Leave both landings clear of end posts.
    steel = (23, 34, 33)
    mesh = Details()
    for sign in (-1, 1):
        side = PATHS["1585"].offset_curve(sign*1.48)
        points = sh.get_coordinates(sh.line_interpolate_point(side, np.linspace(5.1, side.length-1.8, 23)))
        height, _ = grade(points)
        previous = None
        for (x, y), z in zip(points, height):
            top = (x, y, z+.9)
            mesh.tube((x, y, z-.19), top, .037, steel)
            mesh.tube((x, y, z-.085), (x, y, z+.04), .088, (67, 61, 52))
            if previous:
                mesh.tube(previous, top, .023, (30, 48, 45), 10)
            previous = top
    save(out, "Rails", mesh.faces, mesh.colors)


def plants(out, terrain, bank, roads):
    mesh = Details()
    for key, density, color in [(871, .36, (107, 122, 37)), (872, .84, (40, 82, 24)),
                                (873, .9, (76, 109, 39))]:
        zone = LAND[key] & (bank - WALK.buffer(1) - roads - HOLDS.buffer(1.5))
        x0, y0, x1, y1 = zone.bounds
        cand = np.random.default_rng(key).uniform((x0, y0), (x1, y1),
                                                   (int((x1-x0)*(y1-y0)*density), 2))
        xy = cand[sh.contains_xy(zone, *cand.T)]
        for (x, y), z in zip(xy, terrain.height(xy)):
            h = rng.uniform(.42, 1.45) if key == 872 else rng.uniform(.28, .68)
            for dx, dy in ((0, 0), (.16, -.15), (-.22, .12)):
                mesh.tuft((x+dx, y+dy, z-.21), h*.28, h*rng.uniform(.8, 1.3), color)
    save(out, "Plants", mesh.faces, mesh.colors)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--dem", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    terrain = Terrain(args.dem)
    walk_mesh(args.out)
    boundary, road_mask = ground_mesh(args.out, terrain)
    rails(args.out)
    plants(args.out, terrain, boundary, road_mask)
