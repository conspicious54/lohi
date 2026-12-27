"""Public-facing queue, guardrail, tables and parasols on a bounded study slab."""

from itertools import pairwise
from math import ceil, radians, tau

from mathutils import Vector

# isort: split
from kit import Shape, Z, frame, lettering, radial

PAD = [(-4.9, -5.46), (1.03, -5.46), (5.48, -1.01), (5.48, 2.62), (-0.95, 9.05), (-4.9, 9.05)]


def floor(collection, m):
    s = Shape("38776 pavement")
    s.slab(m.grey, PAD, -0.084, -0.004)

    def clip(poly, axis, sign, edge):
        pts = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = sign * (p[axis] - edge), sign * (q[axis] - edge)
            if a > 0:
                pts.append(p)
            if (a > 0) != (b > 0):
                pts.append(tuple(x + (y - x) * a / (a - b) for x, y in zip(p, q)))
        return pts

    # Clip the concrete panel edges at the property frontage.
    for i in range(-5, 5):
        for j in range(-5, 8):
            tile = PAD
            for axis, c in enumerate((i, j)):
                tile = clip(tile, axis, 1, c * 1.22 + 0.005)
                tile = clip(tile, axis, -1, (c + 1) * 1.22 - 0.005)
            if len(tile) > 2:
                s.slab(m.walk[(i * 13 + j * j + i * j) % 5], tile, -0.004, 0)
    s.finish(collection)


