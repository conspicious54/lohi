"""Estimate one-pass submission costs for the matched path 420 camera."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct

import numpy as np

# Commons U, V, display height in metres. All thresholds are illustrative.
EYE = (174.415, 365.015, 1.72)
TARGET = (160, 336, 6.3)
WIDTH, HEIGHT, LENS = 1600, 900, 27
NEAR_PX, MIDDLE_PX = 450, 180


def header(path):
    with path.open("rb") as file:
        magic, version, _, size, chunk = struct.unpack("<4sIII4s", file.read(20))
        if (magic, version, chunk) != (b"glTF", 2, b"JSON"):
            raise ValueError("Expected a GLB")
        return json.loads(file.read(size))


def info(path):
    model = header(path)
    result = {}
    for node in model["nodes"]:
        parts = model["meshes"][node["mesh"]]["primitives"]
        pos = [model["accessors"][p["attributes"]["POSITION"]] for p in parts]
        low = np.min([p["min"] for p in pos], axis=0)
        high = np.max([p["max"] for p in pos], axis=0)
        corners = np.array(list(product(*zip(low, high)))) + node["translation"]
        triangles = sum(model["accessors"][p["indices"]]["count"]//3 for p in parts)
        result[node["extras"]["id"]] = (corners, triangles, len(parts))
    return result


def gltf(uvz):
    u, v, z = uvz
    return np.array((u-220, z, v-335))


def project(corners):
    front = gltf(TARGET)-gltf(EYE)
    front /= np.linalg.norm(front)
    right = np.cross(front, (0, 1, 0))
    right /= np.linalg.norm(right)
    up = np.cross(right, front)
    x, y, z = ((corners-gltf(EYE)) @ np.column_stack((right, up, front))).T
    focal = WIDTH*LENS/36
    # Conservative frustum test. No depth occlusion, wind or shadow culling.
    planes = [z-.05, 2400-z, z*WIDTH/2+x*focal, z*WIDTH/2-x*focal,
              z*HEIGHT/2+y*focal, z*HEIGHT/2-y*focal]
    visible = all(max(plane) >= 0 for plane in planes)
    pixels = float(np.ptp(y*focal/z)) if min(z) > .05 else float("inf")
    return visible, pixels


def choose(near, folder):
    layers = {"Near": info(near), "Middle": info(folder/"Middle.glb"), "Far": info(folder/"Far.glb")}
    selected = {}
    counts = Counter()
    baseline = np.zeros(2, dtype=int)
    mixed = np.zeros(2, dtype=int)
    for site, (corners, triangles, primitives) in layers["Near"].items():
        visible, size = project(corners)
        tier = "Near" if size >= NEAR_PX else "Middle" if size >= MIDDLE_PX else "Far"
        # Keep off-camera trees available as shadow casters for the matched still.
        selected[site] = tier if visible else "Far"
        if visible:
            counts[tier] += 1
            baseline += [triangles, primitives]
            mixed += layers[tier][site][1:]
    return selected, dict(near_px=NEAR_PX, middle_px=MIDDLE_PX, candidates=dict(counts),
                          detailed_triangles=int(baseline[0]), mixed_triangles=int(mixed[0]),
                          detailed_primitives=int(baseline[1]), mixed_primitives=int(mixed[1]))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("near", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(choose(args.near, args.folder)[1], indent=2))
