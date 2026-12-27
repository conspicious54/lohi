"""Independent review of the proposal GLB with NumPy and Shapely 2."""

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import shapely as sh


def check(condition, why):
    if not condition:
        raise ValueError(why)


def meshes(path):
    """Read Blender's tightly packed, untransformed local GLB export only."""
    buf = path.read_bytes()
    check(struct.unpack_from("<4sII", buf) == (b"glTF", 2, len(buf)), "GLB header")
    size, kind = struct.unpack_from("<I4s", buf, 12)
    check(kind == b"JSON", "GLB JSON")
    doc = json.loads(buf[20 : 20 + size])
    length, kind = struct.unpack_from("<I4s", buf, 20 + size)
    data = memoryview(buf)[28 + size :]
    check(kind == b"BIN\0" and len(data) == length, "binary chunk")
    check(len(doc["nodes"]) == len(doc["meshes"]) == 8, "unexpected context or missing mesh")
    check(not doc.get("images"), "unexpected images")

    def read(idx, normal=False):
        ac = doc["accessors"][idx]
        v = doc["bufferViews"][ac["bufferView"]]
        check(v["buffer"] == 0 and "byteStride" not in v and "sparse" not in ac, "packing")
        start = v.get("byteOffset", 0) + ac.get("byteOffset", 0)
        dtype = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[ac["componentType"]]
        n = {"SCALAR": 1, "VEC3": 3}[ac["type"]]
        array = np.frombuffer(data, dtype, ac["count"] * n, start)
        if n == 1:
            check(array.dtype.kind == "u" and array.size % 3 == 0, "indices")
            return array.reshape(-1, 3)
        check(array.dtype.kind == "f" and np.isfinite(array).all(), "positions or normals")
        xyz = array.reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]
        if normal:
            check(np.allclose(np.linalg.norm(xyz, axis=1), 1, atol=1e-4), "normal length")
        return xyz

    result = {}
    for node in doc["nodes"]:
        check(set(node) == {"name", "mesh"} and node["name"].startswith("38776 "), "node transform")
        parts = []
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            check(primitive.get("mode", 4) == 4, "non-triangle geometry")
            attrs = primitive["attributes"]
            pos, norm = read(attrs["POSITION"]), read(attrs["NORMAL"], normal=True)
            idx = read(primitive["indices"])
            check(len(pos) == len(norm) and idx.max() < len(pos), "index range")
            tri = pos[idx]
            cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            check((np.linalg.norm(cross, axis=1) > 1e-10).all(), node["name"] + " degenerate faces")
            check(
                ((cross * norm[idx].mean(axis=1)).sum(axis=1) > 0).all(), node["name"] + " winding"
            )
            parts.append(tri)
        result[node["name"].removeprefix("38776 ")] = np.concatenate(parts)
    return result


def audit(path):
    data = json.loads(Path(__file__).with_name("site.json").read_text())
    geometry = meshes(path)
    triangles = np.concatenate(list(geometry.values()))
    vertices = triangles.reshape(-1, 3)
    envelope = sh.MultiPoint(vertices[:, :2]).convex_hull
    parcel = sh.Polygon(data["parcel"])
    check(parcel.contains(envelope), "outside 1575 Boulder parcel")
    records = {b["id"]: sh.Polygon(b["outline"]) for b in data["buildings"]}
    target = records.pop(38776)
    clear = {str(k): round(float(envelope.distance(poly)), 3) for k, poly in records.items()}
    streets = {
        k: round(envelope.distance(sh.LineString(line)), 3) for k, line in data["streets"].items()
    }
    check(min(clear.values()) > 0.1 and min(streets.values()) > 8, "context conflict")
    check(abs(vertices[:, 2].max() - 9.144) < 0.001, "city height")
    bx, by = data["district_m"]
    xmin, ymin, xmax, ymax = envelope.bounds
    bounds = [xmin + bx, by - ymax, xmax + bx, by - ymin]
    check(
        bounds[0] >= -157.1 and bounds[1] >= 71 and bounds[2] <= -144 and bounds[3] <= 90,
        "outside reservation",
    )

    barrel = geometry["barrel"]
    base = barrel[np.abs(barrel[:, :, 2]) < 1e-6]
    outline = sh.MultiPoint(base[:, :2]).convex_hull
    iou = outline.intersection(target).area / outline.union(target).area
    check(iou > 0.98, "base footprint fit")

    # Include vertical faces whose XY projection collapses to a line, and
    # conservatively include entire faces crossing the walking height interval.
    floor = geometry["pavement"]
    flat = np.ptp(floor[:, :, 2], axis=1) < 1e-6
    upward = np.cross(floor[:, 1] - floor[:, 0], floor[:, 2] - floor[:, 0])[:, 2] > 0
    tops = floor[flat & upward & (floor[:, :, 2].min(axis=1) >= -0.00401)]
    support = sh.union_all(sh.polygons(tops[:, :, :2]))
    solids = np.concatenate([g for key, g in geometry.items() if key != "pavement"])

    def occupied(low, high):
        keep = (solids[:, :, 2].max(axis=1) > low) & (solids[:, :, 2].min(axis=1) < high)
        return sh.convex_hull(sh.polygons(solids[keep, :, :2]))

    obstacles = occupied(0.001, 2.2)
    handover = occupied(1.36, 1.89)

    def xy(angle, r=3.245):
        a = math.radians(angle)
        return (math.cos(a) * r, math.sin(a) * r)

    def distance_to_obstacles(line):
        return float(sh.distance(obstacles, line).min())

    results = {}
    for a in (-34, 8, 50, 92, 134):
        direction = 1 if a >= 50 else -1
        path = [(3.718, 3.665), (2.84, 3.08), xy(50)]
        path.extend(xy(t) for t in range(50 + direction * 7, a + direction, 7 * direction))
        path.append(xy(a, 3.13))
        route = sh.LineString(path)
        clearance = distance_to_obstacles(route)
        check(clearance > 0.38, f"bay {a} clearance {clearance}")
        check(support.covers(route.buffer(0.38)), f"bay {a} slab support")
        # A walk-up window must actually be open above its ledge. This probe
        # ends before the internal shelf and avoids the side-mounted register.
        side = np.asarray(xy(a + 90, 0.4))
        near, far = np.asarray(xy(a, 2.16)), np.asarray(xy(a, 3.13))
        aperture = sh.Polygon([near - side, near + side, far + side, far - side])
        check(not sh.intersects(handover, aperture).any(), f"bay {a} blocked window")
        results[str(a)] = round(clearance, 3)
    opening = sh.LineString([(4.62, 4.57), (3.718, 3.665)])
    check(distance_to_obstacles(opening) > 0.38, "entry blocked")
    check(
        distance_to_obstacles(sh.LineString([(3.718, 3.665), (0, 0)])) < 0.01,
        "expected control path to hit drum",
    )
    return {
        "triangles": len(triangles),
        "open_service_windows": len(results),
        "base_iou": round(iou, 5),
        "district_bounds_m": [round(v, 3) for v in bounds],
        "parcel_margin_m": round(parcel.exterior.distance(envelope), 3),
        "neighbor_margin_m": clear,
        "street_centerline_margin_m": streets,
        "minimum_route_axis_to_obstacle_m": results,
        "entry_axis_to_obstacle_m": round(distance_to_obstacles(opening), 3),
    }


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
