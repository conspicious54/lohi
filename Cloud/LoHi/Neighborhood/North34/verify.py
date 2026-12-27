"""Verify the source selection and independently inspect the exported GLB triangles."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import struct

import numpy as np
from shapely import LineString, Point, Polygon, multipoints, union_all

from block import FOOT, GROUND_FT, HERE, ORIGIN, Shell, require, select

PREVIOUS = HERE.parent / "Review/city.json"


def decode(filename):
    """Read this study's uncompressed, non-instanced Blender export."""
    data = filename.read_bytes()
    magic, version, size, n, chunk = struct.unpack_from("<4sIII4s", data)
    require((magic, version, size, chunk) == (b"glTF", 2, len(data), b"JSON"), "GLB header")
    doc = json.loads(data[20:20+n])
    size, chunk = struct.unpack_from("<I4s", data, 20+n)
    require(chunk == b"BIN\0" and size == len(data) - 28 - n, "GLB payload")
    require(len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0], "External buffer")
    require(not any(k in doc for k in ("animations", "images", "cameras", "skins")), "Extra assets")

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[acc["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        require("byteStride" not in view and "sparse" not in acc and view["buffer"] == 0, "Unexpected layout")
        offset = acc.get("byteOffset", 0)
        total = acc["count"] * width
        require(offset + total * np.dtype(kind).itemsize <= view["byteLength"], "Buffer overflow")
        start = 28 + n + view.get("byteOffset", 0) + offset
        values = np.frombuffer(data, dtype=kind, count=total, offset=start)
        return values.reshape(-1, width) if width > 1 else values

    nodes = doc["nodes"]
    require(sorted(doc["scenes"][doc["scene"]]["nodes"]) == list(range(len(nodes))), "Scene nodes")
    require(sorted(node["mesh"] for node in nodes) == list(range(len(doc["meshes"]))), "Mesh instances")
    for node in nodes:
        require(set(node) == {"mesh", "extras", "name"}, "Unexpected transform or child")
        groups = []
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            require(primitive.get("mode", 4) == 4, "Non-triangle primitive")
            pos = read(primitive["attributes"]["POSITION"]).astype(float)
            norm = read(primitive["attributes"]["NORMAL"]).astype(float)
            ids = read(primitive["indices"]).reshape(-1, 3)
            require(ids.max() < len(pos) == len(norm) and np.isfinite(pos).all(), "Vertex data")
            tri = pos[ids]
            cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            lengths = np.linalg.norm(cross, axis=1)
            require(np.all(lengths > 1e-9), "Degenerate GLB triangle")
            require(np.allclose(np.linalg.norm(norm, axis=1), 1, atol=1e-5), "Invalid normals")
            dots = np.einsum("ijk,ik->ij", norm[ids], cross / lengths[:, None])
            require(np.all(dots > .99), "Face orientation mismatch")
            groups.append(tri)
        yield node["name"], node["extras"], np.concatenate(groups)


def welded(tri):
    xyz, ids = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = Counter((i, j) for a, b, c in ids for i, j in [(a, b), (b, c), (c, a)])
    require(all(n == 1 and edges[j, i] == 1 for (i, j), n in edges.items()), "Open or reversed edge")
    require(len(xyz) - len(edges) // 2 + len(tri) == 2, "Unexpected topology")


def geometry(record, tri):
    """Check both caps, the full exterior envelope, local altitude and edge pairing."""
    welded(tri)
    # GLB east, up, south -> district east, south, relative elevation.
    flat = tri[:, :, (0, 2)] + np.array(ORIGIN)
    heights = tri[:, :, 1]
    low = (record["GROUND_ELE"] - GROUND_FT) * FOOT
    high = low + record["BLDG_HEIGH"] * FOOT
    require(max(abs(heights.min() - low), abs(heights.max() - high)) < 1e-5, "Vertical error")
    footprint = Polygon(record["rings"][0])
    require(footprint.buffer(.00001).covers(multipoints(flat.reshape(-1, 2))), "Exterior vertex outside")
    for z in (low, high):
        cap = flat[np.all(abs(heights - z) < 1e-5, axis=1)]
        pieces = [Polygon(coords) for coords in cap]
        shape = union_all(pieces)
        require(abs(shape.area - sum(p.area for p in pieces)) < 1e-6, "Overlapping cap faces")
        require(shape.hausdorff_distance(footprint) < .00001, "Cap drift")
        require(shape.symmetric_difference(footprint).area < .001, "Cap area mismatch")
        corners = {(round(float(x), 3), round(float(y), 3)) for x, y in cap.reshape(-1, 2)}
        require(corners == set(map(tuple, record["rings"][0])), "Lost cap vertices")
    volume = np.einsum("ij,ij->", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6
    require(0 < volume <= footprint.area * (high - low) + .01, "Signed volume")
    return len(tri)


def source_triangles(record):
    mesh = Shell(record)
    xyz = np.array(mesh.vertices)
    xyz = xyz[:, [0, 2, 1]]
    xyz[:, 2] *= -1
    return xyz[[[f[0], f[j], f[j+1]] for f in mesh.faces for j in range(1, len(f)-1)]]


def audit(previous, glb=None):
    rows, excluded = select(previous)
    old = json.loads(Path(previous).read_text())["outlines"]["records"]
    context = json.loads((HERE / "context.json").read_text())
    trees = [Point(t["x"], t["y"]) for t in context["trees"]]
    streets = [LineString(s["geom"][1]) for s in context["streets"]]
    require(len(trees) == 12 and len(streets) == 7, "Survey clip changed")
    shapes = [Polygon(r["rings"][0]) for r in rows]
    require(all(s.is_valid for s in shapes), "Invalid outline")
    prior = union_all([Polygon(r["rings"][0]) for r in old])
    gap, left, right = min((a.distance(b), i, j) for (i, a), (j, b) in combinations(enumerate(shapes), 2))
    require(gap > 0 and all(s.disjoint(prior) for s in shapes), "Building overlap")
    exported = {}
    if glb is not None:
        for name, extras, tri in decode(glb):
            key = extras["BUILDING_I"]
            require(key not in exported and name == f"North34_{key}", "Duplicate or mislabeled object")
            require(extras["district_origin_east_south_m"] == list(ORIGIN)
                    and extras["reference_elevation_ft"] == GROUND_FT, "Reference mismatch")
            exported[key] = extras, tri
        require(set(exported) == {r["BUILDING_I"] for r in rows}, "Exported ID mismatch")
    buildings = []
    for row, polygon in zip(rows, shapes, strict=True):
        key = row["BUILDING_I"]
        count = geometry(row, source_triangles(row))
        if glb is not None:
            attrs, tri = exported[key]
            require(all(attrs[k] == row[k] for k in ("BLDG_HEIGH", "GROUND_ELE")), "GLB elevations")
            require(geometry(row, tri) == count, "Triangle count mismatch")
        buildings.append(dict(id=key, area_m2=round(polygon.area, 3),
                              height_m=round(row["BLDG_HEIGH"] * FOOT, 4),
                              ground_offset_m=round((row["GROUND_ELE"] - GROUND_FT) * FOOT, 4),
                              corners=len(row["rings"][0])-1, triangles=count))
    return dict(buildings=buildings, excluded_prior_ids=excluded,
                footprint_area_m2=round(sum(p.area for p in shapes), 3),
                triangles=sum(b["triangles"] for b in buildings),
                narrowest_gap_m=round(gap, 3), closest_ids=[rows[i]["BUILDING_I"] for i in (left, right)],
                nearest_old_outline_m=round(min(s.distance(prior) for s in shapes), 3),
                nearest_centerline_m=round(min(s.distance(l) for s in shapes for l in streets), 3),
                nearest_tree_point_m=round(min(s.distance(t) for s in shapes for t in trees), 3))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, default=PREVIOUS)
    parser.add_argument("--glb", type=Path)
    parser.add_argument("--print", action="store_true", help="Print candidate audit for review")
    args = parser.parse_args()
    result = audit(args.previous, args.glb)
    if args.print:
        print(json.dumps(result, indent=2))
    else:
        require(result == json.loads((HERE / "audit.json").read_text()), "Reference changed")
        print("Passed footprint, height, shell and ID checks", "including GLB" if args.glb else "on source")
