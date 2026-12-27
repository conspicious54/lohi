"""Audit the triangles reimported from Boulder.glb. Requires Shapely 2 and NumPy."""

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from frontages import RECORDS, SITES, WALKS
from shapely.geometry import LineString, Point, Polygon, box

ALLOWED = {"1513": 37074, "1539": 37074, "2559": 38962, "1636": 39115, "2560": 40140}
RESERVED = {45520, 38776, 38961, 37715}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def uv(east, south):
    return ((east - south) / math.sqrt(2), (-east - south) / math.sqrt(2))


def district_box(x1, y1, x2, y2):
    return Polygon([uv(x, y) for x, y in box(x1, y1, x2, y2).exterior.coords])


def restrictions():
    # These are intentionally larger than the coordinated footprints and arrival areas.
    protected = RECORDS["protected"]
    return {
        "45520 Avanti and Pecos approach": district_box(254.4, -244.9, 291.7, -214.3).buffer(16),
        "38776 Little Man and plaza": Polygon(protected["38776"])
        .union(district_box(-158, 70, -143, 91))
        .buffer(8),
        "38961 Linger both levels and arrival": district_box(-205.2, 70.2, -163.7, 103.6).buffer(
            12
        ),
        "37715 Line 28": Polygon(protected["37715"]).buffer(4),
        "Highland Bridge approach at Central": Point(uv(1.2, 208.2)).buffer(28),
    }


def footprint(t):
    # Vertical triangles have zero projected area. Their edges are carried by the
    # adjoining faces of each closed solid. Snap only at submillimetre precision.
    poly = sh.polygons(t[:, :, :2])
    return sh.union_all(poly[sh.area(poly) > 1e-10], grid_size=0.0001)


def approach(entry, stairs, obstacles):
    start = np.array(entry["start"])
    u = np.array(entry["tangent"])
    v = np.array([u[1], -u[0]])
    route = WALKS["15th" if start[1] > 0 else "16th"]
    join = LineString([start, start + 6 * v]).intersection(LineString(route))
    require(join.geom_type == "Point" and not join.is_empty, "Approach misses walk")
    length = join.distance(Point(start))
    corridor = LineString([join, start + 0.68 * v]).buffer(0.34)
    require(obstacles.disjoint(corridor), "Headroom or approach blocked " + entry["site"])
    samples = np.linspace(length, 0.68, math.ceil((length - 0.68) / 0.01) + 1)
    high = np.zeros((3, len(samples)))
    count = entry["steps"]
    if count:
        t = stairs[entry["site"]]
        normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        tops = t[normals[:, 2] > 1e-6]
        require(len(tops) == count * 2, "Expected two top triangles per rectangular tread")
        for j, offset in enumerate([-0.29, 0, 0.29]):
            points = start + samples[:, None] * v + offset * u
            for tri in tops:
                covered = sh.intersects_xy(Polygon(tri[:, :2]), points[:, 0], points[:, 1])
                high[j, covered] = np.maximum(high[j, covered], tri[0, 2])
        for i in range(count):
            edge = 1.18 + 0.33 * (count - 1 - i)
            region = (samples < edge - 0.001) & (
                samples > edge - (0.5 if i == count - 1 else 0.33) + 0.001
            )
            require(
                region.any() and np.allclose(high[:, region], 0.145 * (i + 1)), "Unsupported tread"
            )
    require(np.allclose(high[:, -1], 0.145 * count), "Missed landing")
    rise = np.abs(np.diff(high, axis=1)).max()
    require(rise <= 0.146, "Excessive rise")
    return {"site": entry["site"], "samples": int(high.size), "max_rise_m": round(float(rise), 4)}


def audit(folder):
    ids = {k: v["BUILDING_I"] for k, v in SITES.items()}
    require(ids == ALLOWED and RESERVED.isdisjoint(ids.values()), "Site assignment changed")
    t = {}
    with np.load(folder / "reload.npz", allow_pickle=False) as data:
        for key in data.files:
            prefix, addr, role = key.split("_")
            require(
                prefix == "Boulder"
                and addr in ALLOWED
                and role in {"shell", "steps", "roof", "detail"},
                "Unexpected object " + key,
            )
            a = data[key]
            require(
                a.ndim == 3 and a.shape[1:] == (3, 3) and np.isfinite(a).all(), "Invalid triangles"
            )
            require(
                np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).min() > 1e-8,
                "Degenerate face",
            )
            t[addr, role] = a
    entries = json.loads((folder / "entries.json").read_text())
    require(
        sorted(e["site"] for e in entries) == sorted([*ALLOWED, "2559", "2559"]), "Missing door"
    )
    steps = {e["site"]: e["steps"] for e in entries}
    require(steps == {"1513": 0, "1539": 1, "2559": 0, "1636": 2, "2560": 3}, "Step plan changed")
    require(len(t) == 18, "Incorrect mesh count")
    full = {}
    stats = {}
    barriers = []
    for k, item in SITES.items():
        geometry = np.concatenate([a for (key, role), a in t.items() if k == key])
        full[k] = footprint(geometry)
        roof = t[k, "roof"]
        require(len(roof) > 0 and len(t[k, "detail"]) > 0, "Empty roof or detail")
        body = footprint(t[k, "shell"])
        record = Polygon(item["outline"])
        iou = record.intersection(body).area / record.union(body).area
        require(iou > 0.925, "Shell fit " + k)
        for role in ["shell", "detail"]:
            mesh = t[k, role]
            barriers.append(mesh[mesh[:, :, 2].min(axis=1) < 2.1 + 0.145 * steps[k]])
        stats[k] = {
            "id": item["BUILDING_I"],
            "triangles": len(geometry),
            "shell_iou": round(iou, 5),
            "height_m": round(float(geometry[:, :, 2].max()), 3),
        }
    all_xy = sh.union_all(list(full.values()))
    clearance = min(a.distance(b) for a, b in itertools.combinations(full.values(), 2))
    require(clearance > 0.01, "Candidate overlap")

    def distances(mask):
        out = {}
        for name, g in mask.items():
            require(all_xy.disjoint(g), "Overlaps " + name)
            out[name] = round(all_xy.distance(g), 3)
        return out

    protected = distances(restrictions())
    adjacent = distances({k: Polygon(p) for k, p in RECORDS["neighbors"].items()})
    walks = distances({k: LineString(line).buffer(0.9) for k, line in WALKS.items()})
    streets = distances(
        {
            k: sh.union_all([LineString(g) for g in lines])
            for k, lines in RECORDS["centerlines"].items()
        }
    )
    require(min(streets.values()) > 5.5, "Review road proximity")
    obstacles = footprint(np.concatenate(barriers))
    stairs = {k: a for (k, role), a in t.items() if role == "steps"}
    tests = [approach(e, stairs, obstacles) for e in entries]
    return {
        "triangles": sum(map(len, t.values())),
        "meshes": len(t),
        "sites": stats,
        "clearance_m": {
            "other_candidate": round(clearance, 3),
            "protected": protected,
            "adjacent": adjacent,
            "walk_edges": walks,
            "street_centerlines": streets,
        },
        "walk_length_m": round(sum(LineString(p).length for p in WALKS.values()), 2),
        "entry_tests": tests,
        "sample_count": sum(r["samples"] for r in tests),
    }


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
