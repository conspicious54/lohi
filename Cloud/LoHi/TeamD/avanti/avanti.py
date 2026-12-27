"""3200 Pecos. Model coordinates are east, north, up with a slight plan rotation."""

from math import cos, pi, sin
from random import Random

from mathutils import Vector

from forms import Parts

STREET = -0.32
DECK = 4.80
UPPER = 4.0
PATIO = -2.78
WIDTH = 36.945
BACK = 22.88
CORNER = [(0, 1.71), (1.9, 0), (13.2, 0), (13.2, 8.96), (0, 8.96)]
WOOD = ("cedar", "board", "wood", "oak", "wood")
PANE = ("shade", "glass", "shade", "glass", "sky")


class Elevation:
    """A plane with a horizontal station and an outward offset."""

    def __init__(self, parts, start, end):
        self.parts = parts
        self.start = Vector(start)
        self.width = (Vector(end) - self.start).length
        self.u = (Vector(end) - self.start).normalized()
        self.n = Vector((self.u.y, -self.u.x))

    def band(self, mat, a, b, z, Z, offset, thick):
        p = self.start + self.n * offset
        q = p + self.u * a
        r = p + self.u * b
        self.parts.slab(mat, [q, r, r + self.n * thick, q + self.n * thick], z, Z)

    def window(self, a, b, z, Z, n, door=False):
        # Recessed panes between deep metal heads and projecting mullions.
        for h in (z, Z - 0.087):
            self.band("iron", a, b, h, h + 0.087, 0, 0.121)
        for i in range(n):
            p = a + (b - a) * i / n
            q = a + (b - a) * (i + 1) / n
            t = Z - 0.62
            self.band(PANE[i % len(PANE)], p, q, z + 0.087, t, 0.001, 0.031)
            self.band("sky", p, q, t, Z - 0.087, 0.001, 0.031)
            self.band("iron", p, q, t - 0.03, t + 0.03, 0.034, 0.064)
            self.band("gleam", p + 0.08, p + 0.107, z + 0.14, t - 0.057, 0.034, 0.008)
            if door:
                self.band("iron", p, q, z + 0.09, z + 0.25, 0.035, 0.069)
                x = q - 0.15 if i % 2 == 0 else p + 0.15
                self.band(
                    "zinc", x - 0.019, x + 0.019, z + 0.75, z + 1.37, 0.104, 0.085
                )
            else:
                self.band("iron", p, q, z + 0.65, z + 0.684, 0.034, 0.043)
        for i in range(n + 1):
            p = a + (b - a) * i / n
            self.band("soot", p - 0.036, p + 0.036, z + 0.087, Z - 0.087, 0.037, 0.079)

    def siding(self, a, b, z, Z, rng):
        count = round((Z - z) / 0.19)
        for i in range(count):
            y = z + (Z - z) * i / count
            s = a
            while s < b - 0.02:
                end = min(s + rng.uniform(2.55, 5.65), b)
                self.band(
                    rng.choice(WOOD),
                    s,
                    end - 0.009,
                    y,
                    y + (Z - z) / count - 0.009,
                    -0.019,
                    0.019,
                )
                s = end


