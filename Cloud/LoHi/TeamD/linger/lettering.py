"""Original pen paths. The roof retains two dormant initials and an open steel back."""

import itertools
from math import cos, pi, sin

from mathutils import Vector

from forms import UP, box, group, rod, sweep

SCRIPT = [
    [
        (0, 0.37),
        (0.66, 0.57),
        (1.25, 1.28),
        (1.62, 2.18),
        (1.56, 2.64),
        (1.32, 2.72),
        (0.93, 2.39),
        (0.64, 1.58),
        (0.65, 0.8),
        (0.89, 0.37),
        (1.31, 0.27),
        (1.78, 0.49),
        (2.28, 1.18),
    ],
    [(2.28, 1.18), (2.14, 0.53), (2.28, 0.29), (2.69, 0.42), (3.14, 1.08)],
    [(2.91, 0.27), (3.32, 1.2)],
    [
        (3.17, 0.53),
        (3.65, 1.11),
        (4.04, 1.24),
        (4.22, 1.04),
        (4.10, 0.51),
        (4.25, 0.29),
        (4.57, 0.35),
        (5.03, 0.75),
    ],
    [
        (5.99, 1.27),
        (5.58, 1.32),
        (5.06, 0.99),
        (4.86, 0.53),
        (4.97, 0.29),
        (5.33, 0.32),
        (5.75, 0.62),
        (6.10, 1.16),
    ],
    [(6.10, 1.16), (5.53, -0.55)],
    [
        (5.86, 0.38),
        (6.55, 0.61),
        (7.05, 0.83),
        (7.23, 1.1),
        (7.13, 1.29),
        (6.80, 1.3),
        (6.49, 1.02),
        (6.39, 0.63),
        (6.55, 0.32),
        (7.00, 0.25),
        (7.59, 0.48),
        (8.14, 1.09),
        (8.33, 1.76),
    ],
    [(8.27, 1.39), (8.75, 1.15), (8.60, 0.56), (8.72, 0.3), (9.22, 0.43)],
]
INITIAL = [
    (2.36, 3.0),
    (1.38, 2.82),
    (0.51, 2.11),
    (0.08, 1.2),
    (0.08, 0.25),
    (0.5, -0.38),
    (1.35, -0.48),
    (2.29, 0.09),
    (2.82, 1.05),
    (2.83, 1.97),
    (2.39, 2.37),
    (1.81, 2.16),
    (1.46, 1.46),
    (1.46, 1.03),
]
TYPE = {
    "M": [[(0, 0), (0, 1), (0.36, 0.55), (0.72, 1), (0.72, 0)]],
    "E": [[(0.72, 1), (0, 1), (0, 0), (0.72, 0)], [(0, 0.51), (0.6, 0.51)]],
    "A": [[(0, 0), (0, 0.76), (0.18, 1), (0.54, 1), (0.72, 0.76), (0.72, 0)], [(0, 0.36), (0.72, 0.36)]],
    "T": [[(0, 1), (0.72, 1)], [(0.36, 1), (0.36, 0)]],
    "U": [[(0, 1), (0, 0.2), (0.18, 0), (0.54, 0), (0.72, 0.2), (0.72, 1)]],
    "R": [
        [(0, 0), (0, 1), (0.55, 1), (0.72, 0.83), (0.72, 0.67), (0.55, 0.49), (0, 0.49)],
        [(0.36, 0.49), (0.72, 0)],
    ],
    "I": [[(0.36, 0), (0.36, 1)]],
    "S": [
        [
            (0.72, 1),
            (0.16, 1),
            (0, 0.84),
            (0, 0.64),
            (0.14, 0.5),
            (0.57, 0.5),
            (0.72, 0.36),
            (0.72, 0.15),
            (0.57, 0),
            (0, 0),
        ]
    ],
}


def rounded(points, steps):
    path = [Vector(p) for p in [points[0], *points, points[-1]]]
    out = []
    for a, b, c, d in zip(path, path[1:], path[2:], path[3:]):
        for i in range(steps):
            t = i / steps
            out.append(
                b + 0.5 * t * ((c - a) + t * ((2 * a - 5 * b + 4 * c - d) + t * (3 * b - a - 3 * c + d)))
            )
    return [*out, path[-1]]


