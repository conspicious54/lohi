"""Make original mesh parts for the Platte River footbridge in Blender 4.3."""

import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import river16_site as site

# Local X from 16th Street toward Commons Park, Y downstream, Z above deck.
LENGTH = site.LENGTH
EDGE = site.DECK / 2
WALK = site.WALK / 2
RAIL = EDGE - 0.07
# Guessed asymmetric lookout geometry. Apices and masts stagger across the river.
BAYS = {-1: (29.5, 35.5, 38.0), 1: (30.5, 33.0, 38.5)}
TIP = 5.05


def finish(name, rgb, metal=0.0, rough=0.55):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    return mat


class Part:
    """One editable mesh per assembly. Solids touch or intersect at their joints."""

    def __init__(self, label):
        self.name = "River16_" + label
        self.vertices = []
        self.faces = []
        self.styles = []

    def loft(self, rings, mat, smooth=False):
        # Rings run counterclockwise looking back along the sweep.
        n = len(rings[0])
        start = len(self.vertices)
        for ring in rings:
            self.vertices.extend(ring)
        self.faces.append(tuple(reversed(range(start, start + n))))
        self.styles.append((mat, False))
        for step in range(len(rings) - 1):
            offset = start + n * step
            for i in range(n):
                a, b = offset + i, offset + (i + 1) % n
                self.faces.append((a, b, b + n, a + n))
                self.styles.append((mat, smooth))
        self.faces.append(tuple(range(len(self.vertices) - n, len(self.vertices))))
        self.styles.append((mat, False))

    def slab(self, poly, low, high, mat):
        self.loft([[(x, y, z) for x, y in poly] for z in (low, high)], mat)

    def box(self, x, y, z, length, width, height, mat):
        a, b = length / 2, width / 2
        self.slab([(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)],
                  z-height/2, z+height/2, mat)

    def tube(self, start, end, radius, mat, n=10):
        a, b = Vector(start), Vector(end)
        axis = (b - a).normalized()
        guide = (0, 0, 1) if abs(axis.z) < 0.9 else (1, 0, 0)
        u = axis.cross(guide).normalized() * radius
        v = axis.cross(u)
        rim = [math.cos(i * math.tau/n) * u + math.sin(i * math.tau/n) * v for i in range(n)]
        self.loft([[p + r for r in rim] for p in (a, b)], mat, smooth=True)

    def publish(self):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        slots = {}
        for face, (mat, smooth) in zip(mesh.polygons, self.styles):
            if mat not in slots:
                slots[mat] = len(slots)
                mesh.materials.append(mat)
            face.material_index = slots[mat]
            face.use_smooth = smooth
        if mesh.validate():
            raise ValueError(f"Invalid faces in {self.name}")
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.location = site.X, -site.Y, 0
        obj.rotation_euler.z = site.YAW


def ring(x, y, z, radius, n=20):
    return [(x + radius * math.cos(i * math.tau/n),
             y + radius * math.sin(i * math.tau/n), z) for i in range(n)]


