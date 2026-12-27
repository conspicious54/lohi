"""Wynkoop elevation. Run headless in a fresh Blender process, see README."""
from math import atan2, cos, pi, radians, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

# Endpoints of the recessed center roof edge, in WGS84 longitude and latitude.
# Positive local X runs NE along Wynkoop, Y points into the station, Z is up.
SW = (-105.00004441, 39.75298298)
NE = (-104.99990893, 39.75308814)
FOOT = 0.3048


def east_north(lon, lat):
    return Vector(((lon + 105.0093008) * 111320 * cos(radians(39.76018)),
                   (lat - 39.76018) * 111320, 0))


MID = (east_north(*SW) + east_north(*NE)) * 0.5
AXIS = east_north(*NE) - east_north(*SW)


def material(name, rgb, metal=0.0, roughness=0.76):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    mat.diffuse_color = (*rgb, 1)
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = roughness
    if name == "Vermilion":
        shader.inputs["Emission Color"].default_value = mat.diffuse_color
        shader.inputs["Emission Strength"].default_value = 0.65
    return mat


class Part:
    """Collect solid primitives by architectural group. All offsets in metres."""

    def __init__(self, name):
        self.name = name
        self.vertices = []
        self.faces = []
        self.slots = {}
        self.indices = []

    def solid(self, mat, front, back):
        # Both convex contours wind CCW as seen from the front.
        n = len(front)
        start = len(self.vertices)
        a = tuple(range(start, start + n))
        b = tuple(range(start + n, start + 2 * n))
        self.vertices.extend(front)
        self.vertices.extend(back)
        self.faces.extend([a, b[::-1]])
        for i in range(n):
            self.faces.append((a[i], a[i-1], b[i-1], b[i]))
        self.indices.extend([self.slots.setdefault(mat, len(self.slots))] * (n + 2))

    def panel(self, mat, xz, y, depth):
        self.solid(mat, [(x, y, z) for x, z in xz],
                   [(x, y + depth, z) for x, z in xz])

    def box(self, mat, x, y, z, w, d, h):
        """Center and dimensions."""
        a, b = x - w/2, x + w/2
        c, e = z - h/2, z + h/2
        self.panel(mat, [(a, c), (b, c), (b, e), (a, e)], y - d/2, d)

    def beam(self, mat, a, b, width, depth=None):
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        reference = (0, 1, 0) if abs(axis.y) < 0.95 else (1, 0, 0)
        u = axis.cross(Vector(reference)).normalized()
        v = axis.cross(u) * ((depth or width)/2)
        u *= width/2
        corners = [-u-v, -u+v, u+v, u-v]
        self.solid(mat, [a+c for c in corners], [b+c for c in corners])

    def disk(self, mat, x, y, z, radius, depth, n=24):
        self.panel(mat, [(x + radius*cos(i*tau/n), z + radius*sin(i*tau/n))
                         for i in range(n)], y, depth)

    def arch(self, mat, x, y, z, inner, outer, depth, n=24, gap=0):
        for i in range(n):
            a, b = i*pi/n + gap, (i+1)*pi/n - gap
            self.panel(mat, [(x + r*cos(t), z + r*sin(t)) for t, r in
                             ((a, inner), (a, outer), (b, outer), (b, inner))],
                       y, depth)

    def finish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        for mat in self.slots:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.update()
        if mesh.validate():
            raise ValueError(f"Invalid mesh generated for {self.name}")
        obj = bpy.data.objects.new(self.name, mesh)
        obj.location = MID
        obj.rotation_euler.z = atan2(AXIS.y, AXIS.x)
        bpy.context.collection.objects.link(obj)


def cornice(p, x, y, z, length):
    for dz, depth, height, mat in [(-0.54, 0.35, 0.10, trim), (0, 0.78, 0.26, trim),
                                   (0.18, 1.0, 0.11, pale)]:
        p.box(mat, x, y - depth/2, z + dz, length, depth, height)
    n = int(length / 0.72)
    for i in range(n):
        p.box(pale, x + length*((i+0.5)/n - 0.5), y-0.28, z-0.31, 0.29, 0.58, 0.37)


