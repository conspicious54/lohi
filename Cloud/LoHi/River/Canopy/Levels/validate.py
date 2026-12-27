"""Compare actual GLB geometry, silhouettes and path screens for all three levels."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import shapely as sh

from reduce import HERE
from sightline import header, choose
from inventory import require
from verify import glb, low_hull, paths, scan


def profile(tri, angle, height):
    # Center in local coordinates and use the same physical scale for each level.
    flat = tri.reshape(-1, 3)
    u = flat[:, 0]*np.cos(angle) + flat[:, 2]*np.sin(angle)
    screen = np.column_stack((u, flat[:, 1])) * (124/height) + [128, 2]
    pixels = np.rint(screen).astype(int)
    require(np.all((pixels >= 0) & (pixels < [256, 128])), "Silhouette cropped")
    image = Image.new("1", (256, 128))
    draw = ImageDraw.Draw(image)
    for xy in pixels.reshape(-1, 6).tolist():
        draw.polygon(xy, fill=1)
    return np.asarray(image, dtype=bool)


def stats(path, layers, detailed):
    model = header(path)
    primitives = [p for m in model["meshes"] for p in m["primitives"]]
    if not detailed:
        require(len(primitives) == 271 and len(model["materials"]) == 1, "Unexpected batch count")
        for primitive in primitives:
            attrs = primitive["attributes"]
            color = model["accessors"][attrs["COLOR_0"]]
            require(color["count"] == model["accessors"][attrs["POSITION"]]["count"]
                    and color["normalized"] and color["componentType"] == 5121
                    and color["type"] == "VEC4" and primitive["material"] == 0, "Vertex palette")
    report = scan(path, layers=layers)
    return dict(triangles=report["triangles"], materials=len(model["materials"]),
                primitives=len(primitives), sites=report["trees"], roots=report["roots_checked"],
                low_touches=report["low_hull_touches"], within_1m=report["within_1m"],
                nearest=report["nearest"][0], overhangs=report["projected_overlaps"])


def root_faces(tri):
    disks = tri[np.all(abs(tri[:, :, 1]) < 1e-7, axis=1)]
    return sorted(map(tuple, disks.reshape(-1, 9)))


def audit(high, folder, layers=None):
    files = [high, folder/"Middle.glb", folder/"Far.glb"]
    result = [stats(f, layers, i == 0) for i, f in enumerate(files)]
    walk = sh.union_all(list(paths().values()))
    scores = [defaultdict(list), defaultdict(list)]
    margins = [[], []]
    for site in zip(*(glb(p, False) for p in files), strict=True):
        near, mid, far = site
        meta, base = near
        key = meta["extras"]["id"]
        form = meta["extras"]["form"]
        basis = base.reshape(-1, 3)
        height = basis[:, 1].max()
        roots = root_faces(base)
        shift = np.array(meta["translation"]) + [220, 0, 335]
        gap = low_hull(base + shift).distance(walk)
        for i, (node, tri) in enumerate((mid, far)):
            require(meta["extras"] == node["extras"] and meta["translation"] == node["translation"],
                    f"Metadata or position changed at {key}")
            require(root_faces(tri) == roots, f"Root disks moved at {key}")
            flat = tri.reshape(-1, 3)
            require(np.array_equal(flat.max(axis=0), basis.max(axis=0))
                    and np.array_equal(flat.min(axis=0), basis.min(axis=0)), f"Bounds changed at {key}")
            margins[i].append((low_hull(tri + shift).distance(walk) - gap, key))
        for angle in np.arange(4)*np.pi/4:
            reference = profile(base, angle, height)
            for i, (_, tri) in enumerate((mid, far)):
                mask = profile(tri, angle, height)
                scores[i][form].append((np.sum(reference & mask) / np.sum(reference | mask), key))
    for i, values in enumerate(scores):
        report = result[i+1]
        require(report["low_touches"] == 0 and report["within_1m"] == result[0]["within_1m"],
                "Review changed low-path risks")
        cases = [case for group in values.values() for case in group]
        overlaps = [v for v, _ in cases]
        report["triangle_savings_pct"] = round(100*(1-report["triangles"]/result[0]["triangles"]), 2)
        report["silhouettes"] = dict(count=len(cases), median=round(float(np.median(overlaps)), 4),
                                     p05=round(float(np.percentile(overlaps, 5)), 4),
                                     worst=round(float(min(overlaps)), 4), worst_site=min(cases)[1],
                                     form_means={k: round(float(np.mean([v for v, _ in values[k]])), 4)
                                                 for k in sorted(values)})
        report["largest_low_gap_decrease_m"] = round(-min(margins[i])[0], 3)
        report["gap_site"] = min(margins[i])[1]
    return dict(zip(("near", "middle", "far"), result), view=choose(high, folder)[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("near", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--layers", type=Path)
    parser.add_argument("--print", action="store_true")
    args = parser.parse_args()
    data = audit(args.near, args.folder, args.layers)
    if args.print:
        print(json.dumps(data, indent=2))
    else:
        require(data == json.loads((HERE/"audit.json").read_text()), "Check results against reference")
        print("Matched counts, paths, root positions, extents and silhouettes.")