def walkway():
    base = Part("Pan")
    boards = Part("Timber")
    base.box(LENGTH/2, 0, -0.096, LENGTH, site.DECK, 0.092, shadow)
    count = 420
    pitch = LENGTH / count
    for i in range(count):
        boards.box((i + 0.5) * pitch, 0, -0.025, pitch - 0.006, site.WALK, 0.05,
                   wood[(i * i + i // 3) % len(wood)])
    for side, (a, b, c) in BAYS.items():
        base.box(LENGTH/2, side * (EDGE + WALK)/2, -0.026, LENGTH, EDGE-WALK, 0.048, steel)
        base.box(LENGTH/2, side * (WALK + 0.024), -0.011, LENGTH, 0.026, 0.022, dark)
        # Skewed lookout plates, with separate fascia and triangular framing.
        bay = [(a, side * EDGE), (c, side * EDGE), (b, side * TIP)]
        base.slab(bay[::side], -0.16, -0.003, steel)
        for x in (a, c):
            base.tube((x, side * (EDGE - 0.1), -0.22), (b, side * (TIP - 0.12), -0.22),
                      0.10, enamel)
        # Two rolled edge girders with an exposed round profile.
        base.tube((0, side * 1.90, -0.36), (LENGTH, side * 1.90, -0.36), 0.245, enamel, 20)
        base.box(LENGTH/2, side * 0.78, -0.205, LENGTH, 0.09, 0.135, dark)
    for i in range(25):
        s = 0.15 + i * (LENGTH-0.30) / 24
        base.box(s, 0, -0.355, 0.095, 3.81, 0.42, steel)
        base.box(s, 0, -0.565, 0.235, 3.80, 0.045, dark)
    boards.publish()
    base.publish()


def guardrails():
    rails, lights = Part("Guardrails"), Part("GuideLights")
    for side, (a, b, c) in BAYS.items():
        path = [(0, RAIL), (a, RAIL), (b, TIP - 0.10), (c, RAIL), (LENGTH, RAIL)]
        for p, q in zip(path, path[1:]):
            u, v = Vector((p[0], side*p[1], 0)), Vector((q[0], side*q[1], 0))
            length = (v-u).length
            for z, r, mat in [(1.27, 0.044, dark), (0.09, 0.035, steel)]:
                offset = Vector((0, 0, z))
                rails.tube(u+offset, v+offset, r, mat)
            spans = math.ceil(length / 2.6)
            pickets = math.ceil(length / spans / 0.116)
            for i in range(spans * pickets):
                x, y, _ = u.lerp(v, i / (spans * pickets))
                if i % pickets:
                    rails.box(x, y, 0.68, 0.021, 0.021, 1.18, steel)
                else:
                    rails.box(x, y, 0.63, 0.062, 0.062, 1.30, steel)
                    rails.box(x, y, 0.017, 0.133, 0.133, 0.045, dark)
                    if p[1] == q[1] and i and (i // pickets) % 2:
                        lights.box(x, y - side*0.04, 0.54, 0.20, 0.09, 0.205, dark)
                        lights.box(x, y - side*0.087, 0.54, 0.151, 0.012, 0.11, glass)
        rails.box(LENGTH-0.031, side*RAIL, 0.63, 0.062, 0.062, 1.30, steel)
    rails.publish()
    lights.publish()


def pylons():
    piers, towers, rigging = Part("Piers"), Part("Masts"), Part("Stays")
    for side, (_, peak, _) in BAYS.items():
        s, y = peak, side * 2.98
        # Paired flared, chamfered concrete piers and bolted steel shoes.
        chamfer = [(-1, -0.76), (-0.76, -1), (0.76, -1), (1, -0.76),
                   (1, 0.76), (0.76, 1), (-0.76, 1), (-1, 0.76)]
        piers.loft([[(s + dx*r, y + dy*r, h) for dx, dy in chamfer] for h, r in
                    [(-6.5, 1.14), (-5.5, 0.90), (-3.5, 0.69), (-1.74, 0.62)]], stone)
        piers.box(s, y, -1.69, 1.13, 1.13, 0.10, dark)
        piers.loft([ring(s, y, h, r) for h, r in
                    [(-1.65, 0.495), (-1.28, 0.27), (-0.14, 0.27)]], enamel, True)
        for i in range(8):
            angle = math.tau*i / 8
            x0, y0 = s + 0.51*math.cos(angle), y + 0.51*math.sin(angle)
            piers.tube((x0, y0, -1.645), (x0, y0, -1.57), 0.041, dark, 6)
        for z in (-1.19, -0.67):
            piers.tube((s, y, z), (s, y, z+0.068), 0.365, steel, 16)
        piers.tube((s, y, -1.09), (s, side*4.86, -0.24), 0.151, enamel)
        piers.tube((s, y, -0.88), (s, side*1.88, -0.41), 0.165, enamel)

        def spine(height):
            return Vector((s, y + side * 2.40 * (height / 11.7)**2, height))

        # Cant outward progressively, finishing with a short pointed cap.
        heights = [11.7 * i / 30 for i in range(31)] + [12.59]
        towers.loft([ring(*spine(h), 0.066 if h > 11.7 else 0.267 - 0.006*h)
                     for h in heights], enamel, True)
        towers.tube((s, y, -0.035), (s, y, 0.06), 0.40, steel, 20)
        for i in range(8):
            angle = math.tau * i / 8
            bx, by = s + 0.33*math.cos(angle), y + 0.33*math.sin(angle)
            towers.tube((bx, by, 0.052), (bx, by, 0.102), 0.036, dark, 6)
        for stations in [(24, 15, 6), (45, 55, 66)]:
            for height, foot in zip((8.7, 9.9, 11.1), stations):
                head = spine(height)
                anchor = Vector((foot, side * 2.00, -0.04))
                line = (anchor - head).normalized()
                rigging.tube(head, anchor, 0.032, cable)
                rigging.tube(head, head + 0.48*line, 0.092, steel)
                rigging.tube(anchor, anchor - 0.68*line, 0.069, steel)
                rigging.tube(anchor - 0.68*line, anchor - 0.86*line, 0.084, dark)
                rigging.box(foot, side * 2, -0.13, 0.39, 0.13, 0.38, enamel)
                rigging.tube(anchor - Vector((0, 0.12, 0)), anchor + Vector((0, 0.12, 0)),
                             0.064, dark, 12)
    piers.tube((33, 2.98, -1.0), (35.5, -2.98, -1.0), 0.232, enamel, 16)
    for x in (0.46, LENGTH-0.46):
        piers.box(x, 0, -1.63, 0.92, 4.52, 1.94, stone)
        piers.box(x, 0, -0.625, 0.79, 4.27, 0.081, dark)
    piers.publish()
    towers.publish()
    rigging.publish()


def approaches():
    # Separate placeholders for joining to the two very different mapped paths.
    brick = finish("Oxide band", (0.32, 0.111, 0.053), rough=0.86)
    pavement = finish("Sand concrete", (0.49, 0.43, 0.37), rough=0.93)
    for name, end, anchor in [("Promenade", 0, site.PROMENADE),
                              ("Commons", LENGTH, site.COMMONS)]:
        landing = Part(name)
        s, t, width = anchor
        direction = 1 if s > end else -1

        def edge(ratio, side):
            half = EDGE + (width/2 - EDGE) * ratio
            return end + (s - end)*ratio, t*ratio + side*half

        def panel(start, stop, mat):
            outline = [edge(start, -1), edge(stop, -1), edge(stop, 1), edge(start, 1)]
            landing.slab(outline[::direction], -0.225, 0, mat)

        for i in range(8):
            panel(i/8, (i+0.89)/8, pavement)
            panel((i+0.89)/8, (i+1)/8, brick if i in (0, 1, 6, 7) else stone)
        for side in (-1, 1):
            # Short rail returns taper into the bank. Keep both path mouths clear.
            for i in range(4):
                x, y = edge(0.08*i, side)
                y -= side*0.07
                landing.tube((x, y, -0.02), (x, y, 1.27), 0.047, dark)
                if i:
                    for z in (0.38, 0.81, 1.27):
                        landing.tube((px, py, z), (x, y, z), 0.038, dark)
                px, py = x, y
            if end == 0:
                # Set-back timber seats at the wide end of the promenade.
                y = t + side * 3.05
                for x in (-9.18, -7.48):
                    landing.box(x, y, 0.20, 0.30, 0.58, 0.40, stone)
                for j in range(5):
                    landing.box(-8.33, y+(j-2)*0.122, 0.433, 2.24, 0.108, 0.08, wood[j])
                x, y = -5.4, t + side * 2.63
                landing.tube((x, y, 0), (x, y, 0.74), 0.106, dark, 16)
                landing.tube((x, y, 0.74), (x, y, 0.89), 0.090, glass, 16)
                landing.tube((x, y, 0.89), (x, y, 0.95), 0.119, dark, 16)
        landing.publish()


def frame_span():
    """Show both landings and mast silhouettes when opening the native file."""
    basis = Matrix.Rotation(site.YAW, 3, "Z")
    center = Vector((site.X, -site.Y, 0)) + basis @ Vector((LENGTH / 2, 0, 2))
    direction = basis @ Vector((48, -88, 38))
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.shading.type = "SOLID"
            view.shading.color_type = "MATERIAL"
            view.overlay.show_floor = False
            view.region_3d.view_perspective = "ORTHO"
            view.region_3d.view_location = center
            view.region_3d.view_rotation = direction.to_track_quat("Z", "Y")
            view.region_3d.view_distance = 88


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    site.check_site()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    enamel = finish("Porcelain white", (0.84, 0.88, 0.90), 0.16, 0.34)
    steel = finish("Galvanized frame", (0.42, 0.49, 0.54), 0.45, 0.39)
    dark = finish("Blue graphite", (0.067, 0.105, 0.13), 0.41)
    cable = finish("Tension strand", (0.23, 0.28, 0.32), 0.56)
    stone = finish("Pier concrete", (0.38, 0.35, 0.32), rough=0.91)
    shadow = finish("Joint backing", (0.04, 0.032, 0.029))
    wood = [finish(f"Oak {i}", (0.31*f, 0.18*f, 0.102*f), rough=0.78)
            for i, f in enumerate((0.87, 1.08, 0.96, 1.02, 0.93))]
    glass = finish("Amber lens", (1, 0.63, 0.22))
    walkway()
    guardrails()
    pylons()
    approaches()
    frame_span()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "river16.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out / "river16.glb"), export_format="GLB",
                              export_yup=True, export_cameras=False, export_lights=False)
