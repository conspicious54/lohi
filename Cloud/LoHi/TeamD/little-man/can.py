"""Little Man architectural study. No image textures, logos or external models."""

from itertools import pairwise
from math import asin, cos, pi, radians, sin, tau

from kit import Shape, Z, frame, lettering, material, radial

RADIUS = 2.35
LABEL = radians(8)
WINDOWS = [LABEL + radians(a) for a in (-42, 0, 42, 84, 126)]


class Palette:
    def __init__(self, serif):
        self.font = serif
        self.shell = material("Spun aluminium", "bfc6c6", 0.402, 0.61)
        self.glint = material("Rolled edge", "e4e3d9", 0.29, 0.6)
        self.zinc = material("Galvanized band", "969c9b", 0.47, 0.58)
        self.seam = material("Crimp", "828786", 0.47, 0.58)
        self.label = material("Ivory enamel", "f7f2df", 0.41, 0.1)
        self.ink = material("Printer black", "241d1a", 0.76)
        self.red = material("Cherry canvas", "aa1c30", 0.81)
        self.cream = material("Unbleached canvas", "fff4dd", 0.87)
        self.rail = material("Iron", "293233", 0.43, 0.56)
        self.glass = material("Smoked glass", "27353c", 0.22, 0.3)
        self.counter = material("Walnut", "824527", 0.58)
        self.gold = material("Brass", "d39b50", 0.38, 0.58)
        self.bulb = material("Filament", "ffd897", 0.32, glow=3.8)
        self.orange = material("Clementine", "ed6228", 0.79)
        self.sienna = material("Blood orange", "c3451a", 0.79)
        self.slate = material("Menu slate", "183838", 0.83)
        self.mint = material("Pistachio", "83af94", 0.52)
        self.pink = material("Strawberry", "eea3a5", 0.53)
        self.grey = material("Slab edges", "968c7f", 0.9)
        self.walk = [
            material("Concrete " + str(i), color, 0.92)
            for i, color in enumerate(["c6bba6", "c4b7a7", "c1b7a9", "c6bcae", "c2b6a3"])
        ]


