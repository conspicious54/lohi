"""Check the GLB itself and screen the horizontal reach of low and high tree geometry."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

import numpy as np
import shapely as sh

from inventory import HERE, SOURCE, inventory, require

# Study path tops sit at 42 mm. This inspection band is a design choice.
TOP = 2.7 + .042


def paths():
    routes = json.loads((SOURCE / "Routes.json").read_text())
    shapes = {r["id"]: sh.LineString(r["uv"]).buffer(r["widthM"]/2, quad_segs=6)
              for r in routes["paths"]}
    require(len(shapes) == 25, "Trail count")
    shapes[421] = shapes[421].union(sh.Polygon(routes["pad421"]))
    boundary = sh.box(21, 160, 420, 512)
    return {key: part.intersection(boundary) for key, part in shapes.items()}


def glb(path, original):
    """Read static Blender exports with indexed triangles and per-object translation."""
    binary = Path(path).read_bytes()
    magic, version, total, size, kind = struct.unpack_from("<4sIII4s", binary)
    require((magic, version, total, kind) == (b"glTF", 2, len(binary), b"JSON"), "GLB header")
    doc = json.loads(binary[20:20+size])
    offset = 28 + size
    require(struct.unpack_from("<I4s", binary, offset-8) == (total-offset, b"BIN\0"), "GLB payload")
    require(len(doc["buffers"]) == 1 and "uri" not in doc["buffers"][0], "External buffer")
    nodes = doc["nodes"]
    if not original:
        require(len(nodes) == len(doc["meshes"]) == 271, "Expected tree layer only")
        require(sorted(doc["scenes"][doc["scene"]]["nodes"]) == list(range(271)), "Scene roots")
        require(sorted(n["mesh"] for n in nodes) == list(range(271)), "Duplicate mesh reference")
        require(not any(k in doc for k in ("cameras", "images", "animations", "skins")), "Extra data")

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        kind = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[acc["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3}[acc["type"]]
        require("byteStride" not in view and "sparse" not in acc and view["buffer"] == 0, "Unexpected layout")
        start = acc.get("byteOffset", 0)
        n = acc["count"] * width
        require(start + n*np.dtype(kind).itemsize <= view["byteLength"], "Out-of-range accessor")
        values = np.frombuffer(binary, kind, n, offset+view.get("byteOffset", 0)+start)
        return values.reshape(-1, width)

    for node in nodes:
        if original and "extras" not in node:
            continue
        require(set(node) == {"mesh", "name", "translation", "extras"}, "Unexpected transform or geometry")
        parts = []
        for part in doc["meshes"][node["mesh"]]["primitives"]:
            xyz = read(part["attributes"]["POSITION"]).astype(float)
            idx = read(part["indices"]).reshape(-1, 3)
            require(np.isfinite(xyz).all() and idx.max() < len(xyz) and part.get("mode", 4) == 4, "Geometry")
            tri = xyz[idx]
            cross = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
            lengths = np.linalg.norm(cross, axis=1)
            require(lengths.min() > 1e-10, "Degenerate triangle")
            if not original:
                normals = read(part["attributes"]["NORMAL"])[idx]
                dots = np.einsum("ijk,ik->ij", normals, cross / lengths[:, None])
                require(np.all(dots > .99), "Inconsistent normals")
            parts.append(tri)
        yield node, np.concatenate(parts)


def low_hull(tri, top=TOP):
    """Conservatively enclose the portion of a tree at or below the height threshold."""
    flat = tri.reshape(-1, 3)
    a = flat
    b = np.roll(tri, -1, axis=1).reshape(-1, 3)
    crossing = (a[:, 1] <= top) != (b[:, 1] <= top)
    p, q = a[crossing], b[crossing]
    cut = p + (q-p) * ((top-p[:, 1]) / (q[:, 1]-p[:, 1]))[:, None]
    low = np.concatenate([flat[flat[:, 1] <= top], cut])
    require(len(low) > 0, "No tree base")
    return sh.multipoints(low[:, [0, 2]]).convex_hull


def scan(path, original=False, layers=None):
    trees = inventory()
    stems = json.loads((HERE / "stems.json").read_text())
    by_path = paths()
    walk = sh.union_all(list(by_path.values()))
    if layers:
        source = json.loads(layers.read_text())["layers"]
        surface = sh.union_all([sh.Polygon(tri) for layer in source
                               if layer["name"] in ("Paved walks", "Natural surface 229")
                               for tri in layer["faces"]])
        require(abs(surface.area-4032.078) < .005, "Unexpected path mesh area")
    results, forms = {}, Counter()
    total, roots = 0, 0
    for node, tri in glb(path, original):
        e = node["extras"]
        key = e["id"]
        require(key in trees and key not in results, "Unknown or repeated tree")
        record = trees[key]
        for field in (("u", "v", "species") if original else ("u", "v", "species", "diameter", "date")):
            require(e[field] == record[field], f"Changed record at {key}")
        expected = [record["u"]-220, 0, record["v"]-335]
        require(np.allclose(node["translation"], expected, rtol=0, atol=.00002), f"Moved site {key}")
        if not original:
            require(node["name"] == f'Tree {key} • {record["species"]}', "Object identity")
            require(e["stems"] == stems["multistem"].get(key, 1), "Stem metadata")
            # An octagonal root disk is capped with six triangles lying on the ground.
            disks = np.sum(np.all(abs(tri[:, :, 1]) < 1e-7, axis=1))
            require(disks == 6*e["stems"], f"Wrong number of root disks at {key}")
            roots += e["stems"]
            forms[e["form"]] += 1
            require(tri[:, :, 1].min() >= -1e-6, "Below-ground geometry")
        total += len(tri)
        tri += np.array(node["translation"]) + [220, 0, 335]
        envelope = low_hull(tri)
        low = min((geom.distance(envelope), part) for part, geom in by_path.items())
        all_height = sh.multipoints(tri.reshape(-1, 3)[:, [0, 2]]).convex_hull
        touches = all_height.intersects(walk)
        overhang = False
        if touches:
            # Verify actual projected faces. A convex envelope can bridge gaps in a crown.
            projected = tri[:, :, [0, 2]]
            overhang = bool(sh.intersects(walk, sh.polygons(projected)).any())
        if layers:
            # Confirm the same classifications against the original triangulation.
            gap = surface.distance(envelope)
            require((gap == 0, gap < 1) == (low[0] == 0, low[0] < 1), f"Mesh distance class at {key}")
            if surface.intersects(all_height):
                hit = sh.intersects(surface, sh.polygons(tri[:, :, [0, 2]])).any()
                require(bool(hit) == overhang, f"Mesh overlap at {key}")
            else:
                require(not overhang, f"Mesh overlap at {key}")
        results[key] = dict(id=key, path=low[1], gap_m=round(low[0], 3), overhang=overhang)
    require(results.keys() == trees.keys(), "Incomplete tree layer")
    if not original:
        require(roots == stems["stems"], "Stem totals")
    nearest = sorted(results.values(), key=lambda row: (row["gap_m"], row["id"]))
    return dict(trees=len(results), triangles=total, forms=dict(sorted(forms.items())),
                roots_checked=roots, low_hull_touches=sum(row["gap_m"] == 0 for row in nearest),
                within_1m=[row["id"] for row in nearest if row["gap_m"] < 1],
                nearest=nearest[:10], projected_overlaps=sorted(k for k in trees if results[k]["overhang"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layer", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--original", action="store_true", help="Inspect the original Commons.glb")
    group.add_argument("--first-pass", action="store_true", help="Check the build with --no-lift")
    parser.add_argument("--print", action="store_true", help="Print a fresh summary for review")
    parser.add_argument("--layers", type=Path, help="Cross-check path categories on Commons/Layers.json")
    args = parser.parse_args()
    stats = scan(args.layer, args.original, args.layers)
    if args.print:
        print(json.dumps(stats, indent=2))
    else:
        label = "original" if args.original else "first_pass" if args.first_pass else "replacement"
        require(stats == json.loads((HERE / "audit.json").read_text())[label], "Review changed metrics")
        print("Verified", label, stats["trees"], "sites and", stats["triangles"], "triangles")
