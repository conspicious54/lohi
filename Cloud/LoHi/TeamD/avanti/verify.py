"""Check walking strips directly on triangles after Blender's GLB round trip."""

import json
from math import ceil

from mathutils import Vector
from mathutils.bvhtree import BVHTree


def check(objects, out):
    verts = []
    tris = []
    for obj in objects:
        obj.data.calc_loop_triangles()
        start = len(verts)
        verts.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        tris.extend(
            tuple(start + j for j in f.vertices) for f in obj.data.loop_triangles
        )
    tree = BVHTree.FromPolygons(verts, tris, all_triangles=True)
    # Keep only projected, upward faces. Footprint tests run under system Python.
    with (out / "faces.json").open("w") as f:
        json.dump(
            [
                [(verts[i].x, verts[i].y) for i in t]
                for t in tris
                if (verts[t[1]] - verts[t[0]]).cross(verts[t[2]] - verts[t[0]]).z > 1e-8
            ],
            f,
        )
    result = {}

    def strip(name, route, width, support=True):
        steps = 0
        maximum = 0.0
        for a, b in zip(route, route[1:]):
            start = Vector(a)
            diff = Vector(b) - start
            side = Vector((-diff.y, diff.x, 0)).normalized()
            # A continuous sloped box catches wall sides even when a foot
            # sample starts inside a tall post. Leave room for the nosings.
            corners = [
                base + side * lateral + Vector((0, 0, h))
                for h in (0.22, 2.10)
                for base, lateral in (
                    (start, -width / 2),
                    (start + diff, -width / 2),
                    (start + diff, width / 2),
                    (start, width / 2),
                )
            ]
            faces = [
                (0, 3, 2, 1),
                (4, 5, 6, 7),
                (0, 1, 5, 4),
                (1, 2, 6, 5),
                (2, 3, 7, 6),
                (3, 0, 4, 7),
            ]
            body = BVHTree.FromPolygons(corners, faces)
            assert not tree.overlap(body), (name, "strip intersection", a, b)
            n = ceil(diff.xy.length / 0.045)
            m = ceil(width / 0.06)
            for j in range(m + 1):
                last = None
                for i in range(n + 1):
                    q = start + diff * (i / n) + side * (width * (j / m - 0.5))
                    hit = tree.ray_cast(q + Vector((0, 0, 0.245)), (0, 0, -1), 0.515)[0]
                    if support:
                        assert hit is not None, (name, "missing tread", q)
                        if last is not None:
                            maximum = max(maximum, abs(hit.z - last))
                        q.z = last = hit.z
                    head = tree.ray_cast(q + Vector((0, 0, 0.035)), (0, 0, 1), 2.065)[0]
                    assert head is None, (name, "blocked", q, head)
                    steps += 1
        assert maximum < 0.191, (name, maximum)
        result[name] = dict(
            width_m=width,
            samples=steps,
            checks_support=support,
            largest_step_m=round(maximum, 4),
        )

    strip(
        "Pecos through path",
        [
            (-1.55, 0.12, -0.95),
            (-1.55, 10.5, -0.32),
            (-1.55, 13.06, -0.32),
            (-1.55, 22.84, 0.005),
        ],
        2.0,
        False,
    )
    strip(
        "Pecos to landing", [(-2.2, 11.78, -0.32), (-0.005, 11.78, -0.32)], 1.75, False
    )
    strip("entry recess", [(0.005, 11.78, -0.32), (0.53, 11.78, -0.32)], 1.75)
    strip("court door", [(24.65, 0.32, -2.78), (24.65, 8.64, -2.78)], 1.46)
    strip(
        "deck aisle",
        [(1.63, 7.49, 4.80), (13.2, 7.49, 4.80), (16.23, 7.49, 2.64)],
        1.34,
    )
    strip(
        "lower flight",
        [
            (18.94, 7.42, -2.78),
            (18.94, 5.84, -2.78),
            (18.94, 1.49, -0.20),
            (18.94, 0.71, -0.20),
        ],
        1.24,
    )
    strip("turn", [(18.94, 0.76, -0.20), (17.25, 0.76, -0.20)], 1.17)
    strip(
        "upper flight",
        [
            (17.25, 0.71, -0.20),
            (17.25, 1.49, -0.20),
            (17.25, 7.85, 4.0),
            (17.25, 10.30, 4.0),
        ],
        1.22,
    )
    strip("canopy aisle", [(17.25, 10.3, 4.0), (36.1, 10.3, 4.0)], 1.26)
    strip(
        "court to stairs",
        [
            (24.65, 2.35, -2.78),
            (20.41, 2.35, -2.78),
            (20.41, 7.20, -2.78),
            (18.94, 7.20, -2.78),
        ],
        1.14,
    )
    return {"strips": result}