def arrival(p, rng):
    p.use("Pecos | former print shop")
    B = p.box
    # Stem walls set back from the south and west finishes.
    p.slab(
        "brick",
        [(0.16, 1.81), (1.96, 0.14), (13.2, 0.14), (13.2, 8.96), (0.16, 8.96)],
        -2.83,
        4.51,
    )
    p.slab("beam", CORNER, 4.51, 4.77)
    p.slab("seat", CORNER, 4.77, DECK)
    B("stucco", 0, 13.2, 8.96, BACK, -2.85, -0.35)
    B("beam", 0.75, 13.2, 8.96, BACK, -0.35, 4.78)
    B("beam", 0.025, 0.75, 8.96, 10.5, -0.35, 4.78)
    B("beam", 0.025, 0.75, 13.06, BACK, -0.35, 4.78)
    B("tar", 0.025, 16.4, 8.96, 15.52, 4.78, 9.63)
    B("tar", 16.4, 19.75, 11.34, 15.52, UPPER, 9.63)
    B("tar", 16.4, 19.75, 8.96, 11.34, 7.06, 9.63)
    B("tar", 0.025, 6.24, 15.52, BACK, 4.78, 9.66)
    B("tar", 6.24, 19.75, 15.52, BACK, 4.78, 8.14)
    west = Elevation(p, (0, BACK), (0, 0))
    corner = Elevation(p, (0, 1.71), (1.90, 0))
    for wall, a, b in [(west, BACK - 8.96, BACK - 1.71), (corner, 0, corner.width)]:
        wall.band("concrete", a, b, -1.26, -0.36, -0.16, 0.16)
        wall.siding(a, b, -0.36, 0.55, rng)
        wall.window(a + 0.04, b - 0.04, 0.55, 3.57, 5 if wall == west else 2)
        wall.band("beam", a, b, 3.57, 3.74, -0.165, 0.19)
        wall.band("wash", a, b, 3.74, 4.53, -0.17, 0.18)
        for i in range(int((b - a) / 0.285)):
            x = a + 0.285 * i
            wall.band(
                rng.choice(("chalk", "brick", "wash", "wash")),
                x,
                x + 0.25,
                4.01,
                4.18,
                0.01,
                0.043,
            )
        for z in (3.8, 4.27, 4.38):
            wall.band("wash", a, b, z, z + 0.063, 0.011, 0.047)
    # Entrance is an actual recess. Glazed leaves are closed at its back.
    p.use("Pecos | entry")
    B("concrete", 0, 0.75, 10.50, 13.06, -0.35, STREET)
    B("beam", 0.021, 0.75, 10.50, 13.06, 3.18, 4.78)
    west.siding(0, BACK - 13.06, -0.32, 4.78, rng)
    west.siding(BACK - 10.5, BACK - 8.96, -0.32, 4.78, rng)
    west.siding(BACK - 13.06, BACK - 10.50, 3.18, 4.78, rng)
    west.siding(0, BACK - 8.96, 4.78, 9.88, rng)
    west.window(0.34, 9.38, 0.62, 4.65, 6)
    west.window(0.34, 13.45, 5.97, 8.18, 9)
    west.window(12.67, 13.82, 0.52, 3.52, 1)
    Elevation(p, (0.747, 13.06), (0.747, 10.50)).window(
        0.049, 2.511, STREET, 3.18, 2, True
    )
    B("iron", -0.24, 0.77, 10.38, 13.18, 3.14, 3.27)
    B("amber", -0.16, -0.12, 10.55, 13.01, 3.11, 3.14)
    for y in (10.44, 13.12):
        B("iron", -0.135, 0.08, y - 0.06, y + 0.06, STREET, 3.14)
    # Set out a small street number above the recessed bay.
    digits = {"3": "abgcd", "2": "abged", "0": "abcdef"}
    for i, char in enumerate("3200"):
        x = 10.31 + 0.31 * i
        for key, (dx, w, h, d) in zip(
            "abcdefg",
            [
                (0, 0.22, 0.39, 0.04),
                (0.18, 0.04, 0.21, 0.18),
                (0.18, 0.04, 0.04, 0.17),
                (0, 0.22, 0, 0.04),
                (0, 0.04, 0.04, 0.17),
                (0, 0.04, 0.21, 0.18),
                (0, 0.22, 0.19, 0.04),
            ],
        ):
            if key in digits[char]:
                west.band(
                    "cream", x + dx, x + dx + w, 3.64 + h, 3.64 + h + d, 0.012, 0.034
                )


def weathered_wall(p, rng):
    p.use("32nd | painted masonry")
    B = p.box
    B("stucco", 1.9, 13.2, 0.01, 0.16, -2.82, -0.26)
    B("fired", 1.9, 13.2, 0.018, 0.155, -0.26, 4.52)
    # Uneven remnants of painted courses, interrupted by a punched opening.
    for row in range(34):
        z = -0.26 + 0.14 * row
        a = 1.90
        for i in range(36):
            b = min(13.2, a + (0.17 if i == 0 and row % 2 else 0.34))
            if b - a > 0.015:
                m = rng.choice(("brick", "brick", "clay", "fired", "ochre"))
                if 1.12 < z < 2.04 and rng.random() < 0.54:
                    m = rng.choice(("blue", "chalk", "wash"))
                elif rng.random() < 0.17 + (row > 23) * 0.17:
                    m = "wash"
                B(m, a, b - 0.009, 0.0, 0.029, z, z + 0.132)
            a = b
    wall = Elevation(p, (0, 0), (13, 0))
    wall.window(6.71, 7.58, 1.25, 2.83, 1)
    for h in (3.03, 4.31, 4.45):
        B("fired", 1.9, 13.2, -0.036, 0.041, h, h + 0.072)
    # Faded horizontal marks stand in for illegible wall advertising.
    for i in range(26):
        a = 2.08 + i * 0.41
        for h in (3.26, 3.76):
            if rng.random() < 0.8:
                B("wash", a, a + 0.28, -0.013, 0, h, h + 0.063)
                B("chalk", a, a + 0.054, -0.013, 0, h + 0.063, h + 0.30)