def letters(origin, along, scale, roof):
    front = UP.cross(along)

    def at(u, v, d=0):
        return origin + scale * (u * along + v * UP + d * front)

    def stroke(controls, r, depth, half, mat, steps=4, sides=8):
        curve = rounded(controls, steps)
        rings = []
        for i, (u, v) in enumerate(curve):
            a, b = (curve[min(len(curve) - 1, i + 1)] - curve[max(0, i - 1)]).normalized()
            # Limit only the inside radius at bends. Opposite sides of a
            # short chord must never fold a strip through the adjacent ring.
            positive = negative = r
            for j in (i - 1, i + 1):
                if not 0 <= j < len(curve):
                    continue
                chord = curve[j] - curve[i]
                lateral = Vector((-b, a)).dot(chord)
                limit = 0.43 * chord.length_squared / max(abs(lateral), 1e-8)
                if lateral > 0:
                    positive = min(positive, limit)
                else:
                    negative = min(negative, limit)
            ring = []
            for q in (j * 2 * pi / sides for j in range(sides)):
                w = (positive if cos(q) > 0 else negative) * cos(q)
                ring.append(at(u - b * w, v + a * w, depth - half * sin(q)))
            rings.append(ring)
        sweep(mat, rings)

    for path in SCRIPT:
        if roof:
            stroke(path, 0.272, -0.04, 0.135, "navy")
            stroke(path, 0.211, 0.053, 0.07, "enamel")
        stroke(path, 0.041 if roof else 0.12, 0.126, 0.032, "tube", 4 if roof else 3, 6)
    for r, d, m in ((0.35, -0.08, "navy"), (0.269, 0.065, "enamel"), (0.187, 0.13, "tube")):
        rod(m, at(2.58, 1.89, d - 0.1), at(2.58, 1.89, d), r * scale, 16)
    for i, letter in enumerate("MEATUARIES" if roof else "EATUARIES"):
        u = -0.06 + i * 0.92 if roof else i * 1.042
        for path in TYPE[letter]:
            for (x, y), (xx, yy) in itertools.pairwise(path):
                rod(
                    "enamel" if letter == "M" else "neon",
                    at(u + x * 0.47, -1.23 + y * 0.46, 0.063),
                    at(u + xx * 0.47, -1.23 + yy * 0.46, 0.063),
                    0.044 * scale,
                    6,
                )


def rooftop():
    group("Linger_Sign")
    origin = Vector((-179.73, 83.21, 15.27))
    right = Vector((1, -1, 0)).normalized()
    outward = UP.cross(right)

    def p(u, z, d=0):
        return origin + right * u + outward * d + (z - origin.z) * UP

    for i in range(7):
        u = i * 2.54 - 3.48
        height = 18.04 if i < 3 else 16.94
        rod("steel", p(u, 9.51, -0.38), p(u, height, -0.38), 0.048)
        rod("steel", p(u, 9.51, -2.11), p(u, height, -0.42), 0.043)
        for offset in (-0.38, -2.11):
            rod("flashing", p(u, 9.51, offset), p(u, 9.63, offset), 0.115, 8)
        for z in (10.1, 12.38, 14.81, 16.91):
            rod("iron", p(u, z, -0.38), p(u, z, -2.11 + 1.69 * (z - 9.51) / (height - 9.51)), 0.028)
            if i < 6:
                rod("iron", p(u, z, -0.38), p(u + 2.54, z, -0.38), 0.035)
                if z < 16.9:
                    for a, b in ((0, 2.54), (2.54, 0)):
                        rod("steel", p(u + a, z, -0.38), p(u + b, z + 2.1, -0.38), 0.024)
    # The back strip is a shallow, round-ended cabinet.
    rod("navy", p(0.01, 14, -0.11), p(11.05, 14, -0.11), 0.16, 8)
    sweep(
        "navy",
        [
            [p(u, z, d) for z, d in ((13.47, -0.29), (14.54, -0.29), (14.54, 0.033), (13.47, 0.033))]
            for u in (11.08, -0.01)
        ],
    )
    for u in (0, 11.07):
        rod("navy", p(u, 14, -0.295), p(u, 14, 0.03), 0.526, 18)
    # A separately scaled wide O remains dark.
    stroke_origin = origin - right * 4.35
    path = rounded(INITIAL, 5)
    for r, d, h, mat in ((0.49, -0.1, 0.20, "navy"), (0.397, 0.06, 0.095, "enamel")):
        rings = []
        for i, (u, v) in enumerate(path):
            a, b = (path[min(len(path) - 1, i + 1)] - path[max(0, i - 1)]).normalized()
            rings.append(
                [
                    stroke_origin
                    + (u * 1.22 - b * r * cos(q)) * right
                    + (v * 1.186 + a * r * cos(q)) * UP
                    + (d - h * sin(q)) * outward
                    for q in (j * pi / 4 for j in range(8))
                ]
            )
        sweep(mat, rings)
    letters(origin, right, 1.236, True)


def blade():
    group("Linger_EntrySign")
    for z in (6.94, 7.54):
        box("steel", -179.58, 69.84, z, -179.52, 70.57, z + 0.043)
    box("black", -179.615, 68.57, 6.65, -179.485, 69.99, 7.81)
    for side in (-1, 1):
        y = 68.83 if side == -1 else 69.75
        letters(Vector((-179.55 + side * 0.07, y, 7.03)), Vector((0, -side, 0)), 0.1, False)


def address():
    """Individual raised metal numbers on the glazed entry."""
    paths = [
        [(0, 1), (1, 1), (1, 0.5), (0, 0.5), (0, 0), (1, 0)],
        [(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)],
        [(0, 1), (1, 1), (1, 0), (0, 0)],
        [(0, 0.5), (1, 0.5)],
    ]
    for i, strokes in enumerate(((0,), (1,), (2, 3), (1,))):
        # West is right when facing the door from W 30th.
        left = -179.11 - i * 0.244
        for k in strokes:
            for (x, y), (u, v) in zip(paths[k], paths[k][1:]):
                rod(
                    "enamel",
                    (left - x * 0.122, 70.624, 6.08 + y * 0.217),
                    (left - u * 0.122, 70.624, 6.08 + v * 0.217),
                    0.014,
                    6,
                )