def drum(collection, m):
    s = Shape("38776 barrel")
    r = RADIUS
    # Cut five separate arcs out of the drum between counter and lintel levels.
    s.turn(m.shell, [(r, 0), (r, 0.98)])
    s.disk(m.zinc, r, 0, down=True)
    delta = asin(0.628 / r)
    for i, angle in enumerate(WINDOWS):
        a = angle + delta
        b = WINDOWS[(i + 1) % 5] - delta + (tau if i == 4 else 0)
        s.turn(m.shell, [(r, 0.98), (r, 2.24)], max(6, round((b - a) * 20)), a=a, b=b)
    s.turn(m.shell, [(r, 2.24), (r, 6.28)])
    s.disk(m.seam, r, 2.24, down=True)
    for z in (0.33, 3.71, 5.12):
        s.turn(m.zinc, [(r, z - 0.009), (r + 0.005, z), (r, z + 0.009)])
    s.turn(m.zinc, [(r, 0.01), (r + 0.012, 0.012), (r + 0.012, 0.049), (r, 0.055)])
    s.finish(collection)

    s = Shape("38776 shoulder, neck and rolled lid")
    s.turn(
        m.zinc,
        [(r, 6.06), (2.398, 6.065), (2.408, 6.09), (2.408, 6.402), (2.398, 6.425), (r, 6.43)],
        smooth=False,
    )
    s.turn(m.glint, [(2.41, 6.38), (2.411, 6.406)])
    radius = []
    for i in range(13):
        t = i * pi / 24
        radius.append((1.24 + 1.11 * cos(t), 6.426 + 1.165 * sin(t)))
    s.turn(m.shell, radius)
    # Narrow meridional seams where the formed panels join.
    for i in range(24):
        a = i * tau / 24 + LABEL
        s.turn(m.seam, [(r + 0.003, z + 0.003) for r, z in radius], 1, a=a, b=a + 0.003)
    s.turn(m.shell, [(1.24, 7.57), (1.218, 7.618), (1.218, 8.465), (1.27, 8.524)])
    s.turn(m.zinc, [(1.24, 7.577), (1.245, 7.606), (1.22, 7.638)])
    s.turn(
        m.zinc,
        [
            (1.24, 8.448),
            (1.345, 8.491),
            (1.46, 8.524),
            (1.77, 8.539),
            (1.816, 8.485),
            (1.886, 8.486),
        ],
        smooth=False,
    )
    s.turn(m.glint, [(1.87, 8.482), (1.921, 8.50), (1.94, 8.545), (1.923, 8.615), (1.89, 8.631)])
    s.turn(
        m.shell,
        [
            (1.895, 8.615),
            (1.86, 8.722),
            (1.721, 8.844),
            (1.476, 8.935),
            (1.08, 9.023),
            (0.71, 9.073),
            (0.11, 9.114),
        ],
    )
    s.turn(m.zinc, [(0.11, 9.114), (0.075, 9.144)], 32)
    s.disk(m.glint, 0.075, 9.144, 32)
    for sign in (-1, 1):
        f = frame(LABEL + sign * pi / 2)
        # Folded strap with an open space under the grip.
        path = [
            (-0.83, 1.54, 7.373),
            (-0.84, 1.923, 7.68),
            (-0.80, 2.024, 7.79),
            (-0.68, 2.064, 7.88),
            (-0.57, 2.074, 7.898),
            (0.57, 2.074, 7.898),
            (0.68, 2.064, 7.88),
            (0.80, 2.024, 7.79),
            (0.84, 1.923, 7.68),
            (0.83, 1.54, 7.373),
        ]
        for p, q in pairwise(path):
            start, end = f(*p), f(*q)
            side = (f(0, 1, 0) - f(0, 0, 0)).normalized()
            tangent = (end - start).normalized()
            n = tangent.cross(side).normalized()
            ring = [
                side * (0.147 * i) + n * (0.032 * j)
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
            s.add(
                m.zinc,
                [o + v for o in (start, end) for v in ring],
                [(j, (j + 1) % 4, (j + 1) % 4 + 4, j + 4) for j in range(4)],
            )
            for e in (-1, 1):
                s.rod(m.glint, start + side * e * 0.148, end + side * e * 0.148, 0.031)
        for e in (-1, 1):
            s.rod(m.zinc, f(0.827 * e, 1.49, 7.32), f(0.827 * e, 1.61, 7.48), 0.181, 16)
            s.rod(m.glint, f(0.827 * e, 1.61, 7.48), f(0.827 * e, 1.631, 7.51), 0.079, 12)
    s.finish(collection)


def enamel(collection, m):
    s = Shape("38776 curved enamel lettering")
    for radius, width, low, high, color in [
        (2.358, 2.61, 3.166, 5.796, m.seam),
        (2.365, 2.57, 3.18, 5.78, m.label),
        (2.372, 2.501, 3.221, 5.739, m.ink),
        (2.378, 2.403, 3.265, 5.695, m.label),
    ]:
        spread = width / (2 * radius)
        s.turn(color, [(radius, low), (radius, high)], 44, a=LABEL - spread, b=LABEL + spread)
    for text, z, w, h in [
        ("Little Man", 5.275, 2.12, 0.395),
        ("ICE", 4.572, 2.147, 0.873),
        ("CREAM", 3.77, 2.151, 0.551),
    ]:
        lettering(
            s,
            m.ink,
            m.font,
            text,
            w,
            h,
            lambda x, y, z=z: radial(LABEL + x / 2.388) * 2.388 + Z * (z + y),
            True,
        )
    for side in (-1, 1):
        v = radial(LABEL + side * 0.487)
        for z in (3.312, 5.642):
            s.rod(m.zinc, v * 2.377 + Z * z, v * 2.39 + Z * z, 0.018, 10)
    s.finish(collection)


def awning(s, m, f):
    # The fabric alternates across the pitch, with a scallop per stripe.
    w = 1.54
    for i in range(13):
        mat = m.red if i % 2 == 0 else m.cream
        a, b = (w * (j / 13 - 0.5) for j in (i, i + 1))
        s.face(mat, f(a, 2.193, 3.087), f(a, 3.14, 2.577), f(b, 3.14, 2.577), f(b, 2.193, 3.087))
        pts = [f(a, 3.14, 2.577), f(b, 3.14, 2.577)]
        for j in range(7):
            t = j / 6
            pts.append(f(b + t * (a - b), 3.14, 2.424 - 0.042 * sin(t * pi)))
        s.face(mat, *pts[::-1])
        for p, q in pairwise(pts[2:]):
            s.rod(m.cream, p, q, 0.004, 4)
        for e in (-1, 1):
            x = e * w / 2
            lo, hi = (2.193 + 0.947 * (j / 13) for j in (i, i + 1))
            pts = [
                f(x, lo, 3.087 - 0.51 * i / 13),
                f(x, hi, 3.087 - 0.51 * (i + 1) / 13),
                f(x, hi, 2.426),
                f(x, (lo + hi) / 2, 2.397),
                f(x, lo, 2.426),
            ]
            s.face(mat, *(pts if e == 1 else pts[::-1]))
    for side in (-1, 1):
        x = side * 0.706
        s.rod(m.rail, f(x, 2.194, 2.415), f(x, 3.121, 2.536), 0.019)
        s.rod(m.rail, f(x, 2.194, 3.043), f(x, 3.121, 2.536), 0.018)
    s.rod(m.rail, f(-0.709, 3.118, 2.535), f(0.709, 3.118, 2.535), 0.018)


def windows(collection, m):
    s = Shape("38776 service bays")
    fabric = Shape("38776 striped canopies")
    for i, ang in enumerate(WINDOWS):
        f = frame(ang)
        awning(fabric, m, f)
        for side in (-1, 1):
            s.box(m.zinc, f, 0.63 * side, 2.13, 1.61, 0.048, 0.309, 1.269)
            s.box(m.glint, f, 0.625 * side, 2.289, 1.61, 0.045, 0.027, 1.296)
            s.box(m.rail, f, 0.607 * side, 2.21, 1.61, 0.032, 0.059, 1.226)
            s.rod(m.zinc, f(0.465 * side, 2.235, 0.704), f(0.465 * side, 2.577, 0.934), 0.035)
        s.box(m.seam, f, 0, 2.285, 0.948, 1.35, 0.693, 0.107)
        s.box(m.glint, f, 0, 2.293, 1.012, 1.365, 0.714, 0.039)
        s.box(m.rail, f, 0, 2.163, 2.178, 1.233, 0.19, 0.124)
        s.box(m.zinc, f, 0, 2.248, 2.129, 1.237, 0.048, 0.03)
        s.box(m.glass, f, 0, 2.17, 2.024, 1.193, 0.029, 0.169)
        s.box(m.glint, f, 0, 2.179, 1.94, 1.212, 0.036, 0.026)
        s.box(m.ink, f, 0, 1.955, 1.562, 1.28, 0.06, 1.165)
        s.box(m.counter, f, 0, 1.985, 1.43, 1.238, 0.131, 0.037)
        count = (4, 5, 6, 3, 5)[i]
        for j in range(count):
            x = (j - (count - 1) / 2) * 0.185
            color = [m.pink, m.gold, m.mint, m.cream][(j + i) % 4]
            top = 1.565 + 0.029 * ((i + j) % 3)
            s.rod(color, f(x, 2.045, 1.449), f(x, 2.045, top), 0.05, 10, 0.061)
            s.rod(m.zinc, f(x, 2.045, top - 0.007), f(x, 2.045, top + 0.012), 0.063, 10)
            s.rod(m.cream, f(x, 2.045, 1.49), f(x, 2.045, 1.53), 0.059, 10)
        hand = 1 if i % 2 else -1
        for j in range(3 + i % 2):
            x = hand * (0.298 + 0.082 * j)
            top = 1.214 + 0.027 * ((i + j) % 4)
            s.rod(m.gold, f(x, 2.274, 1.031), f(x, 2.274, top), 0.013, 10, 0.039)
            s.rod(m.counter, f(x, 2.274, top - 0.028), f(x, 2.274, top - 0.017), 0.038, 10)
        s.box(m.slate, f, -0.34 * hand, 2.296, 1.136, 0.31, 0.077, 0.212)
        s.box(m.gold, f, -0.34 * hand, 2.336, 1.147, 0.235, 0.012, 0.134)
        s.box(m.rail, f, -0.34 * hand, 2.345, 1.147, 0.208, 0.01, 0.105)
        for n in range(3):
            s.box(m.mint, f, -0.34 * hand, 2.352, 1.178 - 0.031 * n, 0.142 - 0.03 * n, 0.005, 0.009)
        for x in (-0.434, 0.434):
            s.rod(m.rail, f(x, 2.531, 2.711), f(x, 2.531, 2.838), 0.029)
            s.rod(m.gold, f(x, 2.531, 2.713), f(x, 2.531, 2.788), 0.11, 14, 0.063)
            s.rod(m.bulb, f(x, 2.531, 2.666), f(x, 2.531, 2.715), 0.056, 10, 0.063)
        if i < 4:
            g = frame(ang + radians(21))
            for j, c in enumerate([m.gold, m.pink, m.mint, m.cream]):
                z = 1.871 - j * 0.116
                x = 0.019 * (-1) ** j
                s.box(m.counter, g, x, 2.354, z, 0.346, 0.032, 0.102)
                s.box(c, g, x, 2.373, z, 0.317, 0.012, 0.087)
                if i in (1, 2):
                    text = ("Salt", "Berry", "Mint", "Vanilla")[j]
                    lettering(
                        s,
                        m.ink,
                        m.font,
                        text,
                        0.245,
                        0.055,
                        lambda u, v, g=g, x=x, z=z: g(x + u, 2.382, z + v),
                    )
                else:
                    s.box(m.seam, g, x, 2.383, z, 0.214, 0.009, 0.019)
    # Closed crew door on rear wall, no assumed public entry.
    f = frame(radians(194))
    s.box(m.seam, f, 0, 2.331, 1.101, 1.15, 0.068, 2.202)
    s.box(m.zinc, f, 0, 2.368, 1.071, 1.049, 0.038, 2.142)
    s.box(m.glass, f, 0, 2.393, 1.622, 0.741, 0.031, 0.632)
    s.rod(m.rail, f(0.403, 2.434, 0.88), f(0.403, 2.434, 1.183), 0.027)
    for z in (0.88, 1.183):
        s.rod(m.rail, f(0.403, 2.373, z), f(0.403, 2.435, z), 0.022)
    s.finish(collection)
    fabric.finish(collection)


def make_can(collection, m):
    drum(collection, m)
    enamel(collection, m)
    windows(collection, m)