def window(p, x, y, bottom, width, height, door=False, lintel=True):
    z = bottom + height/2
    p.box(frame, x, y-0.06, z, width, 0.13, height)
    p.box(glass, x, y-0.13, z, width-0.19, 0.055, height-0.23)
    p.box(frame, x, y-0.18, z, 0.085, 0.09, height)
    p.box(frame, x, y-0.18, z+height*0.18, width, 0.09, 0.09)
    if lintel:
        p.box(pale, x, y-0.19, bottom+height+0.22, width+0.54, 0.42, 0.44)
    if door:
        for s in (-1, 1):
            p.box(brass, x+s*0.24, y-0.23, z-0.60, 0.055, 0.12, 0.78)
    else:
        p.box(trim, x, y-0.18, bottom-0.08, width+0.44, 0.46, 0.16)


def lunette(p, x):
    radius, spring, bottom = 1.86, 13.55, 6.38
    arc = [(x + radius*cos(i*pi/32), spring + radius*sin(i*pi/32))
           for i in range(33)]
    p.panel(glass, [(x-radius, bottom), (x+radius, bottom)] + arc, -0.09, 0.11)
    for i in range(-2, 3):
        dx = i * 2*radius/5
        top = spring + sqrt(radius**2 - dx**2)
        p.box(bronze, x+dx, -0.17, (top+bottom)/2, 0.065, 0.16, top-bottom)
    for i in range(9):
        z = 7.0 + i*0.96
        w = sqrt(radius**2 - max(0, z-spring)**2)
        p.box(bronze, x, -0.14, z, 2*w, 0.13, 0.065)
    for y, r, w, mat in [(-0.22, radius, 0.12, bronze), (-0.48, 1.98, 0.48, trim),
                          (-0.62, 2.46, 0.20, pale)]:
        p.arch(mat, x, y, spring, r, r+w, -y+0.02, n=27, gap=0.002)
        for s in (-1, 1):
            p.box(mat, x+s*(r+w/2), y/2, (spring+bottom)/2, w, -y, spring-bottom)
    p.panel(pale, [(x-0.22, 15.63), (x+0.22, 15.63),
                   (x+0.42, 16.50), (x-0.42, 16.50)], -0.86, 0.90)
    p.disk(trim, x, -0.94, 16.08, 0.21, 0.12)
    window(p, x, 0, 1.26, 2.48, 3.11)


