"""Plan and design grades. All distances in district metres, positive Y south."""
import json
from pathlib import Path

import numpy as np
import shapely as sh

SOURCE = json.loads(Path(__file__).with_name("reach.json").read_text())
RAW = {k: sh.LineString(v["xy"]) for k, v in SOURCE["paths"].items()}
WIDTH = {k: v["width"] for k, v in SOURCE["paths"].items()}
DATUM = 1583.62
# Selected 3DEP controls rounded and fitted to level noses and flush junctions.
# Stations refer to original lengths. No deck samples drive the landings.
PROFILE = {
    "5714c": [(0, DATUM), (5, DATUM), (36, 1582.19), (50, 1582.16),
              (125, 1582.51), (200, 1583.06), (238, 1583.06), (257, 1582.83),
              (282, 1581.99), (303, 1581.54), (328, 1580.88), (359, 1581.1),
              (386, 1581.14), (415, 1581.14)],
    "5714b": [(0, 1581.14), (8, 1581.14), (15, 1581.26), (40, 1582.34),
              (46, 1582.48), (53, 1582.48)],
    "5714a": [(0, 1582.48), (7, 1582.48), (24, 1582.2), (41, 1582.06),
              (68, 1581.86), (94, 1581.86), (109, 1582.01)],
    "1585": [(0, 1581.14), (5.75, 1581.14), (42.25, 1584.12), (45, 1584.12)],
    "5713": [(0, 1582.48), (6, 1582.48), (15, 1582.69), (26, 1582.6),
             (51, 1582.28), (122, 1582.61), (175, 1582.93), (222, 1582.93),
             (272, 1583.1), (323, 1583.37)],
    "5715": [(0, 1582.93), (6, 1582.93), (40, 1584.82), (74, 1586.48),
             (111, 1588.32)],
}


def adjusted(key, line):
    # Reference water cuts the 10 ft path edge. Ease the walk inland at the toe.
    if key not in ("5714c", "5714b", "1585"):
        return line
    points = sh.get_coordinates(line.segmentize(2))
    station = sh.line_locate_point(line, sh.points(points))
    if key == "5714c":
        f = (station - 378) / 21
    else:
        f = 1 - station / (18 if key == "1585" else 21)
    f = np.clip(f, 0, 1)
    points[:, 0] -= 2.15 * f*f*(3 - 2*f)
    return sh.LineString(points).simplify(.042)


PATHS = {k: adjusted(k, g) for k, g in RAW.items()}
KEYS = list(PATHS)
STRUCTURE = {int(k): sh.Polygon(xy) for k, xy in SOURCE["structures"].items()}
HOLDS = sh.union_all([STRUCTURE[k] for k in (31, 485, 740, 742)])
LAND = {int(k): sh.union_all([sh.Polygon(a, b) for a, *b in rings])
        for k, rings in SOURCE["land"].items()}
RIVER = sh.union_all([sh.Polygon(a, b) for a, *b in SOURCE["river"]])
CHANNEL = LAND[874]
LIMIT = sh.box(-1100, 1900, -580, 2469.078)
# Union before tessellation so branch mouths don't overlap or share a crack.
WALK = sh.union_all([line.buffer(WIDTH[key]/2, cap_style="flat")
                     for key, line in PATHS.items()]).difference(HOLDS.buffer(.2)) & LIMIT


def projection(xy):
    """Return nearest branch, station in profile metres, and transverse distance."""
    p = sh.points(xy)
    dist = np.array([sh.distance(p, g) for g in PATHS.values()])
    index = np.argmin(dist, axis=0)
    station = np.zeros(len(xy))
    for i, (k, g) in enumerate(PATHS.items()):
        use = index == i
        # At short GIS kinks, project on a local chord to avoid step changes in Z.
        if k == "1585":
            a, b = np.asarray([g.coords[0], g.coords[-1]])
            station[use] = (xy[use] - a) @ (b-a) / np.linalg.norm(b-a)
            continue
        s = sh.line_locate_point(g, p[use])
        lo = np.maximum(0, s - 2.5)
        hi = np.minimum(s + 2.5, g.length)
        a = sh.get_coordinates(sh.line_interpolate_point(g, lo))
        v = sh.get_coordinates(sh.line_interpolate_point(g, hi)) - a
        t = ((xy[use] - a) * v).sum(axis=1) / (v*v).sum(axis=1)
        station[use] = (lo + t*(hi-lo)) * RAW[k].length / g.length
    return index, station, dist.min(axis=0)


def grade(xy):
    index, station, offset = projection(xy)
    height = np.zeros(len(xy))
    half = np.zeros(len(xy))
    for i, k in enumerate(KEYS):
        use = index == i
        height[use] = np.interp(station[use], *zip(*PROFILE[k])) - DATUM
        half[use] = WIDTH[k]/2
    return height, offset - half


def triangulate(poly, step):
    parts = sh.get_parts(poly.segmentize(step))
    faces = sh.get_parts(sh.constrained_delaunay_triangles(parts))
    return sh.get_coordinates(faces).reshape(-1, 4, 2)[:, :3, :]