def roof(p, rng):
    p.use("Rooftop | upper hall")
    B = p.box
    front = Elevation(p, (0, 8.939), (19.75, 8.939))
    front.siding(0, 16.4, 4.80, 9.88, rng)
    front.siding(16.4, 19.75, 7.06, 9.88, rng)
    for a in (1.18, 10.35):
        front.window(a, a + 1.05, 4.80, 7.81, 1, True)
        B("iron", a + 0.23, a + 0.82, 8.65, 8.96, 7.94, 8.12)
        B("lamp", a + 0.25, a + 0.80, 8.67, 8.92, 7.90, 7.94)
    front.window(12.19, 16.19, 5.83, 7.95, 3)
    front.window(3.55, 9.18, 5.88, 7.85, 3)
    B("beam", 3.2, 9.46, 8.47, 8.96, 5.79, 5.89)
    B("canvas", 3.18, 9.42, 8.23, 8.96, 8.02, 8.14)
    B("red", 3.18, 9.42, 8.21, 8.26, 7.82, 8.02)
    for x in (3.3, 9.3):
        p.bar("iron", (x, 8.22, 8.02), (x, 8.90, 8.6), 0.046)
    for a, b, y, Y, z in (
        (0, 19.75, 8.96, 15.52, 9.88),
        (0, 6.24, 15.52, BACK, 9.88),
        (6.24, 19.75, 15.52, BACK, 8.35),
    ):
        B("tar", a, b, y, Y, z - 0.25, z - 0.14)
        for t in (y, Y - 0.105):
            B("iron", a, b, t, t + 0.105, z - 0.14, z)
        for t in (a, b - 0.105):
            B("iron", t, t + 0.105, y + 0.105, Y - 0.105, z - 0.14, z)
    for x, y, z in [
        (3.86, 12.62, 9.74),
        (4.1, 17.55, 9.74),
        (11.26, 17.54, 8.21),
        (15.9, 13.35, 9.74),
    ]:
        B("iron", x, x + 1.45, y, y + 1.01, z, z + 0.17)
        B("zinc", x, x + 1.45, y, y + 1.01, z + 0.17, z + 0.97)
        for j in range(7):
            B(
                "rim",
                x + 0.08 + 0.19 * j,
                x + 0.19 + 0.19 * j,
                y - 0.023,
                y,
                z + 0.23,
                z + 0.89,
            )


