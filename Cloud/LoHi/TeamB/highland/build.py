"""Original Highland Bridge study. Run headless with Blender 4.3.2, see README."""
from math import cos, sin, tau, radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import placement as site

H = site.LENGTH / 2
W = site.WIDTH / 2
FLOOR = -3.84
FORK = 31.5
MATERIALS = {}


def material(name, rgb, metal=0, rough=0.55, glow=0):
    mat = bpy.data.materials.new('Highland ' + name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    inputs = mat.node_tree.nodes['Principled BSDF'].inputs
    inputs['Base Color'].default_value = mat.diffuse_color
    inputs['Metallic'].default_value = metal
    inputs['Roughness'].default_value = rough
    if glow:
        inputs['Emission Color'].default_value = mat.diffuse_color
        inputs['Emission Strength'].default_value = glow
    MATERIALS[name] = mat


class Part:
    """One mesh per assembly. Join consecutive counterclockwise sections."""
    def __init__(self, name, finish):
        self.name, self.finish = name, finish
        self.vertices, self.faces, self.smooth = [], [], []

    def loft(self, rings, curved=False):
        n = len(rings[0])
        start = len(self.vertices)
        self.faces.append(tuple(reversed(range(start, start + n))))
        for k, ring in enumerate(rings):
            assert len(ring) == n
            self.vertices.extend(ring)
            if k:
                for j in range(n):
                    a = start + (k - 1) * n
                    b = a + (j + 1) % n
                    if curved:
                        self.smooth.append(len(self.faces))
                    self.faces.append((a + j, b, b + n, a + j + n))
        self.faces.append(tuple(range(len(self.vertices) - n, len(self.vertices))))

    def tube(self, points, radius, sides=10):
        path = [Vector(p) for p in points]
        rings = []
        normal = None
        for i, p in enumerate(path):
            tangent = (path[min(i+1, len(path)-1)] - path[max(i-1, 0)]).normalized()
            if normal is None:
                normal = tangent.orthogonal().normalized()
            normal = (normal - tangent * normal.dot(tangent)).normalized()
            second = tangent.cross(normal)
            rings.append([p + radius * (normal * cos(tau*j/sides) + second * sin(tau*j/sides))
                          for j in range(sides)])
        self.loft(rings, True)

    def box(self, x0, x1, y0, y1, z0, z1):
        self.loft([[(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
                   for x in (x0, x1)])

    def finish_mesh(self):
        mesh = bpy.data.meshes.new('Highland ' + self.name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.update()
        if mesh.validate():
            raise ValueError('Invalid mesh ' + self.name)
        for index in self.smooth:
            mesh.polygons[index].use_smooth = True
        obj = bpy.data.objects.new(mesh.name, mesh)
        mesh.materials.append(MATERIALS[self.finish])
        # Local X follows the walking direction. Blender Y points north in world space.
        obj.location = (site.ORIGIN[0], -site.ORIGIN[1], 0)
        obj.rotation_euler.z = -site.ANGLE
        bpy.context.scene.collection.objects.link(obj)


def arch():
    ribs = Part('Forked arch', 'Pearl')
    lattice = Part('Cross bracing', 'Pearl')
    stays = Part('Splayed hangers', 'Graphite')
    sockets = Part('Hanger shoes', 'Alloy')
    anchors = Part('Anchor blocks', 'Stone')

    def crown(x, side):
        # The paired tubes open into separate feet above Platte Street Plaza.
        t = (x + 47) / 92
        spread = 1.14 + 0.76 * t + 3.3 * max(0, (t - 0.69) / 0.31)**2
        return Vector((x, side * spread, 2.64 - 4.75*t + 71*t*(1-t)))

    def keel(x):
        t = (x + 45.3) / 80
        return Vector((x, 0, 0.94 + 5.45*t + 46*t*(1-t)))

    anchors.box(-H, -44.4, -1.63, 1.63, -1.42, 2.75)
    ribs.tube([keel(-45.3 + 80*i/100) for i in range(101)], 0.233, 20)
    for side in (-1, 1):
        y = side * 5.2
        anchors.box(44.05, 45.95, y-0.82, y+0.82, FLOOR, -1.88)
        ribs.tube([crown(-47 + 92*i/120, side) for i in range(121)], 0.222, 20)
        for i in range(16):
            x = -43 + i*4.8
            lattice.tube([crown(x, side), crown(x+4.8, -side)], 0.074)
            lattice.tube([crown(x, side), keel(x+2.4), crown(x+4.8, side)], 0.096)
        lattice.tube([keel(34.7), crown(33.8, side)], 0.12)
        lattice.tube([crown(33.8, side), crown(36.7, -side)], 0.079)
        # Each pair meets the underside of the single spine.
        for i in range(-4, 5):
            a = keel(i*5.55 - 2)
            b = Vector((i*7.05 - 3, side*2.93, -0.28))
            stays.tube([a, b], 0.036)
            for tip, other in ((a, b), (b, a)):
                sockets.tube([tip, tip + (other-tip).normalized()*0.79], 0.094)
    for part in (ribs, lattice, stays, sockets, anchors):
        part.finish_mesh()


def walkway(part, path, thickness):
    """(x, y, z at surface, half width, heading in radians) along a route."""
    sections = []
    for x, y, z, w, angle in path:
        dx, dy = -sin(angle)*w, cos(angle)*w
        sections.append([(x-dx, y-dy, z-thickness), (x+dx, y+dy, z-thickness),
                         (x+dx, y+dy, z), (x-dx, y-dy, z)])
    part.loft(sections)


def rail(path, height, infill):
    posts, cap, wires, lights = infill
    for x, y, z in path:
        posts.box(x-.045, x+.045, y-.045, y+.045, z-.12, z+height)
    cap.tube([(x, y, z+height) for x, y, z in path], 0.049)
    for i in range(1, 8):
        wires.tube([(x, y, z+height*i/9) for x, y, z in path], 0.012, 6)
    lights.tube([(x, y, z+height-.13) for x, y, z in path], 0.023, 8)


def edge(path, side):
    return [(x - side*(w-.09)*sin(a), y + side*(w-.09)*cos(a), z) for x, y, z, w, a in path]


def crossing(rails):
    slab = Part('Central split and span', 'Limestone')
    girders = Part('Box girder and floor beams', 'Alloy')
    width = [(-H, 4.5), (-44, 4.5), (-39, 3.68), (-33, W), (20, W),
             (26, 2.8), (FORK, 3.7)]
    path = []
    for (x0, w0), (x1, w1) in zip(width, width[1:]):
        n = max(2, round((x1-x0)/2))
        for i in range(n):
            path.append((x0 + (x1-x0)*i/n, 0, 0, w0 + (w1-w0)*i/n, 0))
    path.append((FORK, 0, 0, 3.7, 0))
    walkway(slab, path, 0.29)
    for side in (-1, 1):
        rail(edge(path, side), 1.91, rails)
    girders.loft([[(x, -1.16, -.92), (x, 1.16, -.92), (x, 1.68, -.28), (x, -1.68, -.28)]
                  for x in (-H, FORK)])
    for i in range(-4, 5):
        x = i*7.05 - 3
        girders.box(x-.17, x+.17, -3.02, 3.02, -.59, -.275)
    slab.finish_mesh()
    girders.finish_mesh()


def platte(rails):
    # Two routes from the same fork. The ramp returns beneath the deck,
    # leaving the stairs a direct route to the promenade under its high arc.
    ramp = Part('Platte loop', 'Limestone')
    stairs = Part('Platte stairs', 'Limestone')
    plaza = Part('Platte promenade', 'Pavers')
    piers = Part('Loop supports', 'Stone')
    radius = 11.4
    path = [(FORK + 1.5*i, -1.85, -.07*i, 1.85, 0) for i in range(5)]
    for i in range(65):
        angle = radians(5*i)
        # Pull the lower arc toward I-25 to clear the descending stair soffit.
        shift = 1.5*(1-cos(min(1, max(0, (i-36)/24))*tau/2))
        path.append((39 + radius*sin(angle) - shift, -1.85 + radius*(1-cos(angle)),
                     -.35 - 2.98*i/64, 1.85, angle))
    # Ease out of the loop toward Platte, aligning with the lower plaza.
    path.extend([(30.5, -.94, -3.46, 1.85, radians(-44)),
                 (32.5, -2.92, -3.60, 1.85, radians(-45)),
                 (34.9, -4.7, -3.68, 1.85, radians(-28)),
                 (37.3, -5.82, -3.77, 1.85, radians(-20)),
                 (40, -6.42, FLOOR, 1.85, radians(-14))])
    walkway(ramp, path, .31)
    for side in (-1, 1):
        rail(edge(path, side), 1.24, rails)
    for i in (9, 24, 33, 43, 53, 61):
        x, y, z, _, _ = path[i]
        piers.tube([(x, y, FLOOR), (x, y, z-.28)], .39, 16)

    tread = 7.8 / 24
    for i in range(24):
        x, z = FORK + tread*i, FLOOR*(i+1)/24
        stairs.box(x, x+tread, 0, 3.7, z-.48, z)
    for y in (.11, 3.59):
        rail([(FORK+i*1.3, y, FLOOR*i/6) for i in range(7)], 1.12, rails)
    plaza.box(21.5, 54, -12.4, 23.4, FLOOR-.28, FLOOR)
    plaza.box(54, 76, -12.4, 6.4, FLOOR-.28, FLOOR)
    for part in (ramp, stairs, piers, plaza):
        part.finish_mesh()


def approaches():
    # Separate context pieces so the coordinator can retain existing plaza assets.
    entry = Part('Central sidewalk', 'Limestone')
    entry.box(-51.2, -H, -9, 10.6, -.29, 0)
    entry.box(-H, -44.35, -4.5, 4.5, -2.4, -.295)
    entry.finish_mesh()

    edges = Part('Promenade seating', 'Stone')
    timber = Part('Bench seats', 'Cedar')
    bands = Part('Plaza bands', 'Limestone')
    # Frame the open passage between the loop and the Platte Street sidewalk.
    for x0, x1, y in ((41, 49, -10.4), (56, 65, -10.4), (60, 66, 1.25), (70, 75, 1.25)):
        edges.box(x0, x1, y-.38, y+.38, FLOOR, FLOOR+.4)
        timber.box(x0-.03, x1+.03, y-.45, y+.45, FLOOR+.4, FLOOR+.48)
    for i in range(5):
        x = 53 + i*5.4
        bands.box(x, x+.55, -12.4, 6.4, FLOOR-.025, FLOOR+.007)
    for y in (-8.9, -.4):
        bands.box(51, 76, y-.09, y+.09, FLOOR-.02, FLOOR+.012)
    for part in (edges, timber, bands):
        part.finish_mesh()

    # Only a massing cue for the public art in the open center of the loop.
    base = Part('Loop plinth', 'Alloy')
    base.box(36.7, 39.3, 8.2, 10.8, FLOOR, FLOOR+1.35)
    base.finish_mesh()
    beacon = Part('Plaza art study', 'Ruby')
    rings = []
    for i, (height, r) in enumerate(((1.35, 1.02), (2, 1.16), (3.1, .89), (4, .77),
                                      (4.7, .57), (5.5, .4), (20*.3048, .14))):
        rings.append([(38 + r*cos(tau*j/12 + i*.15), 9.5 + r*sin(tau*j/12 + i*.15),
                       FLOOR+height) for j in range(12)])
    beacon.loft(rings)
    beacon.finish_mesh()


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    material('Pearl', (.86, .89, .92), .19, .31)
    material('Limestone', (.56, .49, .41))
    material('Stone', (.38, .34, .3))
    material('Alloy', (.37, .45, .51), .56, .35)
    material('Graphite', (.081, .113, .14), .41, .4)
    material('Pavers', (.34, .17, .115))
    material('Cedar', (.29, .105, .044))
    material('Ruby', (.71, .009, .022), .18, .26, .27)
    material('Light', (1, .67, .31), glow=2.5)
    rails = [Part('Fence posts', 'Alloy'), Part('Handrails', 'Alloy'),
             Part('Safety screens', 'Graphite'), Part('Way lights', 'Light')]
    arch()
    crossing(rails)
    platte(rails)
    approaches()
    for part in rails:
        part.finish_mesh()
    # Frame the span and both approaches when the native study opens.
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            view.shading.color_type = 'MATERIAL'
            view.overlay.show_floor = False
            view.region_3d.view_perspective = 'ORTHO'
            east, south = site.xy(9)
            view.region_3d.view_location = (east, -south, 4)
            view.region_3d.view_rotation = Vector((-.22, -1, .36)).to_track_quat('Z', 'Y')
            view.region_3d.view_distance = 96


if __name__ == '__main__':
    site.check()
    out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    if any((root / '.git').is_file() or (root / '.git' / 'HEAD').is_file() for root in (out, *out.parents)):
        raise ValueError('Choose a fresh output folder outside Git')
    out.mkdir(parents=True, exist_ok=False)
    build()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'highland.blend'))
    bpy.ops.export_scene.gltf(filepath=str(out / 'highland.glb'), export_format='GLB',
                              export_yup=True, export_cameras=False, export_lights=False)
