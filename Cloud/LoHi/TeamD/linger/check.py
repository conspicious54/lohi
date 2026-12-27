"""Check this generator's GLB directly. Requires NumPy and Shapely 2, no Blender."""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
import shapely
from shapely import LineString, Polygon

HERE = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Use Python without -O so the geometry checks run")


def read_glb(path):
    """Read the known baked, untransformed, indexed triangle layout, rejecting others."""
    blob = path.read_bytes()
    magic, version, size, length, kind = struct.unpack_from("<4sIII4s", blob)
    assert (magic, version, size, kind) == (b"glTF", 2, len(blob), b"JSON")
    doc = json.loads(blob[20 : 20 + length])
    count, kind = struct.unpack_from("<I4s", blob, 20 + length)
    buf = memoryview(blob)[28 + length :]
    assert len(buf) == count and kind == b"BIN\0"
    assert len(doc["images"]) == 2 and all("bufferView" in i for i in doc["images"])

    def read(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        assert view["buffer"] == 0 and "byteStride" not in view and "sparse" not in a
        dim = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]
        dtype = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        n = a["count"] * dim
        off = a.get("byteOffset", 0)
        assert off + n * np.dtype(dtype).itemsize <= view["byteLength"]
        data = np.frombuffer(buf, dtype, n, view.get("byteOffset", 0) + off).reshape(-1, dim)
        assert np.isfinite(data).all()
        return data

    groups = {}
    for node in doc["nodes"]:
        name = node["name"]
        assert set(node) == {"mesh", "name"} and name.startswith("Linger_")
        parts = []
        for p in doc["meshes"][node["mesh"]]["primitives"]:
            assert p.get("mode", 4) == 4
            attrs = p["attributes"]
            xyz, normals = (read(attrs[k]).astype(float) for k in ("POSITION", "NORMAL"))
            assert xyz.shape == normals.shape
            if "TEXCOORD_0" in attrs:
                assert len(read(attrs["TEXCOORD_0"])) == len(xyz)
            tris = read(p["indices"]).reshape(-1, 3)
            assert tris.max() < len(xyz)
            abc = xyz[tris]
            cross = np.cross(abc[:, 1] - abc[:, 0], abc[:, 2] - abc[:, 0])
            assert np.linalg.norm(cross, axis=1).min() > 1e-9, name
            dots = np.einsum("ij,ikj->ik", cross, normals[tris])
            assert dots.min() > 0, (name, np.sum(dots <= 0), dots.min())
            parts.append(abc[:, :, [0, 2, 1]] + np.array([-185, 87, 0]))
        assert name not in groups
        groups[name] = np.concatenate(parts)
    expected = {
        "Shell",
        "Front",
        "Wing",
        "Entry",
        "Walk",
        "EntrySign",
        "Roof",
        "Sign",
        "Caravan",
        "Terrace",
    }
    assert set(groups) == {"Linger_" + name for name in expected}
    return groups


def verify_solids(tris):
    """Baked solids are contiguous within each material. Pair edges across split UVs."""
    edges = set()
    first = 0
    count = 0
    for i, tri in enumerate(tris):
        points = [tuple(p) for p in tri]
        for a, b in zip(points, points[1:] + points[:1]):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                assert (a, b) not in edges, "doubled edge"
                edges.add((a, b))
        if not edges:
            shell = tris[first : i + 1] - tris[first, 0]
            # East, south, up is left-handed. Reverse the scalar triple product.
            volume6 = -np.einsum("ij,ij->", shell[:, 0], np.cross(shell[:, 1], shell[:, 2]))
            assert volume6 > 0, "inward or flat shell"
            count += 1
            first = i + 1
    assert not edges, "open shell"
    return count


def footprint(tris):
    # Project horizontal or sloped triangles. Upright edges have zero footprint area.
    faces = shapely.polygons(tris[:, :, :2])
    return shapely.union_all(faces[shapely.area(faces) > 1e-9], grid_size=0.0001)


