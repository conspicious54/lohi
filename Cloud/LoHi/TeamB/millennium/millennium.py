"""Denver Millennium Bridge study, metric. Run with Blender as shown in README.md."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

# Site coordinates are (Commons V - 625, Commons U, local height).
# +X towards downtown, +Y towards 17th St. Blender world is east, north, up.
ORIGIN = (0.402 + 625 / math.sqrt(2), -205.975 - 625 / math.sqrt(2), 0)
DECK = 25 * 0.3048
TIP = 200 * 0.3048
THICKNESS = 0.165
# Fits of the outer beams at each skewed abutment. See README for measured controls.
ENDS = {-1: ((-11.9, -11), (-21.6, 23.7)), 1: ((28.6, -5.2), (25.8, 18.8))}
LIFTS = {-1: (-16.7, -4.6), 1: (29, -0.5)}
STAIRS = {-1: (-18, 46), 1: (28, 43)}


def end(sign, y):
    (ax, ay), (bx, by) = ENDS[sign]
    return ax + (bx - ax) * (y - ay) / (by - ay)


def span(t):
    """A longitudinal girder interpolated across each end."""
    return [Vector(a).lerp(Vector(b), t) for a, b in ENDS.values()]


def at_station(t, station):
    # Cross girders run approximately parallel to the freight tracks.
    a, b = span(t)
    d = b - a
    return a + d * ((station - a.x - 0.32 * a.y) / (d.x + 0.32 * d.y))


def material(name, rgb, metal=0, alpha=1):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = m.diffuse_color
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = 0.33 if metal or alpha < 1 else 0.65
    bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    return m


class Mesh:
    """Batch closed solids by component without changing Blender selection."""
    def __init__(self, name):
        self.name = name
        self.posts = set()
        self.vertices, self.faces, self.slots, self.colors = [], [], [], []

    def solid(self, rings, color):
        n = len(rings[0])
        ids = []
        if color not in self.colors:
            self.colors.append(color)
        slot = self.colors.index(color)
        for ring in rings:
            i = len(self.vertices)
            self.vertices.extend(ring)
            ids.append(list(range(i, i + n)))
        self.faces.extend((ids[0][::-1], ids[-1]))
        for low, high in zip(ids, ids[1:]):
            for j in range(n):
                self.faces.append((low[j-1], low[j], high[j], high[j-1]))
        self.slots.extend([slot] * (len(self.faces) - len(self.slots)))

    def slab(self, corners, z, height, color):
        if sum(a[0]*b[1] - a[1]*b[0] for a, b in zip(corners, corners[1:] + corners[:1])) < 0:
            corners = corners[::-1]
        self.solid([[(x, y, h) for x, y in corners] for h in (z, z + height)], color)

    def box(self, x, y, z, length, width, height, color):
        dx, dy = length * 0.5, width * 0.5
        self.slab([(x-dx, y-dy), (x+dx, y-dy), (x+dx, y+dy), (x-dx, y+dy)], z, height, color)

    def tube(self, a, b, profile, color, n=10):
        """Solid of revolution. Profile is radius or [(fraction along axis, radius), ...]."""
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        ring = [u*math.cos(math.tau*i/n) + v*math.sin(math.tau*i/n) for i in range(n)]
        if isinstance(profile, (float, int)):
            profile = [(0, profile), (1, profile)]
        self.solid([[a.lerp(b, t) + r*d for d in ring] for t, r in profile], color)

    def finish(self):
        data = bpy.data.meshes.new(self.name)
        data.from_pydata(self.vertices, [], self.faces)
        for c in self.colors:
            data.materials.append(c)
        data.polygons.foreach_set("material_index", self.slots)
        if data.validate():
            raise ValueError(f"Invalid mesh in {self.name}")
        obj = bpy.data.objects.new(self.name, data)
        obj.rotation_euler.z = -math.pi / 4
        obj.location = ORIGIN
        bpy.context.scene.collection.objects.link(obj)


def rail(mesh, a, b, height=1.25, rows=4, skip_start=False):
    a, b = Vector(a), Vector(b)
    count = math.ceil((b-a).length / 2.7)
    for i in range(int(skip_start), count+1):
        p = a.lerp(b, i/count)
        key = tuple(round(c, 4) for c in p)
        if key in mesh.posts:
            continue
        mesh.posts.add(key)
        foot = p.copy()
        if a.z > b.z and 0 < i < count:
            foot.z -= 0.18
        mesh.tube(foot, p + Vector((0, 0, height)), 0.046, white, 8)
    for i in range(1, rows+1):
        offset = Vector((0, 0, height*i/rows))
        mesh.tube(a + offset, b + offset, 0.055 if i == rows else 0.019, white, 8)


def deck():
    carpet, structure, edges = Mesh("Carpet"), Mesh("Fan grillage"), Mesh("Parapets")
    a, b = span(0.09)
    c, d = span(0.91)
    carpet.slab([a, b, d, c], DECK-THICKNESS, THICKNESS, stone)
    carpet.finish()

    for t in (0, 1):
        p, q = span(t)
        structure.tube((*p, DECK-0.52), (*q, DECK-0.52), 0.36, white, 24)
        a, b = span(0.09 if t == 0 else 0.91)
        rail(edges, (*a, DECK), (*b, DECK))
        # Raised, raked screens over the main line.
        for i in range(9):
            p = a.lerp(b, 0.21 + i*0.055)
            q = a.lerp(b, 0.21 + (i+1)*0.055)
            offset = Vector((0, (2*t-1)*0.60, 2.65))
            edges.tube((*p, DECK), Vector((*q, DECK))+offset, 0.06, white)
            edges.tube((*q, DECK), Vector((*p, DECK))+offset, 0.06, white)
            for j in range(1, 5):
                edges.tube(Vector((*p, DECK))+offset*j/4,
                           Vector((*q, DECK))+offset*j/4, 0.033, white, 8)
    for i in range(7):
        t = 0.09 + i * 0.82/6
        a, b = span(t-0.007)
        c, d = span(t+0.007)
        structure.slab([a, b, d, c], DECK-0.82, 0.66, steel)
    for s in range(-11, 25, 3):
        p, q = at_station(0, s), at_station(1, s)
        structure.tube((*p, DECK-0.53), (*q, DECK-0.53), 0.20, white, 12)
    for idx, sign in enumerate((-1, 1)):
        # Split the end rails for elevator links and broad stairs.
        _, y = LIFTS[sign]
        for lo, hi in ((span(0.09)[idx].y, y-1.25), (y+1.25, 4),
                       (10, span(0.91)[idx].y)):
            rail(edges, (end(sign, lo), lo, DECK), (end(sign, hi), hi, DECK))
        bearing = (end(1, 7) - end(-1, 7) - 130*0.3048) / 2
        corners = [(end(sign, y)-sign*d, y) for y, d in
                   ((-2, 0), (17, 0), (17, bearing), (-2, bearing))]
        structure.slab(corners, 0, DECK-0.81, concrete)
    structure.finish()
    edges.finish()


def suspension():
    mast, front, rear = Mesh("Spar and socket"), Mesh("Twenty stays"), Mesh("Five backstays")
    pedestal = Vector((28.5, -4.5, 0.65))
    apex = Vector((36.5, -11.0, TIP))
    mast.box(28.5, -4.5, 0, 2.1, 1.9, 0.65, concrete)
    mast.tube((28.5, -5.25, 0.67), (28.5, -3.75, 0.67), 0.48, steel, 24)
    mast.tube(pedestal, apex, [(0, 0.50), (0.5, 1.05), (1, 0.225)], white, 40)

    def stay(group, bottom, top, radius):
        a, b = Vector(bottom), Vector(top)
        line = (b-a).normalized()
        group.tube(a, b, radius, steel)
        group.tube(a, a+line*1.9, [(0, 0.21), (0.24, 0.21), (0.34, 0.10),
                                  (0.43, 0.10), (0.50, 0.155), (0.95, 0.155),
                                  (1, 0.09)], white, 12)
        group.tube(b-line*1.45, b, [(0, 0.12), (0.8, 0.19), (1, 0.16)], white)

    arc = []
    for i in range(5):
        pin = pedestal.lerp(apex, 0.85 - 0.068*i)
        for side in (-1, 1):
            for pair in (-1, 1):
                xy = at_station(0.50 + 0.338*side, -8 + 6*i + 0.48*pair)
                stay(front, (*xy, DECK), pin + Vector((0, side*0.25, pair*0.25)), 0.0325)
                front.box(*xy, DECK, 0.60, 0.56, 0.13, white)
        angle = math.radians(-80 + i*12)
        x, y = 32 + 20*math.cos(angle), 12 + 20*math.sin(angle)
        arc.append((x, y))
        rear.box(x, y, 0, 1.65, 1.65, 1.08, stone)
        stay(rear, (x, y, 1), pin, 0.055)
    for a, b in zip(arc, arc[1:]):
        rear.slab([a, b, (b[0]-0.65, b[1]+0.85), (a[0]-0.65, a[1]+0.85)], 0, 0.88, concrete)
    for group in (mast, front, rear):
        group.finish()


def stairs(sign, label):
    steps, rails = Mesh(label + " steps"), Mesh(label + " balustrades")
    x, count = STAIRS[sign]
    top = [(end(sign, 4), 4), (x, 4), (x, 10), (end(sign, 10), 10)]
    steps.slab(top, DECK-0.32, 0.32, stone)
    for y in (4, 10):
        rail(rails, (end(sign, y), y, DECK), (x, y, DECK), skip_start=True)
    # Four descending runs with intermediate landings, guide trough and stringers.
    rise = DECK / count
    tread = (21 - 3*2) / count
    z = DECK
    for j in range(4):
        n = (j+1)*count//4 - j*count//4
        x2, z2 = x+sign*n*tread, max(0, z-n*rise)
        for i in range(n):
            center = x+sign*(i+0.5)*tread
            floor = max(0, z-(i+1)*rise)
            if floor < 0.01:
                steps.box(center, 7, -0.12, tread, 6, 0.12, stone)
            else:
                depth = min(floor, 0.40)
                steps.box(center, 7, floor-depth, tread, 6, depth, stone)
                steps.box(center+sign*(tread/2-0.025), 7, floor, 0.05, 6, 0.005, steel)
        for y in (4, 7, 10):
            rail(rails, (x, y, z), (x2, y, z2), 1.08, 2 if y == 7 else 4)
            end_x = x2 if j < 3 else x2 - sign*0.56*tread/rise
            steps.tube((x, y, z-0.38), (end_x, y, max(0.18, z2-0.38)), 0.17, steel)
        steps.solid([[(u, y, h+d) for y, d in ((4.22, -0.05), (4.39, -0.05),
                       (4.39, 0), (4.22, 0))][::sign] for u, h in ((x, z), (x2, z2))], steel)
        for y in (4.23, 4.38):
            steps.tube((x, y, z), (x2, y, z2+0.06), 0.055, steel)
        if j < 3:
            steps.box(x2+sign, 7, z2-0.4, 2, 6, 0.4, stone)
            for y in (4, 7, 10):
                if sign == 1 and j == 1 and y > 9:
                    continue  # Side stair at the downtown landing.
                rail(rails, (x2, y, z2), (x2+sign*2, y, z2), 1.08, 2 if y == 7 else 4)
            for y in (5, 9):
                steps.tube((x2+sign, y, 0), (x2+sign, y, z2-0.4), 0.20, steel)
        x, z = x2 + sign*2, z2
    if sign == 1:
        # A second way down towards the northeast plaza from the middle landing.
        center = 28 + 21*tread + 3
        y, z = 10, 22*rise
        for flight in range(2):
            for i in range(11):
                floor = z-(i+1)*rise
                steps.box(center, y+(i+0.5)*0.33, floor-0.35, 2, 0.33, 0.35, stone)
            for side in (-1, 1):
                edge = center+side*0.94
                rail(rails, (edge, y, z), (edge, y+3.63, z-11*rise), 1.08)
            y, z = y+3.63, z-11*rise
            if flight == 0:
                steps.box(center, y+0.66, z-0.4, 2, 1.32, 0.4, stone)
                steps.tube((center, y+0.66, 0), (center, y+0.66, z-0.4), 0.28, steel)
                for side in (-1, 1):
                    edge = center+side*0.94
                    rail(rails, (edge, y, z), (edge, y+1.32, z), 1.08)
                y += 1.32
    steps.finish()
    rails.finish()


def elevator(sign, label):
    mesh = Mesh(label + " lift and boardwalk")
    x, y = LIFTS[sign]
    cx, h = x + sign*1.85, DECK+4.5
    mesh.box(cx, y, 0, 3.7, 3.45, h, glass)
    mesh.box(cx, y, h, 4.15, 3.95, 0.28, steel)
    mesh.box(cx, y, h+0.28, 3.9, 3.7, 0.095, white)
    for i in range(5):
        mesh.box(cx, y, (h-0.14)*i/4, 3.85, 3.56, 0.14, steel)
    for i in range(4):
        for side in (-1, 1):
            mesh.box(cx-1.85+i*3.7/3, y+side*1.72, 0, 0.12, 0.15, h, steel)
            mesh.box(cx+side*1.85, y-1.72+i*3.44/3, 0, 0.15, 0.12, h, steel)
    for z, direction in ((0, sign), (DECK, -sign)):
        mesh.box(cx+direction*1.95, y, z, 0.15, 2.20, 2.8, white)
        for offset in (-0.47, 0.47):
            mesh.box(cx+direction*2.03, y+offset, z, 0.06, 0.92, 2.55, steel)
    for side in (-1, 1):
        edge = y + side*1.25
        rail(mesh, (end(sign, edge), edge, DECK), (x, edge, DECK), skip_start=True)
    for i in range(16):
        a, b = y-1.25+i*2.5/16, y-1.25+(i+1)*2.5/16
        mesh.slab([(end(sign, a), a), (x, a), (x, b), (end(sign, b), b)],
                  DECK-0.22, 0.22, wood if i%3 else cedar)
    mesh.finish()


def plaza():
    seats = Mesh("Piazza benches and planting beds")
    for x in (-10, -2, 6, 14):
        for y in (1.0, 12.25):
            seats.box(x, y, DECK, 4.2, 1.15, 0.78, concrete)
            seats.box(x, y, DECK+0.78, 3.92, 0.91, 0.06, soil)
            side = 1 if y < 7 else -1
            for dx in (-1.2, 1.2):
                seats.box(x+dx, y+side*0.83, DECK, 0.16, 0.54, 0.40, steel)
            for i in range(5):
                seats.box(x, y+side*(0.66+i*0.115), DECK+0.4, 3.55, 0.105, 0.06, wood)
    seats.finish()


def build():
    global white, steel, glass, stone, wood, cedar, concrete, soil
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    white = material("Porcelain white", (0.87, 0.91, 0.96), 0.22)
    steel = material("Blued steel", (0.12, 0.18, 0.23), 0.58)
    glass = material("Sky glass", (0.09, 0.42, 0.57), alpha=0.55)
    stone = material("Sealed deck", (0.59, 0.54, 0.46))
    concrete = material("Warm concrete", (0.40, 0.36, 0.31))
    wood = material("Slats", (0.39, 0.175, 0.055))
    cedar = material("Cedar", (0.32, 0.13, 0.046))
    soil = material("Soil", (0.09, 0.06, 0.034))
    deck()
    suspension()
    plaza()
    for sign, label in ((-1, "Park"), (1, "City")):
        elevator(sign, label)
        stairs(sign, label)

    # Frame the bridge on open despite the district origin being far away.
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.color_type = "MATERIAL"
            view.region_3d.view_location = Vector(ORIGIN) + Vector((8, 0, 26))
            view.region_3d.view_rotation = Vector((5, 1, 2)).to_track_quat("Z", "Y")
            view.region_3d.view_distance = 120


if __name__ == "__main__":
    output = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    blend, glb = output / "Millennium.blend", output / "Millennium.glb"
    if blend.exists() or glb.exists():
        raise FileExistsError("Use a fresh output directory")
    build()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", export_yup=True)