def guardrail(s, m, p, q):
    p, q = Vector((*p, 0)), Vector((*q, 0))
    length = (q - p).length
    d = (q - p).normalized()
    edge = d.cross(Z) * 0.07
    s.slab(m.grey, [p + edge, q + edge, q - edge, p - edge], 0, 0.136)
    for h, r in [(0.197, 0.018), (1.017, 0.026), (0.927, 0.013)]:
        s.rod(m.rail, p + Z * h, q + Z * h, r, 8)
    bays = ceil(length / 1.7)
    count = ceil(length / bays / 0.113) * bays
    for i in range(count + 1):
        v = p + (q - p) * i / count
        if i % (count // bays) == 0:
            s.rod(m.rail, v + Z * 0.128, v + Z * 1.055, 0.031)
            s.rod(m.rail, v + Z * 1.049, v + Z * 1.073, 0.045, 10, 0.022)
            s.rod(m.zinc, v + Z * 0.137, v + Z * 0.165, 0.054)
        else:
            s.rod(m.rail, v + Z * 0.192, v + Z * 1.018, 0.009, 6)


def queue(collection, m):
    s = Shape("38776 queue hardware")
    guardrail(s, m, (-0.95, 8.83), (2.96, 4.92))
    guardrail(s, m, (5.02, 2.86), (5.316, 2.564))
    guardrail(s, m, (5.316, 2.54), (5.316, -0.966))
    guardrail(s, m, (5.294, -0.993), (1.01, -5.277))
    # Keep the centre open. Short chains separate waiting space and furniture.
    for line in [
        [(2.19, 4.97), (1.59, 4.34), (1.525, 3.956)],
        [(4.952, 2.254), (4.285, 1.995), (3.814, 1.802)],
    ]:
        for x, y in line:
            s.rod(m.rail, (x, y, 0), (x, y, 0.026), 0.13, 12)
            s.rod(m.rail, (x, y, 0.025), (x, y, 0.913), 0.025, 10)
            s.rod(m.rail, (x, y, 0.892), (x, y, 0.972), 0.053, 10, 0.041)
            s.rod(m.gold, (x, y, 0.97), (x, y, 0.982), 0.042, 10, 0.038)
        for a, b in pairwise(line):
            prev = None
            for k in range(17):
                t = k / 16
                p = Vector((*a, 0.873)).lerp(Vector((*b, 0.873)), t) - Z * (0.48 * t * (1 - t))
                if prev is not None:
                    s.rod(m.rail, prev, p, 0.012 if k % 2 else 0.017, 6)
                prev = p
    # Removable easel. Inscription is illustrative, no prices or live menu.
    f = frame(radians(42), (4.597, 1.361, 0))
    s.box(m.counter, f, 0, 0, 0.615, 0.69, 0.063, 0.995)
    s.box(m.slate, f, 0, 0.034, 0.615, 0.628, 0.018, 0.92)
    for x in (-0.276, 0.276):
        s.rod(m.counter, f(x, 0, 0), f(x, 0, 1.132), 0.034)
        s.rod(m.counter, f(x, -0.42, 0), f(x, 0, 1.066), 0.029)
    for words, width, z in [
        ("SCOOPS", 0.495, 0.942),
        ("CONES", 0.429, 0.776),
        ("SHAKES", 0.479, 0.612),
    ]:
        lettering(s, m.cream, m.font, words, width, 0.08, lambda x, y, z=z: f(x, 0.049, z + y))
    s.box(m.gold, f, 0, 0.051, 0.491, 0.448, 0.008, 0.012)
    for x, c in zip((-0.163, 0, 0.163), (m.pink, m.mint, m.gold)):
        s.rod(c, f(x, 0.043, 0.366), f(x, 0.053, 0.366), 0.051, 16)
        s.face(m.cream, f(x - 0.047, 0.057, 0.322), f(x, 0.057, 0.213), f(x + 0.047, 0.057, 0.322))
    s.finish(collection)


def parasol(s, m, x, y, opened):
    centre = Vector((x, y, 0))

    def at(z):
        return centre + Z * z

    s.rod(m.rail, at(0), at(0.067), 0.257, 16)
    s.rod(m.rail, at(0.065), at(0.66), 0.071, 12)
    s.rod(m.glint, at(0.643), at(0.706), 0.16, 24)
    s.rod(m.rail, at(0.702), at(0.766), 0.483, 36)
    s.rod(m.glint, at(0.759), at(0.773), 0.489, 36)
    s.rod(m.cream, at(0.772), at(0.786), 0.473, 36)
    s.rod(m.rail, at(0.78), at(2.981), 0.029, 12)
    s.rod(m.gold, at(2.947), at(3.032), 0.044, 12, 0.036)
    for i in range(8):
        mat = m.orange if i % 2 else m.sienna
        a, b = tau * i / 8, tau * (i + 1) / 8
        if opened:
            p, q = at(2.336) + radial(a) * 1.325, at(2.336) + radial(b) * 1.325
            s.face(mat, at(2.98), p, q)
            s.face(mat, p, p - Z * 0.079, q - Z * 0.079, q)
            s.rod(m.counter, at(2.003), at(2.601) + radial(a) * 0.699, 0.014, 6)
            s.rod(m.counter, at(2.947), p - Z * 0.018, 0.016, 6)
        else:
            p, q = at(1.489) + radial(a) * 0.337, at(1.489) + radial(b) * 0.337
            mid = at(1.398) + radial((a + b) / 2) * 0.198
            s.face(mat, at(2.981), p, mid)
            s.face(mat, at(2.981), mid, q)
    for i in range(3):
        u = centre + radial(tau * i / 3 + 0.34) * 0.789
        s.rod(m.rail, u, u + Z * 0.028, 0.169, 12)
        s.rod(m.rail, u, u + Z * 0.465, 0.044, 10)
        s.rod(m.glint, u + Z * 0.441, u + Z * 0.479, 0.174, 18)
        s.rod(m.red, u + Z * 0.477, u + Z * 0.528, 0.179, 18, 0.163)


def tables(collection, m):
    s = Shape("38776 patio")
    parasol(s, m, -1.74, 6.856, True)
    parasol(s, m, -3.46, -3.736, False)
    parasol(s, m, 0.185, -4.306, False)
    # A strand of lights only spans the rear seating, clear of the drum.
    a, b = Vector((-4.582, -5.1, 3.78)), Vector((-4.582, 8.49, 3.78))
    for p in (a, b):
        s.rod(m.rail, (p.x, p.y, 0), p, 0.047, 10)
        s.rod(m.gold, p - Z * 0.02, p + Z * 0.06, 0.061, 10)
    prev = a
    for i in range(1, 29):
        t = i / 28
        p = a.lerp(b, t) - Z * (2.613 * t * (1 - t))
        s.rod(m.rail, prev, p, 0.012, 6)
        if i % 2:
            s.rod(m.rail, p, p - Z * 0.094, 0.021)
            s.rod(m.bulb, p - Z * 0.083, p - Z * 0.159, 0.023, 10, 0.049)
            s.rod(m.bulb, p - Z * 0.159, p - Z * 0.196, 0.049, 10, 0.026)
        prev = p
    s.finish(collection)


def make_court(collection, m):
    floor(collection, m)
    queue(collection, m)
    tables(collection, m)
