"""Continuous height field, welded walking mesh and private StreetData output."""
from pathlib import Path
import struct
import sys

import numpy as np
import shapely as sh
import osqp
from scipy import sparse
from scipy.spatial import cKDTree

from reference import ACROSS, DOWN, SEAM

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Pipeline'))
import hall


def tangents(site, p):
    """Select the local walking direction and elevation target in plan."""
    lines = np.array(list(site.paths.values()))
    nearest = sh.STRtree(lines).nearest(sh.points(p))
    line = lines[nearest]
    d = sh.line_locate_point(line, sh.points(p))
    a = sh.get_coordinates(sh.line_interpolate_point(line, np.maximum(d-1, 0)))
    b = sh.get_coordinates(sh.line_interpolate_point(line, d+1))
    v = (b-a) / np.linalg.norm(b-a, axis=1)[:, None]
    return v, sh.get_coordinates(sh.line_interpolate_point(line, d))


class Grade:
    """Least-squares fit to 3DEP with linear grade bounds on *every* walk face."""
    def __init__(self, site):
        self.site = site
        p, faces = triangles(site.walk, 1.25)
        # Match the four Gulch vertices before conversion to HALL centimetres.
        seam = np.flatnonzero(abs((p-SEAM) @ DOWN) < .002)
        seam = seam[np.argsort((p[seam]-SEAM) @ ACROSS)]
        assert len(seam) == 4
        p[seam] = SEAM + np.linspace(-1.524, 1.524, 4)[:, None]*ACROSS
        # Impose bounds on the final XY coordinates in HALL centimetres.
        p = (p*100).astype('f4').astype(float)/100
        a, b, c = p[faces].transpose(1, 0, 2)
        axes = np.stack([b-a, c-a], axis=1)
        area = abs(np.linalg.det(axes)) * .5
        v, _ = tangents(site, p[faces].mean(axis=1))
        frame = np.stack([v, v[:, ::-1] * [-1, 1]], axis=1)
        # Each pair of sparse rows maps three vertex heights to rise/run
        # along the path and perpendicular to it.
        coef = frame @ np.linalg.inv(axes) @ [[-1., 1., 0.], [-1., 0., 1.]]
        row = np.arange(2*len(faces)).repeat(3)
        col = np.repeat(faces, 2, axis=0).ravel()
        grad = sparse.csc_matrix((coef.ravel(), (row, col)), shape=(2*len(faces), len(p)))
        _, foot = tangents(site, p)
        target = site.ground(foot) - site.ground.datum
        # Suppress discontinuities in bare-earth samples near elevated landings.
        target[np.linalg.norm(p-site.paths['1857a'].coords[0], axis=1) < 14] = 1581.4 - site.ground.datum
        target[sh.distance(sh.points(p), site.gap) < 5] = 1580.25 - site.ground.datum
        weight = np.bincount(faces.ravel(), weights=np.repeat(area/3, 3))
        penalty = sparse.diags((area[:, None]*[14, 150]).ravel())
        cost = sparse.diags(weight) + grad.T @ penalty @ grad
        # Limit longitudinal grade and cross slope. Hold the stadium joint level.
        limits = np.tile([.049, .018], len(faces))
        land = np.nonzero((SEAM-p) @ DOWN < 5)[0]
        flat = sparse.eye(len(p), format='csr')[land]
        bounds = np.r_[limits, np.zeros(len(land))]
        problem = osqp.OSQP()
        problem.setup(P=sparse.triu(cost, format='csc'), q=-weight*target,
                      A=sparse.vstack([grad, flat], format='csc'), l=-bounds, u=bounds,
                      verbose=False, eps_abs=1e-6, eps_rel=1e-7, max_iter=50000)
        result = problem.solve(raise_error=True)
        assert result.info.status == 'solved', result.info.status
        self.p, self.f, self.z = p, faces, result.x
        self.z[land] = 0
        self.vertices = np.column_stack([p, self.z])
        self.tree = cKDTree(p)
        self.rms = np.sqrt(np.average((self.z - target)**2, weights=weight))

    def __call__(self, p):
        # Interpolate beside the walk for shoulders and rail supports only.
        d, idx = self.tree.query(p, k=6)
        w = 1/np.maximum(d, .0001)**3
        return (self.z[idx]*w).sum(axis=1)/w.sum(axis=1)

    def terrain(self, p):
        d = sh.distance(sh.points(p), self.site.walk)
        t = np.clip((d - .2)/3.5, 0, 1)
        return self(p)*(1-t) + (self.site.ground(p)-self.site.ground.datum)*t


def triangles(polygon, step):
    """Constrained triangulation preserves islands and the cut at the outfall."""
    pieces = sh.get_parts(sh.constrained_delaunay_triangles(polygon.segmentize(step)))
    corners = sh.get_coordinates(pieces).reshape(-1, 4, 2)[:, :3, :]
    xy, ids = np.unique(corners.reshape(-1, 2), axis=0, return_inverse=True)
    return xy, ids.reshape(-1, 3)


def write(path, points, faces, colors, per_vertex=False):
    """Independent slot-zero files. Use the actual float32 positions for normals."""
    pos = (np.asarray(points) * 100).astype('<f4')
    faces = np.array(faces, dtype='<u4')
    a, b, c = pos[faces].astype(float).transpose(1, 0, 2)
    norm = np.cross(c-a, b-a)
    assert np.linalg.norm(norm, axis=1).min() > 1e-6
    norm /= np.linalg.norm(norm, axis=1)[:, None]
    v = np.zeros(faces.shape, dtype=hall.VERTEX)
    v['pos'] = pos[faces]
    v['norm'] = norm[:, None, :]
    v['uv'] = v['pos'][:, :, :2] / 200
    v['rgb'] = colors[faces] if per_vertex else np.broadcast_to(colors, norm.shape)[:, None, :]
    # Weld shared positions with matching normals and colours.
    verts, idx = np.unique(v.ravel(), return_inverse=True)
    with path.open('xb') as f:
        f.write(struct.pack('<III', 1, verts.size, idx.size))
        verts.tofile(f)
        idx.astype('<u4').tofile(f)
    report, = hall.inspect(path)
    assert not (report['degenerate'] or report['opposed_normals'])
    return report
