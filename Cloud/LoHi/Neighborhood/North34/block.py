"""Select the north frontage and build closed, district-aligned architectural shells."""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGIN = (-370, -457)
GROUND_FT = 5300
FOOT = 0.3048
# Design choices in west-to-east order. Heights always come from the outlines.
STYLES = {
    51673: (1, "Clay"), 51674: (2, "Cream"), 51895: (2, "Olive"),
    51691: (3, "Brick"), 51684: (2, "Sand"), 51903: (3, "Clay"),
    51877: (3, "Ink"), 51639: (2, "Cream"), 51977: (5, "Sand"),
}
COLORS = {
    "Clay": "b5654b", "Cream": "f2dfc0", "Olive": "818e77", "Brick": "944736",
    "Sand": "dcab75", "Ink": "495864", "Coping": "eee2c9", "Stone": "baaa92",
    "Metal": "36494b", "Roof": "687579", "Slate": "435663", "Tin": "918b80", "Glass": "3b6070", "Glint": "6594a2",
    "Door": "8b492b", "Bronze": "d9a365",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def select(previous):
    """Reject duplicates before taking the nine full outlines in the frontage band."""
    records = json.loads((HERE / "outlines.json").read_text())["records"]
    old = json.loads(Path(previous).read_text())["outlines"]["records"]
    old_ids = {r["BUILDING_I"] for r in old}
    current = {r["BUILDING_I"]: r for r in records}
    require(len(old_ids) == len(old) and len(current) == len(records), "Duplicate source ID")
    require(old_ids == {50629, 50689, 50691} and old_ids <= current.keys(), "Review West34 IDs")
    for row in old:
        require(row == current[row["BUILDING_I"]], "Review changed West34 source")
    streets = json.loads((HERE / "context.json").read_text())["streets"]
    line = next(r["geom"][1] for r in streets if r["props"]["OBJECTID"] == 352339)
    (west, wy), (east, ey) = sorted(line)
    chosen = []
    for key, record in current.items():
        if key in old_ids:
            continue
        points = record["rings"][0]
        # Include whole structures touching the strip 8–22 m north of the centerline.
        offset = [wy + (ey - wy) * (x - west) / (east - west) - y for x, y in points]
        if not (8 <= min(offset) <= 22 and all(west < x < east for x, y in points)):
            continue
        require(len(record["rings"]) == 1 and points[0] == points[-1], "Check source topology")
        require(record["BLDG_HEIGH"] > 0, "Missing height")
        chosen.append(record)
    chosen.sort(key=lambda r: min(x for x, y in r["rings"][0]))
    require([r["BUILDING_I"] for r in chosen] == list(STYLES), "Review changed frontage IDs")
    return chosen, sorted(old_ids)


def local(record):
    ring = record["rings"][0][:-1]
    return [(round(x - ORIGIN[0], 3), round(ORIGIN[1] - y, 3)) for x, y in reversed(ring)]


def caps(poly):
    """Ear-clip a counterclockwise simple ring without simplifying the short edges."""
    def turn(a, b, c):
        x, y = poly[a]
        u, v = poly[b]
        p, q = poly[c]
        return (u - x) * (q - y) - (v - y) * (p - x)

    todo = list(range(len(poly)))
    while len(todo) > 3:
        candidates = []
        for i, b in enumerate(todo):
            a, c = todo[i - 1], todo[(i + 1) % len(todo)]
            if turn(a, b, c) <= 1e-8:
                continue
            if any(min(turn(a, b, s), turn(b, c, s), turn(c, a, s)) >= -1e-9
                   for s in todo if s not in (a, b, c)):
                continue
            candidates.append((turn(a, b, c), a, b, c))
        require(candidates, "Check ring orientation and intersections")
        _, a, b, c = max(candidates)
        yield a, b, c
        todo.remove(b)
    require(turn(*todo) > 1e-8, "Collapsed final ear")
    yield tuple(todo)


class Shell:
    def __init__(self, row):
        self.vertices, self.faces, self.palette = [], [], []
        self.lookup = {}
        self.key = row["BUILDING_I"]
        self.stories, self.wall = STYLES[self.key]
        self.z = (row["GROUND_ELE"] - GROUND_FT) * FOOT
        self.h = row["BLDG_HEIGH"] * FOOT
        ring = local(row)
        roof = {51673: "Tin", 51895: "Slate", 51684: "Tin", 51877: "Slate", 51977: "Slate"}.get(self.key, "Roof")
        for tri in caps(ring):
            self.face([(*ring[i], self.h) for i in tri], roof)
            self.face([(*ring[i], 0) for i in reversed(tri)], "Stone")
        edges = list(zip(ring, ring[1:] + ring[:1]))
        # Conceptual street door on the longest exposed southern edge near the front.
        front = min((min(a[1], b[1]) for a, b in edges))
        entry = max((math.dist(a, b), i) for i, (a, b) in enumerate(edges)
                    if a[0] < b[0] and max(a[1], b[1]) <= front + 2.1)[1]
        for i, (a, b) in enumerate(edges):
            self.facade(a, b, i == entry)

    def face(self, points, color):
        ids = []
        for x, y, z in points:
            p = tuple(round(coord, 7) for coord in (x, y, self.z + z))
            if p not in self.lookup:
                self.lookup[p] = len(self.vertices)
                self.vertices.append(p)
            ids.append(self.lookup[p])
        require(len(set(ids)) == len(ids), "Zero-length edge")
        self.faces.append(tuple(ids))
        self.palette.append(color)

    def facade(self, a, b, entry):
        length = math.dist(a, b)
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

        def point(u, z, depth=0):
            return (a[0] + dx * u - dy * depth, a[1] + dy * u + dx * depth, z)

        def quad(left, right, low, high, depth=0):
            return [point(left, low, depth), point(right, low, depth),
                    point(right, high, depth), point(left, high, depth)]

        def surround(outer, inner, color):
            for i in range(4):
                j = (i + 1) % 4
                self.face([outer[i], outer[j], inner[j], inner[i]], color)

        # Fan the horizontal strips so the cap and side edges stay welded.
        def strip(low, high, divisions, below, color):
            if below:
                self.face([point(0, low), point(length, low), point(length, high)], color)
                for left, right in divisions:
                    self.face([point(0, low), point(right, high), point(left, high)], color)
            else:
                self.face([point(length, low), point(length, high), point(0, high)], color)
                for left, right in divisions:
                    self.face([point(0, high), point(left, low), point(right, low)], color)

        self.face(quad(0, length, 0, .14), "Stone")
        pitch = (self.h - .38) / self.stories
        for floor in range(self.stories):
            base = .14 + floor * pitch
            top = base + pitch
            wall = self.wall if floor == 0 or self.key != 51977 else "Cream"
            count = max(1, int(length / (2.2 if abs(dx) > .8 else 3.0)))
            divisions = [(i * length / count, (i + 1) * length / count) for i in range(count)]
            strip(base, base + .05, divisions, True, wall)
            strip(top - .17, top - .10, divisions, False, wall)
            self.face(quad(0, length, top - .10, top), "Coping" if floor == 0 else "Metal")
            for j, (left, right) in enumerate(divisions):
                panel = quad(left, right, base + .05, top - .17)
                if length < 1.95:
                    self.face(panel, wall)
                    continue
                door = entry and floor == 0 and j == count // 2
                mid = (left + right) / 2
                half = .59 if door else min(.87, (right - left) * .3)
                sill = base + (.09 if door else .72)
                head = top - .43
                rim = quad(mid - half, mid + half, sill, head)
                surround(panel, rim, wall)
                jamb = quad(mid - half, mid + half, sill, head, .13)
                surround(rim, jamb, "Stone")
                inset = quad(mid - half + .09, mid + half - .09, sill + .09, head - .09, .13)
                surround(jamb, inset, "Metal" if not door else "Bronze")
                pane = quad(mid - half + .13, mid + half - .13, sill + .13, head - .13, .16)
                surround(inset, pane, "Coping" if self.wall != "Cream" else "Metal")
                self.face(pane, "Door" if door else ("Glass" if (floor + j) % 4 else "Glint"))
        self.face(quad(0, length, self.h - .24, self.h - .08), "Metal")
        self.face(quad(0, length, self.h - .08, self.h), "Coping")
