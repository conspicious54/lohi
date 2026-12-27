"""Original exterior solids, in Boulder-aligned metres. See README for axes."""

import json
from collections import defaultdict
from math import cos, hypot, pi, sin
from pathlib import Path

RECORDS = json.loads(Path(__file__).with_name("records.json").read_text())
SITES = RECORDS["sites"]
# Axial centre lines of the two test walks. These are private preview guides.
WALKS = {
    "15th": [(-265.7, 4.65), (-223, 5.04)],
    "16th": [(-134, -9.35), (-11, -9.35)],
}


# Each mesh has independently closed components. No boolean cutting of host meshes.
class Geometry:
    def __init__(self):
        self.meshes = defaultdict(list)
        self.entries = []
        self.site = "preview"

    def solid(self, a, b, mat, role="detail"):
        n = len(a)
        faces = [tuple(reversed(range(n))), tuple(range(n, n * 2))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        self.meshes[self.site, role].append((a + b, faces, mat))

    def slab(self, ring, lo, hi, mat, role="detail"):
        self.solid([(u, v, lo) for u, v in ring], [(u, v, hi) for u, v in ring], mat, role)

    def mass(self, address, ring, height, mat):
        self.site = address
        self.slab(ring, 0, height, mat, "shell")
        self.slab(ring, height, height + 0.07, "roof", "roof")
        for a, b in zip(ring, ring[1:] + ring[:1]):
            wall = Wall(self, a, b)
            wall.box(wall.width / 2, height + 0.07, wall.width, 0.24, "cap", 0.035, 0.19, "roof")
            wall.box(wall.width / 2, height + 0.31, wall.width, 0.055, "flash", 0.065, 0.25, "roof")

    def vents(self, u, v, h, count=2):
        wall = Wall(self, (u, v), (u + 3, v))
        for i in range(count):
            x = i * 2.25
            wall.box(x, h + 0.07, 1.86, 0.5, "metal", 0, 1.28, "roof")
            wall.box(x, h + 0.57, 1.94, 0.08, "cap", 0.04, 1.38, "roof")
            for j in range(5):
                wall.box(x, h + 0.13 + j * 0.08, 1.6, 0.032, "iron", 0.025, 0.035, "roof")


class Wall:
    """Wall viewed from street. x runs to viewer's right. p is projection towards street."""

    def __init__(self, model, a, b):
        self.m = model
        self.a = a
        dx, dy = b[0] - a[0], b[1] - a[1]
        self.width = hypot(dx, dy)
        self.tx, self.ty = dx / self.width, dy / self.width

    def point(self, x, p=0):
        return (self.a[0] + x * self.tx + p * self.ty, self.a[1] + x * self.ty - p * self.tx)

    def box(self, x, z, w, h, mat, p=0.1, d=0.11, role="detail"):
        self.m.slab(
            [self.point(x + s * w / 2, q) for s, q in [(-1, p), (1, p), (1, p - d), (-1, p - d)]],
            z,
            z + h,
            mat,
            role,
        )

    def profile(self, x, width, pz, mat):
        def side(s):
            return [(*self.point(x + s * width / 2, p), z) for p, z in pz]

        self.m.solid(side(-1), side(1), mat)

    def arch(self, x, z, r, band):
        for k in range(17):

            def edge(p, k=k):
                return [
                    (*self.point(x + d * cos(a * pi / 17), p), z + d * sin(a * pi / 17))
                    for d, a in [(r, k), (r + band, k), (r + band, k + 1), (r, k + 1)]
                ]

            self.m.solid(edge(0.025), edge(0.28), "stone" if k % 2 else "sand")

    def window(self, x, z, w, h, n=2, frame="iron", sash=0.67, p=0, glass=None):
        glass = glass or ("glaze", "sky", "deep", "glaze", "dusk")[int(abs(x * 1.6 + z * 3)) % 5]
        b = 0.061 if h < 2.3 else 0.087
        self.box(x, z, w, h, glass, p + 0.046, 0.061)
        for i in range(n + 1):
            self.box(x + (w - b) * (i / n - 0.5), z, b, h, frame, p + 0.122, 0.098)
        for t in [z, z + h - b]:
            self.box(x, t, w, b, frame, p + 0.126, 0.121)
        if sash:
            self.box(x, z + h * sash, w, 0.042, frame, p + 0.109, 0.085)
        self.box(
            x, z - 0.085, w + 0.12, 0.09, "sand" if frame == "cream" else "metal", p + 0.18, 0.19
        )

    def lamp(self, x, z):
        self.box(x, z, 0.18, 0.42, "iron", 0.18, 0.19)
        self.box(x, z + 0.04, 0.13, 0.33, "lamp", 0.24, 0.11)
        for dz in [0.025, 0.36]:
            self.box(x, z + dz, 0.21, 0.055, "brass", 0.26, 0.16)

    def digits(self, x, z, code, p=0.22):
        # Cast-metal stroke numerals. No fonts, logos or decals.
        self.box(x, z - 0.036, 0.81, 0.359, "iron", p, 0.12)
        for i, c in enumerate(code):
            cx = x + (i - 1.5) * 0.182
            for part in (
                "abcdef",
                "bc",
                "abged",
                "abgcd",
                "fgbc",
                "afgcd",
                "afedcg",
                "abc",
                "abcdefg",
                "abfgcd",
            )[int(c)]:
                if part in "agd":
                    self.box(
                        cx, z + 0.13 * "dga".index(part), 0.131, 0.016, "brass", p + 0.026, 0.032
                    )
                else:
                    self.box(
                        cx + (0.057 if part in "bc" else -0.057),
                        z + (0.13 if part in "bf" else 0),
                        0.018,
                        0.134,
                        "brass",
                        p + 0.027,
                        0.033,
                    )

    def entry(self, x, code, steps=0, label=True):
        # Closed threshold. The probe stops outside the door, inside the landing.
        z = steps * 0.145
        self.box(x, z, 1.69, 2.55, "iron", 0.11, 0.14)
        for sign in [-1, 1]:
            cx = x + sign * 0.38
            self.box(cx, z + 0.055, 0.734, 2.34, "oak", 0.16, 0.11)
            self.box(cx, z + 0.43, 0.58, 1.83, "deep", 0.18, 0.04)
            self.box(cx, z + 0.065, 0.71, 0.145, "brass", 0.185, 0.06)
            self.box(x + sign * 0.105, z + 0.86, 0.035, 0.54, "brass", 0.247, 0.071)
        self.box(x, z + 2.46, 1.9, 0.144, "metal", 0.19, 0.22)
        if label:
            self.digits(x, z + 2.671, code)
        for sign in [-1, 1]:
            self.lamp(x + sign, 1.79 + z)
        for i in range(steps):
            length = 1.18 + 0.33 * (steps - i - 1)
            self.box(x, 0.145 * i, 2.08, 0.145, "stone", length, length, "steps")
        if steps >= 2:
            for sign in [-1, 1]:
                side = x + sign * 0.96
                end = 1.14 + 0.33 * (steps - 1)
                for p, h in [(0.31, z), (1.1, z), (end, 0.145)]:
                    self.box(side, h, 0.047, 0.88, "iron", p, 0.047)
                self.box(side, z + 0.855, 0.064, 0.06, "iron", 1.10, 0.84)
                self.profile(
                    side,
                    0.064,
                    [(1.08, z + 0.855), (end, 1.0), (end, 1.06), (1.08, z + 0.915)],
                    "iron",
                )
        self.m.entries.append(
            {
                "site": self.m.site,
                "address": code,
                "start": self.point(x),
                "tangent": [self.tx, self.ty],
                "steps": steps,
            }
        )

    def awning(self, x, z, w, mat):
        self.profile(
            x, w, [(0.04, z + 0.58), (1.10, z + 0.25), (1.10, z + 0.18), (0.04, z + 0.51)], mat
        )
        self.box(x, z, w, 0.25, mat, 1.11, 0.07)
        self.box(x, z + 0.027, w + 0.02, 0.023, "cream", 1.126, 0.04)
        for s in [-1, 1]:
            self.profile(
                x + s * (w / 2 - 0.09),
                0.045,
                [(0.04, z - 0.25), (1.07, z + 0.14), (1.07, z + 0.18), (0.04, z - 0.21)],
                "iron",
            )

    def balcony(self, x, z, w, p=1.18):
        self.box(x, z, w, 0.165, "stone", p, p + 0.08)
        for i in range(int(w / 0.17) + 1):
            self.box(
                x + (w - 0.085) * (i / int(w / 0.17) - 0.5),
                z + 0.165,
                0.029,
                0.98,
                "iron",
                p,
                0.044,
            )
        self.box(x, z + 1.13, w, 0.068, "iron", p + 0.02, 0.094)
        for s in [-1, 1]:
            for j in range(6):
                self.box(
                    x + s * (w / 2 - 0.042), z + 0.165, 0.038, 0.975, "iron", p * (j + 1) / 7, 0.04
                )
            self.box(x + s * (w / 2 - 0.042), z + 1.132, 0.078, 0.065, "iron", p, p + 0.02)


def secondary(wall, n, levels):
    for i in range(n):
        for z in levels:
            wall.window(wall.width * (i + 0.5) / n, z, 1.42, 1.65, frame="metal")


def wedge(m):
    # 37074 extends across three different vintages. Stop at the Umatilla seam.
    a, b, c = (-265.97, 7.76), (-237.94, 8.46), (-251.67, 22.03)
    m.mass("1513", [a, b, c], 4.82, "umber")
    f = Wall(m, a, b)
    for z, h, p, mat in [
        (0, 0.45, 0.066, "stone"),
        (3.38, 0.13, 0.21, "sand"),
        (4.45, 0.12, 0.16, "terra"),
        (4.59, 0.21, 0.27, "cream"),
    ]:
        f.box(f.width / 2, z, f.width, h, mat, p, p + 0.01)
    bay = f.width / 7
    for i in range(8):
        x = 0.22 + (f.width - 0.44) * i / 7
        f.box(x, 0, 0.43, 4.42, "red", 0.15, 0.21)
        f.box(x, 0, 0.5, 0.55, "stone", 0.22, 0.27)
        f.box(x, 3.99, 0.51, 0.14, "sand", 0.22, 0.27)
        f.box(x, 4.13, 0.38, 0.31, "cream", 0.17, 0.24)
    for i in range(7):
        x = bay * (i + 0.5)
        if i == 3:
            f.entry(x, "1513")
            for s in [-1, 1]:
                f.box(x + s * 1.38, 0.47, 0.34, 2.56, "oak", 0.126, 0.16)
            f.awning(x, 2.99, 3.52, "spruce")
        else:
            f.window(x, 0.51, bay - 0.56, 2.54, 4, "oak", 0.76)
            if i in (0, 1, 5, 6):
                f.awning(x, 2.77, bay - 0.51, "spruce")
        for j in range(9):
            f.box(x + (j - 4) * 0.336, 3.67, 0.16, 0.38, "terra", 0.091, 0.1)
    m.vents(-255, 15, 4.82, 2)


def rise(m):
    ring = [
        (-236.28, 7.36),
        (-224.59, 7.41),
        (-219.98, 12.08),
        (-235.84, 27.88),
        (-246.4, 17.36),
        (-237.50, 8.56),
        (-236.28, 8.58),
    ]
    m.mass("1539", ring, 13.65, "slate")
    f = Wall(m, *ring[:2])
    f.entry(9.88, "1539", 1)
    f.window(4.1, 0.26, 7.17, 2.63, 5, sash=0.84)
    f.box(9.75, 3.07, 3.72, 0.15, "metal", 1.02, 1.09)
    for i in range(4):
        z = 3.29 + i * 2.57
        f.window(5.90, z + 0.22, 10.95, 2.12, 7, "iron", 0.81)
        f.box(5.84, z - 0.11, 11.85, 0.23, "cream", 0.71, 0.78)
        f.balcony(3.12 if i % 2 else 8.33, z + 0.08, 5.31, 0.79)
        f.box(5.86, z + 0.14, 0.42, 2.3, "cream", 0.48, 0.51)
    for x in [0.12, 11.53]:
        f.box(x, 3.1, 0.42, 10.59, "cream", 0.49, 0.51)
    f.box(5.9, 13.45, 12.13, 0.26, "cream", 0.91, 0.97)
    side = Wall(m, ring[1], ring[2])
    for i in range(25):
        side.box(0.17 + i * 0.249, 0, 0.105, 13.84, "cedar" if i % 3 else "oak", 0.25, 0.27)
    rear = Wall(m, ring[2], ring[3])
    secondary(rear, 6, [0.84, 4.01, 6.59, 9.15, 11.62])
    for j in range(5):
        rear.box(rear.width / 2, 3.21 + j * 2.57, rear.width, 0.195, "cream", 0.35, 0.37)
    secondary(Wall(m, ring[3], ring[4]), 4, [6.56, 9.16, 11.61])
    # Panel joints on the exposed party wall above the lower adjacent roof.
    party = Wall(m, ring[4], ring[5])
    for i in range(12):
        party.box(0.44 + i * 1.07, 5.42, 0.085, 8.14, "metal", 0.074, 0.087)
    for z in (5.46, 8.35, 10.98, 13.43):
        party.box(6.35, z, 12.69, 0.081, "flash", 0.086, 0.1)
    m.vents(-237, 16, 13.65)


def exchange(m):
    a, b, c, d = SITES["2559"]["outline"]
    m.mass("2559", [d, c, b, a], 10.91, "blond")
    front = Wall(m, d, c)
    for f, n in [(front, 9), (Wall(m, c, b), 3)]:
        bay = f.width / n
        for z, h, p, mat in [
            (0, 0.54, 0.076, "stone"),
            (3.43, 0.14, 0.185, "cream"),
            (3.59, 0.16, 0.26, "sand"),
            (9.78, 0.2, 0.192, "sand"),
            (10.56, 0.14, 0.183, "cream"),
            (10.72, 0.18, 0.281, "stone"),
        ]:
            f.box(f.width / 2, z, f.width, h, mat, p, p + 0.01)
        for i in range(n + 1):
            x = 0.23 + (f.width - 0.46) * i / n
            f.box(x, 0.02, 0.45, 10.52, "sand", 0.159, 0.18)
            for z in [0.38, 3.77, 9.57, 10.37]:
                f.box(x, z, 0.56, 0.175, "cream", 0.245, 0.258)
        for i in range(n):
            x = bay * (i + 0.5)
            if f is front and i in [0, 4, 8]:
                f.entry(x, "2559", label=i == 4)
                for s in [-1, 1]:
                    f.window(x + s * 1.64, 0.6, 0.82, 2.56, 1, "iron", 0.81)
            else:
                f.window(x, 0.62, bay - 0.94, 2.57, 4, "iron", 0.8)
            if i % 3 != 1:
                f.awning(x, 2.93, bay - 0.78, "wine")
            for z in [4.33, 7.42]:
                f.window(x, z, 2.9, 1.96, 3, "oak", 0.61)
                f.box(x, z + 1.99, 3.38, 0.16, "cream", 0.148, 0.16)
                f.box(x, z - 0.195, 3.35, 0.18, "sand", 0.209, 0.22)
            f.box(x, 6.71, 3.48, 0.35, "terra", 0.035, 0.052)
            for j in range(7):
                f.box(x + (j - 3) * 0.464, 6.755, 0.22, 0.26, "sand", 0.055, 0.07)
            f.box(x, 10.1, 3.84, 0.25, "terra", 0.042, 0.062)
    # Narrow transverse roof strips visible in the DenverInfill aerial.
    for i in range(1, 9):
        front.box(i * front.width / 9, 10.98, 0.155, 0.162, "flash", -0.24, 14.46, "roof")
    secondary(Wall(m, b, a), 12, [4.31, 7.43])
    m.vents(-119, -22, 10.91, 3)


def annex(m):
    ring = SITES["1636"]["outline"]
    m.mass("1636", ring, 6.63, "pine")
    f = Wall(m, ring[-2], ring[-3])
    f.entry(2.36, "1636", 2)
    f.box(2.37, 3.33, 4.96, 0.225, "cedar", 1.37, 1.48)
    f.window(2.36, 3.82, 4, 2.25, 4, "iron", 0.78)
    for x in [0.17, 4.55]:
        f.box(x, 0, 0.29, 6.55, "cedar", 0.29, 0.316)
    f = Wall(m, ring[-4], ring[-5])
    for i in range(16):
        f.box(0.16 + i * 0.22, 0.05, 0.103, 6.55, "cedar" if i % 4 else "oak", 0.24, 0.28)
    side = Wall(m, ring[-1], ring[-2])
    for i in range(2):
        x = (i + 0.5) * side.width / 2
        side.window(x, 0.62, 2.83, 2.35, 3)
        side.window(x, 3.83, 2.83, 2.24, 3)
        side.box(x, 3.37, 3.79, 0.163, "cedar", 0.37, 0.39)
    secondary(Wall(m, ring[4], ring[3]), 1, [0.96, 4.15])
    m.vents(-84, -20, 6.63, 1)


def crossing(m):
    ring = SITES["2560"]["outline"]
    m.mass("2560", ring, 11.19, "red")

    # Four projecting bays, three recessed groups, and the civic-scale centre portal.
    def wall(i):
        return Wall(m, ring[i], ring[i - 1])

    start = next(i for i, p in enumerate(ring) if p[0] == -62.9 and p[1] > -14)
    front = [wall(i + 1) for i in range(start, len(ring) - 1) if ring[i + 1][0] - ring[i][0] > 4]
    for i, f in enumerate(front):
        mid = f.width / 2
        f.box(mid, 10.8, f.width, 0.32, "sand", 0.29, 0.32)
        f.box(mid, 10.59, f.width, 0.13, "cream", 0.21, 0.24)
        if i == 3:
            f.entry(mid, "2560", 3)
            f.arch(mid, 2.61, 1.23, 0.285)
            for s in [-1, 1]:
                f.box(mid + s * 1.365, 0.025, 0.29, 2.59, "stone", 0.281, 0.303)
                f.box(mid + s * 1.40, 2.42, 0.48, 0.23, "sand", 0.334, 0.36)
                f.window(mid + s * 3.08, 1.24, 1.9, 1.81, 2, "cream")
            f.box(mid, 4.13, 6.27, 6.43, "sand", 0.18, 0.19)
            for z in [4.62, 7.86]:
                f.window(mid, z, 4.18, 2.04, 4, "cream", 0.64, 0.19)
                f.balcony(mid, z - 0.21, 4.36, 0.77)
        elif i % 2:
            for j in range(2):
                x = f.width * (j + 0.5) / 2
                for z in [1.17, 4.56, 7.8]:
                    f.window(x, z, 2.79, 2.07, 3, "cream", 0.63)
                    f.box(x, z + 2.1, 3.09, 0.155, "sand", 0.14, 0.163)
                f.balcony(x, 4.28, 3.39)
                f.balcony(x, 7.53, 3.39)
        else:
            f.box(mid, 0.02, f.width - 0.21, 0.73, "stone", 0.124, 0.163)
            for z in [1.18, 4.56, 7.81]:
                f.window(mid, z, 2.68, 1.91, 3, "cream")
                for s in [-1, 1]:
                    f.box(mid + s * 1.62, z - 0.22, 0.37, 2.4, "terra", 0.19, 0.205)
                f.box(mid, z + 1.94, 3.79, 0.21, "sand", 0.222, 0.245)
            f.box(mid, 10.96, f.width + 0.2, 0.645, "sand", 0.312, 0.695)
            f.box(mid, 11.61, f.width + 0.33, 0.11, "cream", 0.392, 0.836)
    for j in range(1, start):
        f = wall(j)
        if f.width > 4.0:
            secondary(f, max(1, int(f.width / 3.6)), [1.25, 4.56, 7.82])
    secondary(Wall(m, ring[0], ring[-1]), 1, [1.25, 4.56, 7.82])
    m.vents(-51, -24, 11.19, 3)
    m.vents(-27, -24, 11.19, 3)


def candidate():
    model = Geometry()
    for build in (wedge, rise, exchange, annex, crossing):
        build(model)
    return model
