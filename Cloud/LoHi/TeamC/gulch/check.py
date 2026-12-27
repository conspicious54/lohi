"""Check exported HALL geometry and walk every leg in both directions."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.ops import substring

from geometry import CHANNEL, HOLDS, PATHS, RAW, RIVER, SOURCE, STRUCTURE, WALK, WIDTH

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "Pipeline"))
import hall

if not __debug__:
    raise SystemExit("Run without -O")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
args = parser.parse_args()


def load(name):
    file = args.folder / f"{name}.hall"
    assert all(not (r["degenerate"] or r["opposed_normals"]) for r in hall.inspect(file))
    (_, vertices, faces), = hall.sections(file)
    return vertices["pos"][faces].astype(float)*.01


tri = load("Concrete")
faces = sh.polygons(tri[:, :, :2])
mesh = sh.coverage_union_all(faces)
assert mesh.is_valid and len(mesh.geoms) == 5
assert mesh.symmetric_difference(WALK).area < .08
assert mesh.disjoint(RIVER) and mesh.disjoint(CHANNEL) and mesh.distance(HOLDS) > .199
# HALL is a triangle soup. All copies of a shared XY must have identical height.
assert len(np.unique(tri.reshape(-1, 3), axis=0)) == len(np.unique(tri[:, :, :2].reshape(-1, 2), axis=0))
origin = tri[:, 0]
normals = np.cross(tri[:, 2] - origin, tri[:, 1] - origin)
assert (normals[:, 2] > 0).all()
gradient = -normals[:, :2]/normals[:, 2:]
slope = np.linalg.norm(gradient, axis=1)
assert slope.max() < 1/12
print(f"{len(faces)} walking triangles, {mesh.area:.3f} m², {slope.max():.3%} maximum face grade")
print(f"Platte setback {mesh.distance(RIVER):.3f} m, channel setback {mesh.distance(CHANNEL):.3f} m")

# No plant or rail triangle, even above the head, may overhang the walkway.
for asset in ("Plants", "Rails", "WaterReference", "Banks", "Shore", "SlabEdges"):
    obj = load(asset)
    outlines = sh.convex_hull(sh.multipoints(obj[:, :, :2]))
    index = sh.STRtree(outlines)
    assert not len(index.query(HOLDS, predicate="intersects")), asset
    if asset == "SlabEdges":
        assert np.max(sh.distance(sh.points(obj[:, 0, :2]), mesh.boundary)) < .001
        continue
    ids = index.query(mesh, predicate="dwithin", distance=.8)
    if asset == "Banks":
        # Ground and concrete have a common edge, allowing 1 mm of grid rounding.
        assert not sh.intersects(outlines[ids], mesh.buffer(-.001)).any()
    elif len(ids):
        clearance = sh.distance(mesh, outlines[ids]).min()
        assert clearance > .12, asset
        print(f"{asset} plan clearance {clearance:.3f} m")


tree = sh.STRtree(faces)


def raycast(xy):
    point, face = tree.query(sh.points(xy), predicate="intersects")
    assert len(np.unique(point)) == len(xy), "uncovered station"
    a = origin[face]
    z = np.zeros(len(xy))
    z[point] = a[:, 2] + ((xy[point]-a[:, :2])*gradient[face]).sum(axis=1)
    return z


def walk(line):
    station = np.linspace(.01, line.length-.01, int(np.ceil(line.length/.25))+1)
    xy = sh.get_coordinates(sh.line_interpolate_point(line, station))
    z = raycast(xy)
    dz = np.diff(z)
    grade = dz / np.linalg.norm(np.diff(xy, axis=0), axis=1)
    assert np.abs(grade).max() < 1/12
    assert np.abs(dz).max() < .022
    return z, max(0, grade.max())


def crossfall(line, width):
    """Compare near-edge Z across the path at half-metre intervals."""
    station = np.linspace(0, line.length, int(np.ceil(line.length/.5))+1)

    def at(delta):
        s = np.clip(station+delta, 0, line.length)
        return sh.get_coordinates(sh.line_interpolate_point(line, s))

    tangent = at(.5) - at(-.5)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    normal *= (.5*width-.01) / np.linalg.norm(normal, axis=1)[:, None]
    dz = raycast(at(0)+normal) - raycast(at(0)-normal)
    return len(dz), np.max(np.abs(dz))/(width-.02)


count = 0
sections = 0
max_cross = 0
total = 0
for key, path in PATHS.items():
    parts = sh.get_parts(path.intersection(mesh))
    assert len(parts) == {"5714c": 2, "5714a": 3, "5713": 2}.get(key, 1)
    assert (path - mesh - HOLDS.buffer(.201)).length < .001
    for part in parts:
        # Exclude the oblique cuts where the measurement circle would cross the cap.
        end = 4 if key == "5713" and part.length < 30 else 2.3
        inner = substring(part, 2.3, part.length-end)
        width = 2*inner.distance(mesh.boundary)
        assert width >= WIDTH[key] - .009
        pairs, transverse = crossfall(inner, WIDTH[key])
        assert transverse < .02
        max_cross = max(max_cross, transverse)
        sections += pairs
        up, rise = walk(part)
        back, fall = walk(part.reverse())
        assert np.allclose(up, back[::-1], atol=1e-5)
        count += len(up)+len(back)
        total += part.length
        print(f"{key:5} {part.length:7.3f} m, clear {width:.3f} m, uphill {rise:.2%} / {fall:.2%}")
print(f"{count} probes over {total:.3f} unique metres")
print(f"{sections} transverse pairs, {max_cross:.3%} maximum sampled cross slope")

# The three joints must survive the export. No joins to a nearby street or deck.
for branch, parent in (("1585", "5714b"), ("5713", "5714a"), ("5715", "5713")):
    point = sh.Point(PATHS[branch].coords[0])
    assert PATHS[parent].distance(point) < .001 and mesh.contains(point.buffer(1.15))
    links = [g for g in PATHS.values() if point.distance(g) < .001]
    assert len(links) == (2 if branch == "5715" else 3)
    # For every ordered pair, arrive on one arm and depart on the other.
    arms = []
    for g in links:
        s = g.project(point)
        for target in (s-4, s+4):
            if 0 <= target <= g.length:
                arms.append(substring(g, s, target))
    assert len(arms) == 3
    for a in arms:
        for b in arms:
            if a is not b:
                walk(sh.LineString([*a.coords[::-1], *b.coords[1:]]))
    ring = sh.get_coordinates(point.buffer(.5).exterior)
    assert np.ptp(raycast(ring)) < .001
for key, line in ((485, "5714c"), (31, "5714a"), (740, "5714a"), (742, "5713")):
    gap = STRUCTURE[key] & RAW[line]
    assert gap.length > 3 and mesh.disjoint(gap)
    print(f"Hold {key}: {gap.length:.3f} m mapped overlap")
hold = sh.LineString(SOURCE["colfax_hold"])
assert abs(hold.length - 10.717) < .002 and hold.intersection(mesh).length < .001
print(f"Colfax ramp stops {hold.length:.3f} m from street reference")
seam = np.array([-634.361, 1916.090])
normal = np.array([6.903, 1.888])
edge = seam + np.array([[-1], [1]])*normal*1.524/np.linalg.norm(normal)
for point in edge:
    assert np.min(np.linalg.norm(tri.reshape(-1, 3) - [*point, 0], axis=1)) < .0002

# Verify the placement files against the baked terrain, independently of export.
with (args.folder / "Gulch.trees").open() as file:
    transforms = list(csv.reader(file))
with (args.folder / "GulchSites.csv").open() as file:
    sites = list(csv.DictReader(file))
with (args.folder / "GulchTrunks.csv").open() as file:
    trunks = list(csv.DictReader(file))
inventory = {t["site_id"]: t for t in SOURCE["trees"]}
assert len(sites) == len(inventory) == len({s["site_id"] for s in sites})
eligible = [s for s in sites if s["review"] == "candidate"]
assert len(transforms) == len(trunks) == len(eligible) == 11
for row in sites:
    record = inventory[row["site_id"]]
    assert (float(row["x_m"]), float(row["y_m"])) == (record["x"], record["y"])
    assert row["species"] == record["species"]
    assert bool(row["grove_row"]) == (row["review"] == "candidate")

ground = load("Banks")
index = sh.STRtree(sh.polygons(ground[:, :, :2]))
clear = []
for i, (item, site, trunk) in enumerate(zip(transforms, eligible, trunks), 1):
    assert int(site["grove_row"]) == int(trunk["grove_row"]) == i
    assert site["site_id"] == trunk["site_id"]
    assert site["species"] in {"Cottonwood, Plains", "Cottonwood, Narrowleaf"}
    variant, x, y, z, scale, yaw = map(float, item)
    assert variant in (0, 1, 2) and 0 <= yaw < 360 and 0 < scale < 2
    assert abs(scale*10-float(site["height_m"])) < 1e-6
    assert item[1:4] == [trunk[k] for k in ("x_cm", "y_cm", "z_cm")]
    point = sh.Point(x/100, y/100)
    assert point.distance(sh.Point(float(site["x_m"]), float(site["y_m"]))) < 1e-5
    hits = index.query(point, predicate="intersects")
    assert len(hits)
    for k in hits:
        face = ground[k]
        weights = np.linalg.solve(np.column_stack((face[:, :2], np.ones(3))).T,
                                  [point.x, point.y, 1])
        assert abs(weights @ face[:, 2] - z/100) < .00001
    radius = float(trunk["review_radius_cm"])/100
    assert abs(radius - .24*scale) < .00001
    assert point.distance(CHANNEL | HOLDS | RIVER) > radius
    clear.append(mesh.distance(point) - radius)
assert min(clear) > 2
print(f"{len(clear)} matched Grove candidates, minimum trunk to concrete {min(clear):.3f} m")