def terrace(p):
    p.use("Bleachers | seating and aisle")
    B = p.box
    # Seating and a parallel 1.56 m stair aisle, same run, different rises.
    B("stucco", 13.2, 16.38, 0, 8.96, -2.85, 2.64)
    for i in range(6):
        x = 13.2 + i * 0.53
        z = DECK - 0.36 * i
        B("board", x, x + 0.53, 0, 6.38, 2.64, z - 0.067)
        B("oak", x, x + 0.53, 0, 6.38, z - 0.067, z)
        p.bar("rim", (x, 0.08, z + 1.07), (x + 0.53, 0.08, z + 0.71), 0.055)
        for y in (0.08, 6.355):
            p.bar("rim", (x, y, z), (x, y, z + 1.07), 0.052)
            for h in range(1, 7):
                p.bar(
                    "rim",
                    (x, y, z + 0.15 * h),
                    (x + 0.53, y, z + 0.15 * h - 0.36),
                    0.015,
                )
    for i in range(11):
        x = 13.2 + i * 0.265
        top = DECK - 0.18 * (i + 1)
        B("seat", x, x + 0.265, 6.38, 8.96, 2.64, top)
    p.bar("rim", (13.2, 6.355, 5.87), (16.38, 6.355, 3.71), 0.055)
    p.railing((16.32, 0.08, 3.0), (16.32, 6.31, 3.0))
    p.railing((16.32, 6.31, 2.64), (16.32, 8.91, 2.64))
    p.use("Bleachers | painted end")
    # Original blue and white medallion on the end wall.
    p.solid(
        "stucco",
        [
            (13.19, -0.082, -2.4),
            (16.38, -0.082, -2.4),
            (16.38, -0.082, 2.73),
            (13.19, -0.082, 4.90),
        ],
        (0, -0.08, 0),
    )
    B("stucco", 13.2, 16.38, -0.082, 0, -2.4, 2.64)
    for j, (r, mat) in enumerate([(1.45, "blue"), (1.33, "canvas"), (1.26, "blue")]):
        ring = [
            (
                14.78 + r * cos(i * pi / 24),
                -0.162 - j * 0.012,
                1.92 + r * sin(i * pi / 24),
            )
            for i in range(48)
        ]
        p.solid(mat, ring, (0, -0.012, 0))
    B("red", 13.48, 16.08, -0.218, -0.198, 1.69, 2.15)
    for s in (-1, 1):
        for i in range(-3, 4):
            x = 14.78 + 0.289 * i
            z = 1.92 + 0.57 * s
            p.solid(
                "cream",
                [
                    (x + 0.079 * cos(i * pi / 2), -0.198, z + 0.097 * sin(i * pi / 2))
                    for i in range(4)
                ],
                (0, -0.014, 0),
            )
    p.use("Deck | mesh guards")
    for a, b in [
        ((0.09, 8.95), (0.09, 1.78)),
        ((0.09, 1.78), (1.965, 0.08)),
        ((1.965, 0.08), (13.2, 0.08)),
    ]:
        p.railing((*a, DECK), (*b, DECK))
    for i in range(42):
        y = 0.20 + 0.201 * i
        x = max(0.16, 2.0 - 1.11 * y)
        B("board", x, 13.18, y, y + 0.009, 4.80, 4.805)


def furniture(p, x, y, z, rotate=False):
    def piece(m, a, b, c, d, h, k):
        if rotate:
            a, b, c, d = c, d, -b, -a
        p.box(m, x + a, x + b, y + c, y + d, z + h, z + k)

    for i in (-0.72, 0.72):
        piece("iron", i - 0.055, i + 0.055, -0.66, 0.66, 0, 0.08)
        piece("iron", i - 0.055, i + 0.055, -0.18, 0.18, 0.08, 0.76)
        for j in (-0.6, 0.6):
            piece("iron", i - 0.055, i + 0.055, j - 0.046, j + 0.046, 0.08, 0.42)
    for j in (-0.65, 0.65):
        piece("seat", -0.99, 0.99, j - 0.147, j + 0.147, 0.42, 0.48)
    for j in (-0.25, 0, 0.25):
        piece("oak", -1.0, 1.0, j - 0.117, j + 0.117, 0.76, 0.816)


def parasol(p, x, y, z):
    p.bar("oak", (x, y, z + 0.817), (x, y, z + 2.97), 0.046)
    for i in range(8):

        def vertex(j):
            return (x + 1.37 * cos(j * pi / 4), y + 1.37 * sin(j * pi / 4), z + 2.51)

        p.solid("canvas", [(x, y, z + 2.91), vertex(i), vertex(i + 1)], (0, 0, 0.036))


def planters(p, rng):
    p.use("Patios | planters")
    for x, y, z, length in [
        (3.4, 0.19, DECK, 1.48),
        (8.5, 0.19, DECK, 1.48),
        (21.13, 5.46, PATIO, 2.6),
        (26.11, 5.46, PATIO, 2.6),
    ]:
        h = 0.72 if z > 0 else 0.64
        p.box("board", x, x + length, y, y + 0.31, z, z + h)
        for i in range(20):
            a = x + rng.uniform(0.02, length - 0.02)
            b = y + rng.uniform(0.015, 0.285)
            t = z + h + rng.uniform(0.10, 0.27)
            p.bar(
                rng.choice(("sage", "leaf")),
                (a, b, z + h),
                (a + 0.12, b - 0.09, t),
                0.074,
            )
            if i % 3 == 1:
                p.box(
                    "bud", a + 0.077, a + 0.17, b - 0.14, b - 0.05, t - 0.04, t + 0.053
                )