def hall():
    p = Part("Great Hall")
    p.box(stone, 0, 22.5, 10.60, 35.5, 45, 21.2)
    p.box(trim, 0, -0.20, 0.55, 17.9, 0.40, 1.1)
    for z in (16.69, 17.18, 18.88, 19.33):
        p.box(pale, 0, -0.21, z, 17.9, 0.42, 0.18)
    cornice(p, 0, 0, 20.28, 17.9)
    for x in (-5.45, 0, 5.45):
        lunette(p, x)
    for s in (-1, 1):
        x = 12.98 * s
        h = 78 * FOOT
        p.box(stone, x, 0.12, h/2, 8.1, 3.66, h)
        p.box(trim, x, -1.82, 0.64, 8.24, 0.25, 1.28)
        for side in (-1, 1):
            for i in range(21):
                p.box(pale, x+side*3.04, -1.78, 6.62+i*0.61, 1.83, 0.36, 0.575)
            p.box(trim, x+side*1.92, -1.90, 12.35, 0.25, 0.49, 8.82)
        p.box(frame, x, -1.82, 2.30, 3.74, 0.33, 4.60)
        window(p, x, -1.96, 0, 3.65, 4.60, door=True)
        for side in (-1, 1):
            p.box(trim, x+side*2.07, -2.12, 2.29, 0.48, 0.86, 4.58)
        p.box(pale, x, -2.16, 4.88, 4.91, 0.91, 0.63)
        p.box(bronze, x, -2.16, 0.33, 3.65, 0.22, 0.52)
        for z in (7.78, 16.80, 19.24, 22.91):
            p.box(trim, x, -1.89, z, 7.99, 0.64, 0.32)
        # Stylized carved cartouche and fluted drop between pilasters.
        for z, r in [(18.15, 1.04), (14.82, 1.30), (9.60, 0.43), (21.98, 0.82)]:
            p.disk(trim, x, -2.16, z, r, 0.47)
            p.disk(pale, x, -2.28, z, r*0.74, 0.15)
        for i in range(-2, 3):
            p.box(trim, x+i*0.22, -1.95, 11.85, 0.14, 0.48, 3.4)
        cornice(p, x, -1.71, 20.36, 8.4)
    p.finish()

    p = Part("Hall roof")
    z = 97 * FOOT
    # Truncated hip, built from the measured upper roof perimeter.
    p.solid(zinc, [(-13.36, 3.92, 21.17), (-13.36, 40.5, 21.17),
                   (13.36, 40.5, 21.17), (13.36, 3.92, 21.17)],
            [(-5.0, 11.95, z), (-5.0, 32.47, z),
             (5.0, 32.47, z), (5.0, 11.95, z)])
    for i in range(-13, 14):
        p.beam(frame, (i, 3.92, 21.17), (i*0.381, 11.87, z-0.084), 0.08)
    p.finish()


# Original single-line capitals on a 6 by 8 grid. Delimiters lift the pen.
GLYPHS = {
    "A": "00 38 60 | 12 52", "B": "00 08 48 67 65 44 04 | 44 63 61 40 00",
    "E": "68 08 00 60 | 04 54", "I": "18 58 | 38 30 | 10 50",
    "L": "08 00 60", "N": "00 08 60 68", "O": "10 01 07 18 58 67 61 50 10",
    "R": "00 08 58 67 65 54 04 | 34 60", "S": "68 18 07 05 14 54 63 61 50 00",
    "T": "08 68 | 38 30", "U": "08 01 10 50 61 68", "V": "08 30 68",
    "Y": "08 34 68 | 34 30",
}


def lettering(p, word, y, baseline, spacing, height, thickness, mat, curvature=0, center=0):
    for index, letter in enumerate(word):
        if letter == " ":
            continue
        x = center + spacing*(index - (len(word)-1)/2)
        angle = atan2(-2*curvature*x, 1)
        last = None
        for i, node in enumerate(GLYPHS[letter].split()):
            if node == "|":
                last = None
                continue
            u = (int(node[0])-3)*spacing/9
            v = int(node[1])*height/8
            point = (x + u*cos(angle) - v*sin(angle),
                     baseline - curvature*x*x + u*sin(angle) + v*cos(angle))
            if last is not None:
                # Stagger stroke depths slightly where joins overlap.
                a, b = Vector(last), Vector(point)
                pad = (b-a).normalized()*(thickness*0.35)
                a -= pad
                b += pad
                p.beam(mat, (a.x, y-i*0.002, a.y), (b.x, y-i*0.002, b.y),
                       thickness, thickness*1.20)
            last = point