def check(groups):
    survey = json.loads((HERE / "survey.json").read_text())
    contours = {}
    for record in survey["outlines"]["records"]:
        shell, *holes = record["parts"]
        contours.setdefault(record["BUILDING_I"], []).append(Polygon(shell, holes))
    target = shapely.union_all(contours.pop(38961))
    neighbors = {k: shapely.union_all(v) for k, v in contours.items()}
    assert set(neighbors) == {38006, 38282, 38625, 38776}
    walks = shapely.union_all(
        [LineString(path) for rec in survey["sidewalks"]["records"] for path in rec["parts"]]
    )
    parcel = Polygon(survey["parcel"]["records"][0]["parts"][0])
    approach = {"Linger_Entry", "Linger_Walk", "Linger_EntrySign"}
    core_xy = np.concatenate([v for k, v in groups.items() if k not in approach])[:, :, :2]
    assert shapely.contains_xy(parcel, core_xy[:, :, 0], core_xy[:, :, 1]).all(), "body outside parcel"
    shape = footprint(np.concatenate([groups["Linger_" + s] for s in ("Shell", "Front", "Wing")]))
    iou = shape.intersection(target).area / shape.union(target).area
    assert iou > 0.94
    tris = np.concatenate(list(groups.values()))
    lo, hi = tris.min(axis=(0, 1)), tris.max(axis=(0, 1))
    # Include even edge-on faces in distance tests, and account for every roof projection.
    face_plans = shapely.convex_hull(shapely.polygons(tris[:, :, :2]))
    gaps = {k: float(shapely.distance(face_plans, v).min()) for k, v in neighbors.items()}
    sidewalk = float(shapely.distance(face_plans, walks).min())
    assert min(gaps.values()) > 0, "neighbor overlap"
    assert sidewalk > 0.95, "sidewalk buffer"
    assert hi[0] < -162.50, "east boundary"
    # Sweep a vertical cylinder 1.20 m across and 2.10 m tall over the actual walk.
    # Include both full round ends, stopping outside the closed leaf.
    straight = LineString([(-203.40, 69.54), (-179.55, 69.54)])
    path = LineString([*straight.coords, (-179.55, 70.04)])
    deck = groups["Linger_Walk"]
    floor = footprint(deck[np.all(np.abs(deck[:, :, 2] - 3.91) < 0.0001, axis=1)])
    assert floor.covers(path) and floor.boundary.distance(path) >= 0.60, "deck support"
    z = tris[:, :, 2]
    above = z.max(axis=1) > 3.911
    obstacles = face_plans[above & (z.min(axis=1) < 6.01)]
    run = float(shapely.distance(obstacles, straight).min())
    clear = float(shapely.distance(obstacles, path).min())
    assert min(run, clear) >= 0.60, "entry obstruction"
    over = above & (shapely.distance(face_plans, path) <= 0.60)
    headroom = float(z[over].min() - 3.91)
    assert headroom >= 2.10, "headroom"
    return {
        "triangles": len(tris),
        "closed_solids": sum(verify_solids(t) for t in groups.values()),
        "bounds_east_south_up_m": np.round([lo, hi], 3).tolist(),
        "city_outline_m2": round(target.area, 2),
        "wall_projection_m2": round(shape.area, 2),
        "wall_iou": round(iou, 5),
        "minimum_gap_to_nearby_outlines_m": {k: round(v, 3) for k, v in gaps.items()},
        "minimum_sidewalk_centerline_distance_m": round(sidewalk, 3),
        "elevated_entry_walk_outside_parcel_m2": round(footprint(deck).difference(parcel).area, 2),
        "supported_route_length_m": round(path.length, 2),
        "straight_run_m": round(straight.length, 2),
        "minimum_straight_axis_clearance_m": round(run, 4),
        "minimum_whole_route_axis_clearance_m": round(clear, 4),
        "minimum_axis_to_edge_of_support_m": round(floor.boundary.distance(path), 3),
        "headroom_lower_bound_over_1_2m_width_m": round(headroom, 4),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("glb", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(read_glb(args.glb)), indent=2))
