"""Illustrative tree forms for the historic Commons inventory. Units are metres."""
from math import cos, sin, tau, pi
from mathutils import Vector as V
from random import Random

# Design reference height at diameter midpoint 15 inches, maximum, crown radius / height,
# branch base / height, bark, and leaf colors from shaded to sunlit.
FORM = {
    "ponderosa": (13.5, 21, .205, .31, "a45b33", "1d4639 2a5945 3e7652 628f5c"),
    "pinyon": (7, 10, .385, .12, "755134", "233e35 325943 437157 688b62"),
    "fir": (12, 22, .226, .11, "704b37", "244741 315f54 568276 7f9c83"),
    "spruce": (11, 20, .248, .10, "5f4938", "285056 41686c 648e90 94b5b1"),
    "oak": (10.8, 18, .405, .26, "64503e", "405b2c 557334 738f40 98a846"),
    "gambel": (7.4, 9, .448, .17, "76523c", "5a622e 7d8634 9b9d38 adb549"),
    "cottonwood": (14, 24, .316, .27, "786552", "3c683d 52834a 76a758 9bbf68"),
    "narrowleaf": (14, 24, .199, .24, "81705e", "416748 5a8658 7baa62 98bd77"),
    "locust": (11.5, 17, .399, .37, "654536", "76892e 94ab36 b9be41 d9ce61"),
    "willow": (12, 18, .386, .29, "594331", "537743 779644 95af51 b5c65f"),
    "understory": (6.1, 7, .395, .21, "814e3a", "65402f 98543b ac7145 c29164"),
    "broadleaf": (10, 17, .344, .26, "76604b", "446331 67813e 8f9f49 bbb956"),
}


def form(name):
    special = {"Pine, Ponderosa": "ponderosa", "Pine, Pinyon": "pinyon",
               "Pine, Austrian": "fir", "Fir, White": "fir", "Spruce, Blue": "spruce",
               "Oak, Gambel": "gambel", "Cottonwood, Narrowleaf": "narrowleaf",
               "Honey Locust": "locust", "Willow, Black": "willow",
               "Chokecherry": "understory", "Crabapple, Flowering": "understory"}
    if name in special:
        return special[name]
    if name.startswith("Cottonwood"):
        return "cottonwood"
    return "oak" if name.startswith("Oak, ") else "broadleaf"


# First pass showed low, path-facing lobes at these three overhanging sites.
# A smooth vertical adjustment holds the base and the highest vertex fixed.
LIFT = {"11692": .8, "12134": .4, "12140": .6}


def offset(angle, reach, lift=0):
    return V((cos(angle)*reach, sin(angle)*reach, lift))