def skyline():
    p = Part("Clock")
    z = 22.79
    for mat, y, radius, depth in [(pale, -0.68, 2.42, 1.3), (trim, -0.82, 2.14, 0.17),
                                  (frame, -0.95, 1.62, 0.15), (dial, -1.01, 1.48, 0.10)]:
        p.disk(mat, 0, y, z, radius, depth, 48)
    for i in range(12):
        a = i*tau/12
        p.beam(frame, (1.16*sin(a), -1.04, z+1.16*cos(a)),
               (1.46*sin(a), -1.04, z+1.46*cos(a)), 0.10)
    for a, length in ((-0.96, 0.90), (pi/3, 1.24)):
        p.beam(frame, (0, -1.10, z), (length*sin(a), -1.10, z+length*cos(a)), 0.13)
    p.disk(brass, 0, -1.22, z, 0.155, 0.24)
    p.finish()

    p = Part("Station sign")
    lettering(p, "UNION STATION", -0.04, 17.55, 0.96, 0.95, 0.085, frame)
    lettering(p, "TRAVEL", -1.41, 20.65, 1.15, 1.05, 0.17, neon, center=-4.91)
    lettering(p, "BY", -1.44, 20.56, 0.74, 0.63, 0.12, neon)
    lettering(p, "TRAIN", -1.41, 20.65, 1.31, 1.05, 0.17, neon, center=4.91)
    lettering(p, "UNION STATION", -2.87, 25.30, 1.42, 1.53, 0.25, neon, 0.031)
    p.box(frame, 0, -1.29, 20.73, 16.18, 0.18, 0.09)
    for s in (-1, 1):
        for x in (2.40, 7.66):
            p.beam(frame, (s*x, -1.29, 20.73), (s*x, 0.06, 20.48), 0.12)
    for i in range(-6, 7):
        x = i*1.42
        z = 25.30 - 0.031*x*x
        p.beam(frame, (x, -2.70, z+1.42), (x, -2.70, z), 0.08)
        p.beam(frame, (x, -2.70, z+1.42), (x, 2, 21.10), 0.08)
        if i < 6:
            x2 = x+1.42
            z2 = 25.30 - 0.031*x2*x2
            for dz in (0.16, 1.35):
                p.beam(frame, (x, -2.70, z+dz), (x2, -2.70, z2+dz), 0.10)
            p.beam(frame, (x, -2.70, z+0.16), (x2, -2.70, z2+1.35), 0.065)
    p.finish()


def awning():
    p = Part("Canopy")
    p.box(bronze, 0, -3.46, 6.52, 46.74, 6.94, 0.26)
    p.box(bronze, 0, -6.82, 6.46, 46.74, 0.25, 0.67)
    for i in range(-32, 33):
        p.disk(verdigris, i*0.71, -7.02, 6.46, 0.255, 0.11, n=12)
    for s in (-1, 1):
        p.box(bronze, s*27.65, 5.89, 6.51, 8.56, 22.62, 0.25)
        p.box(bronze, s*28.74, 19.95, 6.45, 6.38, 5.52, 0.35)
        for i in range(6):
            p.beam(bronze, (25.55*s, 2+i*3.2, 9.54),
                   (31.75*s, 2+i*3.2, 6.56), 0.12)
    for x in (-22, -17, -9, -2.72, 2.72, 9, 17, 22):
        y = 1.08 if abs(x) > 18 else (-1.72 if abs(x) >= 9 else 0)
        p.beam(bronze, (x, y, 9.65), (x, -6.65, 6.60), 0.13)
        p.box(bronze, x, -3.32, 6.27, 0.22, 6.62, 0.33)
    p.finish()


def shoulder(p, s, height):
    x = 21.69*s
    p.box(stone, x, 22.34, height/2, 7.88, 42.54, height)
    cornice(p, x, 1.07, height-1.0, 7.88)
    for bottom, h in ((1.25, 3.35), (7.42, 3.11), (12.62, 3.31)):
        window(p, x, 1.07, bottom, 2.86, h)
    # Repeated paired windows on the returns to the set-back wings.
    for i in range(5):
        y = 3.4 + 3.95*i
        for z in (3.04, 9.05, 14.10):
            p.box(glass, 25.66*s, y, z, 0.13, 2.04, 3.42)
            p.box(frame, 25.76*s, y, z, 0.11, 0.10, 3.42)
            p.box(trim, 25.71*s, y, z+1.87, 0.36, 2.39, 0.32)