def stairs(p):
    p.use("East stair | two flights")
    B = p.box
    mid = -0.20
    B("steel", 16.42, 19.79, 0.045, 1.49, mid - 0.17, mid)
    B("steel", 16.42, 18.26, 7.85, 8.96, UPPER - 0.17, UPPER)
    for x in (16.52, 19.65):
        B("rim", x - 0.066, x + 0.066, 0.15, 0.28, PATIO, mid - 0.17)
    for x in (16.52, 18.17):
        B("rim", x - 0.056, x + 0.056, 8.58, 8.70, PATIO, UPPER - 0.17)
    p.railing((16.45, 0.08, mid), (19.755, 0.08, mid))
    p.railing((19.755, 0.08, mid), (19.755, 1.49, mid))
    p.railing((16.45, 0.08, mid), (16.45, 1.49, mid))
    # Rises run in opposite directions off the same landing.
    for x, X, n, run, end in [
        (16.45, 18.02, 24, 0.265, UPPER),
        (18.12, 19.755, 15, 0.29, PATIO),
    ]:
        rise = (end - mid) / n
        for i in range(n):
            y = 1.49 + run * i
            top = mid + rise * (i + 1)
            B("rim", x, X, y, y + run, top - 0.073, top)
            B("zinc", x, X, y, y + 0.027, top, top + 0.004)
        for s in (x, X):
            p.bar(
                "steel",
                (s, 1.49, mid - 0.095),
                (s, 1.49 + run * n, end - 0.095),
                0.092,
                0.233,
            )
            p.railing((s, 1.49, mid), (s, 1.49 + run * n, end))
    # The open edge of the landing stops at the stair mouth.
    p.railing((18.025, 7.85, UPPER), (19.78, 7.85, UPPER))
    B("steel", 18.26, 19.82, 7.85, 8.96, UPPER - 0.17, UPPER)
    B("steel", 19.72, 19.82, 7.85, 8.96, PATIO, UPPER - 0.17)
    p.railing((16.45, 7.85, UPPER), (16.45, 8.96, UPPER))


def lettering(p):
    p.use("South | block letters")
    # Each stroke is a painted plate. No logo file or typeface.
    for i, c in enumerate("AVANTI"):
        x = 22.16 + i * 2.13

        def stroke(pts, x=x):
            p.solid(
                "canvas", [(x + a, 8.889, 1.37 + b) for a, b in pts], (0, -0.021, 0)
            )

        def rect(a, b, h, k):
            stroke([(a, h), (b, h), (b, k), (a, k)])

        if c in "AV":
            for side in (0, 1):
                pts = [(0, 0), (0.43, 0), (0.8, 2.05), (0.8, 2.61), (0.60, 2.61)]
                if side:
                    pts = [(1.6 - a, b) for a, b in pts[::-1]]
                if c == "V":
                    pts = [(a, 2.61 - b) for a, b in pts[::-1]]
                stroke(pts)
            if c == "A":
                stroke([(0.549, 0.66), (1.051, 0.66), (0.982, 1.04), (0.618, 1.04)])
        if c == "N":
            rect(0.09, 0.48, 0, 2.61)
            rect(1.14, 1.53, 0, 2.61)
            stroke([(0.48, 1.61), (1.14, 0), (1.14, 1.02), (0.48, 2.61)])
        if c == "T":
            rect(0.57, 1.02, 0, 2.2)
            rect(0.014, 1.58, 2.2, 2.61)
        if c == "I":
            rect(0.45, 0.90, 0, 2.61)