class Tree:
    def __init__(self, record, stems, adjust=True):
        self.kind = form(record["species"])
        height, limit, ratio, base, bark, leaves = FORM[self.kind]
        self.colors = [bark, *leaves.split()]
        self.rng = Random(int(record["id"]))
        self.rand = self.rng.uniform
        low, high = map(int, record["diameter"].split(" to "))
        # Use an illustrative equal-area split for multi-stem sites.
        self.stems = stems
        self.radius = (low + high) * .0254 / (4 * stems**.5)
        self.h = min(limit, height * ((low + high) / 30) ** .49 * self.rand(.915, 1.075))
        self.r = self.h * ratio * self.rand(.89, 1.11)
        self.base = base * self.h
        self.xyz, self.tris, self.tones = [], [], []
        self.phase = self.rand(0, tau)
        if self.kind in ("ponderosa", "fir", "spruce"):
            for i in range(stems):
                start = len(self.xyz)
                self.conifer()
                if stems > 1:
                    for p in self.xyz[start:]:
                        p.x *= .79
                        p.y *= .79
                        p.z *= 1 - .13*i
                        p += offset(self.phase + tau*i/stems, self.radius*1.4 + p.z*.087)
        else:
            self.deciduous()
        lift = LIFT.get(record["id"], 0) if adjust else 0
        if lift:
            height = max(p.z for p in self.xyz)
            if lift*pi >= height:
                raise ValueError("Non-monotone lift")
            for p in self.xyz:
                p.z += lift*sin(pi*p.z/height)

    def tri(self, a, b, c, color):
        self.tris.append((a, b, c))
        self.tones.append(color)

    def limb(self, a, b, lower, upper, sides=4):
        # A closed, tapered stem. Overlaps at branch forks are intentional.
        axis = (b-a).normalized()
        right = axis.orthogonal().normalized()
        normal = axis.cross(right)
        start = len(self.xyz)
        for pos, radius in ((a, lower), (b, upper)):
            for i in range(sides):
                t = i * tau / sides
                p = pos + radius * (cos(t)*right + sin(t)*normal)
                if pos.z == 0:
                    p.z = 0
                self.xyz.append(p)
        for i in range(sides):
            p, q = start + i, start + (i+1) % sides
            self.tri(p, q, q+sides, 0)
            self.tri(p, q+sides, p+sides, 0)
        for i in range(1, sides-1):
            self.tri(start, start+i+1, start+i, 0)
            self.tri(start+sides, start+sides+i, start+sides+i+1, 0)

    def lobe(self, center, azimuth, length, width, height, tint, tilt=0, n=6):
        # Staggered rings keep individual sprays irregular and allow upswept tips.
        start = len(self.xyz)
        self.xyz.append(center - V((0, 0, height)))
        for level in (-1, 1):
            for i in range(n):
                angle = tau * (i + level*.19) / n
                radial = self.rand(.73, 1.09)
                x = cos(angle)*length*radial
                y = sin(angle)*width*radial
                z = height*(level*.41 + self.rand(-.17, .17)) + tilt*x
                self.xyz.append(center + offset(azimuth, x, z) + offset(azimuth + tau/4, y))
        self.xyz.append(center + V((0, 0, height*self.rand(.89, 1.14))))
        for i in range(n):
            p, q = start+1+i, start+1+(i+1) % n
            self.tri(start, q, p, max(1, tint-1))
            self.tri(p, q, p+n, tint)
            self.tri(q, q+n, p+n, tint)
            self.tri(p+n, q+n, start+2*n+1, min(4, tint + (i % 3 == 0)))

    def conifer(self):
        h, r, d = self.h, self.r, self.radius
        pine = self.kind == "ponderosa"
        tip = offset(self.phase, h*.029, h*.923)
        knee = offset(self.phase-.43, h*.009, h*.39)
        self.limb(V((0, 0, 0)), knee, d*1.18, d*.72, 8)
        self.limb(knee*.985, tip, d*.75, d*.13, 6)
        tiers = 6 if pine else 7
        for level in range(tiers):
            t = level / tiers
            z = self.base + t*(h*.92-self.base)
            start = knee * (z/knee.z) if z < knee.z else knee.lerp(tip, (z-knee.z)/(tip.z-knee.z))
            radius = r * (1-t*.78) * (1.07 if pine else 1.16)
            count = (5 if pine else 6) - int(level == tiers-1)
            for j in range(count):
                angle = self.phase + level*2.4 + j*tau/count + self.rand(-.22, .22)
                arm = radius * self.rand(.65, 1.03)
                rise = self.rand(-.01, .06)*h if pine else -arm*.14
                end = start + offset(angle, arm*.75, rise)
                self.limb(start, end, d*(.28-.12*t), d*.071, 3)
                tone = self.rng.choice((1, 2, 2, 3) if level < 2 else (2, 2, 3, 3, 4))
                self.lobe(end, angle, arm*.51, radius*.335, h*.055, tone, .28 if pine else -.11, 5)
                if level < tiers-1:
                    self.lobe(start.lerp(end, .42) + offset(angle+.9, arm*.12, h*.023),
                              angle-.27, arm*.39, radius*.31, h*.054, max(1, tone-1), .19, 5)
        self.lobe(tip, self.phase, r*.27, r*.28, h*.088, 3)

    def deciduous(self):
        h, r, d = self.h, self.r, self.radius
        airy = self.kind == "locust"
        column = self.kind in ("cottonwood", "narrowleaf")
        oak = self.kind in ("oak", "gambel")
        low = self.kind in ("gambel", "understory", "pinyon")
        trunks = []
        multi = self.stems > 1
        for i in range(self.stems):
            axis = self.phase + tau*i/self.stems
            # Registered origin stays fixed. Stem spread and azimuth are a design.
            root = offset(axis, d*.47*self.stems if multi else 0)
            trunk = offset(axis, r*.22 if multi else d*.65, self.base)
            leader = trunk + offset(axis+.36, r*(.18 if multi else .12), h*.66-self.base)
            self.limb(root, trunk, d*1.19, d*.88, 8)
            self.limb(trunk.lerp(root, .02), leader, d*.91, d*.26, 7)
            trunks.append((axis, trunk, leader))
        count = max(self.stems, 8 if airy else 10 if oak else 9)
        for j in range(count):
            axis, trunk, leader = trunks[j % self.stems]
            t = j/(count-1)
            angle = (axis if multi else self.phase + 2.4*j) + self.rand(-.22, .22)
            fork = trunk.lerp(leader, t*.92)
            reach = r * self.rand(.64, .93) * (1-.49*t*t) * (.79 if multi else 1)
            lift = h*(.48 + .35*t) - fork.z
            elbow = fork + offset(angle+self.rand(-.47, .47), reach*.47,
                                  lift*(.27 if oak else .56))
            self.limb(fork, elbow, d*(.51-.24*t), d*.23, 5)
            for sign in (-1, 1):
                a = angle + sign*self.rand(.32, .86)
                tip = elbow + offset(a, reach*self.rand(.39, .67), lift*self.rand(.39, .82))
                self.limb(elbow, tip, d*.237, d*.073)
                w = r*(.26 if airy else .34 if column else .38)*self.rand(.81, 1.14)
                depth = h*(.089 if airy else .17 if column else .137)
                if self.kind == "willow":
                    depth *= 1.66
                tone = self.rng.choice((1, 2, 2, 3) if t < .4 else (2, 3, 3, 4))
                self.lobe(tip, a, w*1.08, w*.93, depth, tone, .1)
                side = tip + offset(a+sign*1.05, w*.69, depth*self.rand(-.52, .42))
                self.lobe(side, a, w*.68, w*.72, depth*.78, tone, -.06, 5)
            if not airy:
                self.lobe(elbow + offset(angle, r*.135, h*.065), angle,
                          r*.33, r*.27, h*(.114 if low else .139), 2)
        for i, (axis, trunk, leader) in enumerate(trunks):
            top = leader + offset(axis-.46, r*.18, h*(.16 if not i else self.rand(.01, .135)))
            self.limb(leader, top, d*.29, d*.09)
            self.lobe(top, axis, r*.43, r*.39, h*.14, 3, n=7)
