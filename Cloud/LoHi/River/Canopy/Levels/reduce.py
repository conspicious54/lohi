"""Build two standalone Commons tree layers from the detailed Canopy GLB."""
import argparse
import itertools
import json
from pathlib import Path
import struct
import sys

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify import TOP, glb
from inventory import require

from sightline import header


def components(tri):
    """Rejoin identical positions split by the high layer's flat normals and materials."""
    positions, remap = np.unique(tri.reshape(-1, 3), return_inverse=True, axis=0)
    indices = remap.reshape(-1, 3)
    src, dst = indices.ravel(), np.roll(indices, 1, axis=1).ravel()
    graph = coo_matrix((np.ones(len(src)), (src, dst)), shape=(len(positions),)*2)
    count, labels = connected_components(graph, directed=False)
    ids = labels[indices[:, 0]]
    return [np.flatnonzero(ids == i) for i in range(count)]


DIRECTIONS = np.array([v for v in itertools.product((-1, 0, 1), repeat=3) if any(v)])
AXES = DIRECTIONS[np.abs(DIRECTIONS).sum(axis=1) != 2]


def shell(points, far):
    # The six axes guarantee the exact top and footprint extrema of every cluster.
    directions = AXES if far else DIRECTIONS
    pts = np.unique(points, axis=0)
    vertices = pts[np.unique(np.argmax(pts @ directions.T, axis=0))]
    hull = ConvexHull(vertices)
    faces = vertices[hull.simplices]
    cross = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
    flip = np.einsum("ij,ij->i", cross, hull.equations[:, :3]) < 0
    faces[flip] = faces[flip, ::-1]
    return faces


def simplify(tri, pieces, tones, palette, attrs, far):
    needle = attrs["form"] in {"ponderosa", "fir", "spruce"}
    airy = attrs["form"] == "locust"
    foliage, keep = [], []
    # Hold whole low solids unchanged on the five detailed-layer review sites.
    sensitive = attrs["id"] in {"12107", "12214", "11989", "11964", "11915"}
    for ids in pieces:
        points = tri[ids]
        low = points[:, :, 1].min()
        wood = tones[ids[0]] == 0
        if low == 0 or (low <= TOP and sensitive):
            keep.append(ids)
        elif wood:
            # Keep the long central leaders and some exposed broadleaf limbs.
            if len(ids) in (20, 24) or (not far and (airy or (not needle and len(ids) == 16))):
                keep.append(ids)
        else:
            foliage.append(ids)
    wood_ids = np.concatenate(keep)
    triangles, colors = [tri[wood_ids]], [palette[tones[wood_ids]]]
    if foliage:
        centers = np.array([tri[i].mean(axis=(0, 1)) for i in foliage])
        # Favor tiers for conifers and retain additional open fans on locusts.
        centers[:, 1] *= 2.5 if needle else 1.15
        count = (5 if airy else 4) if far else (17 if airy or needle else 13)
        if len(centers) <= count:
            labels = np.arange(len(centers))
        else:
            labels = fcluster(linkage(centers, method="ward"), count, criterion="maxclust")
        for label in np.unique(labels):
            ids = np.concatenate([foliage[i] for i in np.flatnonzero(labels == label)])
            faces = shell(tri[ids].reshape(-1, 3), far)
            normal = np.cross(faces[:, 1]-faces[:, 0], faces[:, 2]-faces[:, 0])
            up = normal[:, 1] / np.linalg.norm(normal, axis=1)
            shades = np.clip(np.rint(tones[ids].mean() + up*.84).astype(int), 1, 4)
            triangles.append(faces)
            colors.append(palette[shades])
    return np.concatenate(triangles), np.concatenate(colors)


class Layer:
    """Pack one flat-shaded COLOR_0 primitive per independently positioned tree."""
    def __init__(self):
        self.payload = bytearray()
        self.doc = dict(asset=dict(version="2.0", generator="Commons tree levels"),
                        scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[],
                        accessors=[], bufferViews=[], materials=[dict(name="Commons vertex colors",
                        pbrMetallicRoughness=dict(metallicFactor=0, roughnessFactor=.89))])

    def accessor(self, values, dtype, code, kind, target, **params):
        self.payload.extend(bytes(-len(self.payload) % 4))
        data = np.ascontiguousarray(values, dtype=dtype).tobytes()
        views, acc = self.doc["bufferViews"], self.doc["accessors"]
        views.append(dict(buffer=0, byteOffset=len(self.payload), byteLength=len(data), target=target))
        self.payload.extend(data)
        acc.append(dict(bufferView=len(views)-1, componentType=code, count=len(values), type=kind, **params))
        return len(acc)-1

    def tree(self, node, tri, rgb):
        vertices = tri.reshape(-1, 3)
        normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        colors = np.rint(np.repeat(rgb, 3, axis=0)*255)
        pos = self.accessor(vertices, "<f4", 5126, "VEC3", 34962,
                            min=vertices.min(axis=0).tolist(), max=vertices.max(axis=0).tolist())
        nrm = self.accessor(np.repeat(normal, 3, axis=0), "<f4", 5126, "VEC3", 34962)
        col = self.accessor(colors, "u1", 5121, "VEC4", 34962, normalized=True)
        require(len(vertices) < 65535, "Index width")
        idx = self.accessor(np.arange(len(vertices)), "<u2", 5123, "SCALAR", 34963)
        primitive = dict(attributes=dict(POSITION=pos, NORMAL=nrm, COLOR_0=col), indices=idx, material=0)
        i = len(self.doc["nodes"])
        self.doc["nodes"].append({**node, "mesh": i})
        self.doc["meshes"].append(dict(name=node["name"], primitives=[primitive]))
        self.doc["scenes"][0]["nodes"].append(i)

    def write(self, path):
        self.doc["buffers"] = [dict(byteLength=len(self.payload))]
        text = json.dumps(self.doc, separators=(",", ":"), allow_nan=False).encode()
        text += b" " * (-len(text) % 4)
        self.payload.extend(bytes(-len(self.payload) % 4))
        with path.open("xb") as file:
            file.write(struct.pack("<4sIII4s", b"glTF", 2, 28+len(text)+len(self.payload), len(text), b"JSON"))
            file.write(text)
            file.write(struct.pack("<I4s", len(self.payload), b"BIN\0"))
            file.write(self.payload)


def build(source, output):
    info = header(source)
    middle, far = Layer(), Layer()
    for node, tri in glb(source, False):
        primitives = info["meshes"][node["mesh"]]["primitives"]
        require(len(primitives) == 5, "Expected detailed canopy palette")
        materials = [info["materials"][p["material"]] for p in primitives]
        palette = np.array([m["pbrMetallicRoughness"]["baseColorFactor"] for m in materials])
        counts = [info["accessors"][p["indices"]]["count"] // 3 for p in primitives]
        tones = np.repeat(np.arange(5), counts)
        pieces = components(tri)
        for layer in (middle, far):
            layer.tree(node, *simplify(tri, pieces, tones, palette, node["extras"], layer is far))
    output.mkdir(exist_ok=False)
    middle.write(output / "Middle.glb")
    far.write(output / "Far.glb")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path, help="New directory")
    args = parser.parse_args()
    build(args.source, args.output)