def wing(s, end, front, bays):
    p = Part("Southwest wing" if s < 0 else "Northeast wing")
    length = end - 25.63
    center = s * (end - length/2)
    p.box(rose, center, front+11, 6.86, length, 22, 13.72)
    for z, h, mat in [(0.55, 1.1, trim), (6.55, 0.22, trim), (13.55, 0.38, frame)]:
        p.box(mat, center, front-0.15, z, length, 0.48, h)
    a, b = center-length/2, center+length/2
    top = 71*FOOT
    p.solid(zinc, [(a, front, 13.70), (a, front+22, 13.70),
                   (b, front+22, 13.70), (b, front, 13.70)],
            [(a+6, front+8, top), (a+6, front+14, top),
             (b-6, front+14, top), (b-6, front+8, top)])
    for i in range(bays):
        x = center + length*((i+0.5)/bays - 0.5)
        for dx in (-0.82, 0.82):
            window(p, x+dx, front, 7.54, 1.26, 3.51, lintel=False)
            window(p, x+dx, front, 1.28, 1.26, 3.92)
        arc = [(x + 1.50*cos(j*pi/12), 11.05 + 1.50*sin(j*pi/12)) for j in range(13)]
        p.panel(glass, arc, front-0.12, 0.14)
        p.box(frame, x, front-0.16, 11.05, 3.0, 0.10, 0.14)
        p.box(frame, x, front-0.16, 11.80, 0.10, 0.10, 1.50)
        p.arch(trim, x, front-0.22, 11.05, 1.50, 1.78, 0.24, n=12, gap=0.004)
        p.box(pale, x, front-0.15, 12.72, 0.41, 0.41, 0.42)
        if i % 2 and 1 <= i < bays-1:
            p.box(zinc, x, front+3.58, 16.06, 3.54, 4.74, 2.5)
            p.box(glass, x, front+1.13, 16.15, 2.94, 0.17, 1.71)
            p.box(frame, x, front+1.03, 16.15, 0.13, 0.10, 1.71)
            p.box(frame, x, front+3.37, 17.38, 3.88, 5.16, 0.19)
    p.finish()


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if Path(__file__).resolve().parents[4] in out.parents:
        raise ValueError("Use a new output directory outside this checkout")
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    stone = material("Granite", (0.66, 0.59, 0.48))
    trim = material("Cut stone", (0.51, 0.42, 0.34))
    pale = material("Light stone", (0.80, 0.73, 0.60))
    rose = material("Rose stone", (0.42, 0.24, 0.18))
    bronze = material("Patinated bronze", (0.045, 0.115, 0.102), 0.55, 0.39)
    verdigris = material("Verdigris", (0.093, 0.21, 0.17), 0.42)
    frame = material("Iron", (0.025, 0.036, 0.041), 0.45)
    glass = material("Sky glass", (0.038, 0.092, 0.157), 0.49, 0.19)
    zinc = material("Zinc", (0.135, 0.165, 0.205), 0.39, 0.47)
    brass = material("Brass", (0.69, 0.39, 0.12), 0.62)
    neon = material("Vermilion", (1.0, 0.069, 0.009))
    dial = material("Opal", (0.95, 0.91, 0.80))
    hall()
    skyline()
    awning()
    shoulders = Part("Returns")
    for sign in (-1, 1):
        shoulder(shoulders, sign, 63*FOOT)
    shoulders.finish()
    wing(-1, 80.65, 21.79, 12)
    wing(1, 75.19, 22, 11)
    bpy.context.view_layer.update()
    # Open the native file facing the station, far from the district origin.
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.color_type = "MATERIAL"
            view.region_3d.view_location = MID + Vector((0, 0, 13))
            view.region_3d.view_rotation = Vector((-AXIS.y, AXIS.x, -2)).to_track_quat("-Z", "Y")
            view.region_3d.view_distance = 102
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Wynkoop.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out / "Wynkoop.glb"), export_format="GLB")
