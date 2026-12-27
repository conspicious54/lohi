"""Conforming pavement and separate static meshes for the LoHi HALL review pipeline."""
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Pipeline'))
import hall


def triangulate(regions):
    faces = sh.get_parts(sh.constrained_delaunay_triangles(regions))
    coords = sh.get_coordinates(faces).reshape(-1, 4, 2)[:, :3]
    xy, rows = np.unique(coords.reshape(-1, 2), axis=0, return_inverse=True)
    return xy, rows.reshape(-1, 3)


def paving_mesh(reach, dem):
    xy, faces = triangulate(sh.segmentize(reach.paving, 1.8))
    z = reach.profile(xy, dem)
    # Fit a plane on each triangle. Limit grade on the nearest trail axes by
    # projecting offending vertex triples back toward a gentler plane.
    p = xy[faces]
    a, b = reach.axes(p.mean(axis=1))
    transform = np.stack([a, b], axis=1) @ np.linalg.inv(p[:, 1:] - p[:, :1])
    matrix = np.concatenate((-transform.sum(axis=2, keepdims=True), transform), axis=2)
    limits = np.array([.059, .018])
    for _ in range(5000):
        grade = (matrix @ z[faces, None]).squeeze(-1)
        error = grade - np.clip(grade, -limits, limits)
        if np.abs(error).max() < .0002:
            break
        bad = np.abs(error) > .0001
        coeff = matrix[bad]
        steps = (error[bad] / np.square(coeff).sum(axis=1))[:, None] * coeff
        rows = faces[np.nonzero(bad)[0]].ravel()
        count = np.bincount(rows, minlength=len(z))
        z -= np.bincount(rows, steps.ravel(), minlength=len(z)) / np.maximum(count, 1)
    else:
        raise ValueError('Pavement fit did not converge')
    return Surface(np.column_stack([xy, z]), faces)


class Surface:
    """Vertical projection and nearest boundary height on actual triangles."""
    def __init__(self, xyz, faces):
        self.xyz, self.faces = xyz, faces
        self.tris = sh.polygons(xyz[faces, :2])
        self.index = sh.STRtree(self.tris)
        self.p0 = xyz[faces[:, 0]]
        self.edges = xyz[faces[:, 1:]] - self.p0[:, None, :]
        self.grad = np.linalg.solve(self.edges[:, :, :2], self.edges[:, :, 2:]).squeeze(-1)

    def sample(self, xy):
        pts = sh.points(xy)
        i = self.index.nearest(pts)
        snap = sh.get_coordinates(sh.get_point(sh.shortest_line(pts, self.tris[i]), 1))
        z = self.p0[i, 2] + ((snap-self.p0[i, :2])*self.grad[i]).sum(axis=1)
        return z, np.linalg.norm(snap-xy, axis=1)


def overlap(bank, walk):
    """Test all corners of each common footprint. Plane extrema occur at corners."""
    i, j = walk.index.query(bank.tris, predicate='intersects')
    xy, n = sh.get_coordinates(sh.intersection(bank.tris[i], walk.tris[j]), return_index=True)

    def at(surface, row):
        return surface.p0[row, 2] + ((xy-surface.p0[row, :2])*surface.grad[row]).sum(axis=1)

    return i[n], at(bank, i[n]) - at(walk, j[n])


def write(path, xyz, faces, colors):
    """Centimetres, clockwise winding viewed from above the face, one non-emissive slot."""
    v = np.zeros(len(xyz), dtype=hall.VERTEX)
    v['pos'] = xyz * 100
    v['uv'] = xyz[:, :2] / 2
    v['rgb'] = colors
    f = faces.astype('<u4')
    a, b, c = v['pos'][f].astype(float).transpose(1, 0, 2)
    normals = np.cross(c-a, b-a)
    norms = np.linalg.norm(normals, axis=1)
    if np.min(norms) < 2e-6:
        raise ValueError(f'Degenerate face in {path.name}')
    normals /= norms[:, None]
    acc = np.zeros_like(xyz, dtype=float)
    for k in range(3):
        np.add.at(acc, f[:, k], normals)
    # Sharp changes at a DEM cut can oppose a smoothed terrain normal.
    # The study surface is a height field. Use the common upward hemisphere
    # at such shared vertices instead of averaging across the crease.
    if np.all(normals[:, 2] > 0):
        for k in range(3):
            bad = (acc[f[:, k]]*normals).sum(axis=1) <= 0
            acc[f[bad, k]] = [0, 0, 1]
    v['norm'] = acc / np.linalg.norm(acc, axis=1)[:, None]
    with path.open('xb') as out:
        out.write(struct.pack('<III', 1, len(v), f.size))
        v.tofile(out)
        f.tofile(out)


def write_top(path, surface, colors):
    f = surface.faces.copy()
    reversed_faces = np.linalg.det(surface.edges[:, :, :2]) > 0
    f[reversed_faces] = f[reversed_faces, ::-1]
    write(path, surface.xyz, f, colors)


def read_top(path):
    (_, v, f), = hall.sections(path)
    return Surface(v['pos'].astype(float) / 100, f)