def pavilion(p):
    p.use("East | charcoal wing")
    B = p.box
    B("navy", 13.2, WIDTH, 8.95, BACK, -3.48, 3.84)
    B("navy", 13.2, 16.4, 8.96, BACK, 3.84, 4.80)
    B("iron", 16.4, WIDTH, 8.95, BACK, 3.84, 3.97)
    B("seat", 16.4, WIDTH, 8.95, BACK, 3.97, UPPER)
    B("navy", 16.4, WIDTH, 8.901, 8.95, -0.43, UPPER)
    B("navy", 19.78, WIDTH, 8.901, 8.95, UPPER, 4.36)
    front = Elevation(p, (0, 8.90), (WIDTH, 8.90))
    for x in (19.84, 23.46, 27.08, 30.70, 34.32):
        front.window(x, x + 1.84, -0.33, 1.10, 1)
    # Light-coloured vertical stripes interpret the painted trunks.
    for j in range(20):
        x = 19.90 + 0.852 * j
        B("sky", x, x + 0.849, 8.93, 8.95, PATIO, -0.43)
        B("chalk", x + 0.52, x + 0.66, 8.906, 8.93, PATIO, -0.43)
        p.bar("chalk", (x + 0.59, 8.91, -1.6), (x + 0.13, 8.91, -0.78), 0.026, 0.047)
    low = Elevation(p, (0, 8.89), (WIDTH, 8.89))
    for x in (21.57, 26.2, 31.54):
        low.window(x, x + 1.81, -2.33, -0.51, 2)
    for x, w in ((23.64, 2.02), (34.73, 1.11)):
        low.window(x, x + w, PATIO, -0.51, 2 if w > 2 else 1, True)
    p.use("East | canopy and slatted screens")
    for y in (9.07, 15.47):
        for x in (19.85, 24.05, 28.31, 32.58, 36.78):
            B("zinc", x - 0.065, x + 0.065, y - 0.076, y + 0.076, UPPER, 7.86)
        B("iron", 19.75, WIDTH, y - 0.10, y + 0.10, 7.77, 7.95)
    B("canvas", 19.75, WIDTH, 8.89, 15.68, 7.95, 8.10)
    for i in range(19):
        x = 19.84 + i * 0.944
        B("zinc", x, x + 0.043, 8.91, 15.64, 8.1, 8.145)
    for x in (19.82, 24.05, 28.31, 32.58, 36.78):
        B("steel", x - 0.04, x + 0.04, 9.17, 15.37, 7.68, 7.96)
    for i in range(12):
        z = 4.6 + i * 0.24
        B("wood", 20.1, 35.56, 15.46, 15.54, z, z + 0.117)
    p.railing((19.8, 9.0, UPPER), (36.87, 9.0, UPPER))
    p.railing((36.87, 9.0, UPPER), (36.87, 22.80, UPPER))
    p.railing((36.87, 22.80, UPPER), (19.77, 22.80, UPPER))
    # Protect the edge of the raised return and keep a landing clear.
    p.railing((19.78, 7.85, UPPER), (19.78, 9.0, UPPER))
    p.use("Lower court | folded metal awning")
    B("steel", 20.28, 29.61, 6.63, 8.95, -0.36, -0.245)
    for i in range(13):
        y = 6.64 + 0.182 * i
        B("zinc", 20.28, 29.61, y, y + 0.059, -0.245, -0.185)
    for x in (21.12, 29.48):
        B("iron", x - 0.065, x + 0.065, 6.70, 6.83, PATIO, -0.36)
    B("concrete", 16.4, 29.61, 0.04, 8.95, PATIO - 0.14, PATIO)
    B("concrete", 29.61, WIDTH, 7.22, 8.95, PATIO - 0.14, PATIO)
    for x in (22.13, 27.07):
        furniture(p, x, 7.49, PATIO)
    for x in (21.38, 24.38, 27.38, 30.38, 33.38, 35.86):
        furniture(p, x, 11.9, UPPER)
    for x in (3.32, 7.00, 10.72):
        furniture(p, x, 2.58, DECK)
        if x != 7.0:
            parasol(p, x, 2.58, DECK)
    for x in (3.25, 6.82, 10.58):
        furniture(p, x, 5.30, DECK)
    lettering(p)


def festoon(p):
    p.use("Deck | catenary lights")
    for a, b, sag in [
        ((1.0, 0.94, 7.96), (5.2, 8.27, 8.19), 0.48),
        ((5.2, 8.27, 8.19), (12.78, 0.32, 7.96), 0.51),
        ((12.78, 0.32, 7.96), (17.42, 8.88, 8.02), 0.56),
        ((19.85, 9.06, 7.66), (28.31, 9.06, 7.66), 0.33),
        ((28.31, 9.06, 7.66), (36.78, 9.06, 7.66), 0.33),
    ]:
        pt = Vector(a)
        for i in range(1, 14):
            t = i / 13
            q = Vector(a).lerp(Vector(b), t)
            q.z -= sag * 4 * t * (1 - t)
            p.bar("soot", pt, q, 0.014)
            p.bar("iron", q, q - Vector((0, 0, 0.065)), 0.037)
            p.bar("lamp", q - Vector((0, 0, 0.065)), q - Vector((0, 0, 0.148)), 0.074)
            pt = q
    for x, y in ((1.0, 0.94), (12.78, 0.32)):
        p.bar("iron", (x, y, DECK), (x, y, 7.99), 0.066)


def build(collection):
    p = Parts()
    rng = Random(45520)
    arrival(p, rng)
    weathered_wall(p, rng)
    roof(p, rng)
    pavilion(p)
    terrace(p)
    stairs(p)
    planters(p, rng)
    festoon(p)
    return p.finish(collection)
