"""Original LoHi skyline exteriors. Run in an empty, background Blender process."""
from math import cos, sin, pi, dist, sqrt, isfinite
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene import EAST, SITES, grade

# Linear base colours, with opaque glass to avoid overlapping transparent surfaces.
PALETTE = {
    'rose': (.50, .235, .145), 'distant': (.35, .183, .125),
    'bronze': (.22, .096, .060), 'slate': (.047, .083, .123),
    'vault': (.19, .295, .36), 'aluminium': (.56, .62, .65),
    'blue': (.12, .25, .36), 'sky': (.22, .38, .49),
    'smoke': (.052, .09, .106), 'louver': (.017, .024, .031),
    'silver': (.34, .46, .52),
}


class Model:
    """Face soup in district XYZ. The file has one world-placed mesh per variant."""
    def __init__(self, ground_ft):
        self.z0 = grade(ground_ft)
        self.vertices = {}
        self.faces = []
        self.colors = []

    def face(self, color, points):
        # Reverse the Y axis once. Face loops are specified in Blender winding.
        coords = [(x, -y, self.z0 + z) for x, y, z in points]
        self.faces.append([self.vertices.setdefault(p, len(self.vertices)) for p in coords])
        self.colors.append(color)

    def connect(self, lower, upper, color):
        for i in range(len(lower)):
            j = (i + 1) % len(lower)
            self.face(color, [lower[i], lower[j], upper[j], upper[i]])

    def export(self, path, near):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        mesh = bpy.data.meshes.new(path.stem)
        mesh.from_pydata(list(self.vertices), [], self.faces)
        mesh.update()
        if mesh.validate():
            raise ValueError('Invalid source geometry')
        obj = bpy.data.objects.new(path.stem, mesh)
        bpy.context.collection.objects.link(obj)
        slots = {}
        for key in sorted(set(self.colors)):
            mat = bpy.data.materials.new(key)
            mat.use_nodes = True
            shader = mat.node_tree.nodes['Principled BSDF']
            shader.inputs['Base Color'].default_value = (*PALETTE[key], 1)
            shader.inputs['Roughness'].default_value = .31 if key in ('slate', 'blue', 'vault', 'sky') else .64
            slots[key] = len(mesh.materials)
            mesh.materials.append(mat)
        for poly, key in zip(mesh.polygons, self.colors, strict=True):
            poly.material_index = slots[key]
        positions = {tuple(v.co) for v in mesh.vertices}
        n = len(mesh.loop_triangles)
        assert 0 < n <= (5000 if near else 600)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True,
                                  export_animations=False, export_texcoords=False)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(path))
        imported, = bpy.context.scene.objects
        data = imported.data
        points = [tuple(imported.matrix_world @ v.co) for v in data.vertices]
        assert all(isfinite(v) for p in points for v in p)
        assert set(points) == positions
        assert len(data.loop_triangles) == n
        assert all(t.area > 1e-6 for t in data.loop_triangles)
        assert len({tuple(sorted(points[i] for i in t.vertices)) for t in data.loop_triangles}) == n
        name = path.stem.split('_')[0]
        assert abs(max(p[2] for p in points) - self.z0 - SITES[name][2]) < .002
        check_profile(imported, name, self.z0)
        print(path.name, n, 'triangles,', len(slots), 'material slots')


def check_profile(obj, name, base):
    """Downward probes on the re-imported towers, independent of vertex order."""
    def height(x, y):
        hit, point, _, _ = obj.ray_cast((x, -y, 300), (0, 0, -1))
        assert hit
        return point.z-base

    if name == 'wells':
        for x in (2020, 2045, 2070):
            z = [height(x, y) for y in (1836, 1844, 1849, 1850, 1858, 1869)]
            assert z[0] < z[1] < z[2] < z[3] and z[3] > z[4] > z[5]
            assert 10.6 < z[3]-z[2] < 11.2 and z[3] > 212.4
    elif name == 'fifteenth':
        assert 173.9 < height(1001, 1457) < 174.1
        assert 161.9 < height(984, 1440) < 162.1
        assert 161.9 < height(1018, 1474) < 162.1
    else:
        assert abs(height(1621, 1453) - 159.1) < .01
        assert abs(height(1600, 1439) - 152) < .01


def wells(near):
    """Two quarter vaults and a recessed vertical riser, extruded along the east axis."""
    m = Model(5231)
    x0, x1 = 2012.83, 2077.11
    north, split, south = 1835.33, 1849.62, 1869.58
    high = SITES['wells'][2]
    low = high - 10.9
    steps = 16 if near else 5

    def arc(side, top):
        radius = abs(side - split)
        return [(split + (side - split) * cos(i*pi/(2*steps)),
                 top - radius * (1 - sin(i*pi/(2*steps)))) for i in range(steps+1)]

    left, right = arc(north, low), arc(south, high)
    contour = [(north, 0), *left, *reversed(right), (south, 0)]
    west, east = [[(x, y, z) for y, z in contour] for x in (x0, x1)]
    wall = 'slate' if near else 'distant'
    m.face(wall, west[::-1])
    m.face(wall, east)
    for i in range(len(contour)):
        j = (i + 1) % len(contour)
        if i in (0, len(contour) - 2):
            color = wall
        elif i in (steps + 1, len(contour) - 1):
            color = 'bronze'
        else:
            color = 'vault'
        m.face(color, [west[i], west[j], east[j], east[i]])
        if near and color == 'vault':
            # Thin, opaque glazing bars follow the vault. No alpha layers.
            p, q = contour[i], contour[j]
            def point(x, yz, scale=1.003):
                base = left[0][1] if i <= steps else right[0][1]
                return (x, split + (yz[0]-split)*scale, min(high, base + (yz[1]-base)*scale))
            for k in range(22):
                a = x0 + .02 + (x1-x0-.21)*k/21
                m.face('aluminium', [point(a, p), point(a, q), point(a+.17, q), point(a+.17, p)])
            if i % 2 == 0:
                t = tuple(u+.08*(v-u) for u, v in zip(p, q))
                m.face('aluminium', [point(x0, p, 1.001), point(x0, t, 1.001),
                                     point(x1, t, 1.001), point(x1, p, 1.001)])

    def cap(y):
        # End-wall strips are trimmed to the polygonal crown, not the ideal circle.
        curve = left if y < split else right
        for (a, za), (b, zb) in zip(curve, curve[1:]):
            if min(a, b) <= y <= max(a, b):
                return za + (zb-za)*(y-a)/(b-a)
        raise ValueError(y)

    for end in (False, True):
        for positive in (False, True):
            if end:
                pos, a, b, bays = (x1 if positive else x0), north, south, 12
                limit = cap
            else:
                pos, a, b, bays = (south if positive else north), x0, x1, 21
                spring = (right if positive else left)[0][1]
                limit = lambda y: spring

            def panel(lo, hi, bottom, top, color, offset):
                where = pos + (offset if positive else -offset)
                xy = lambda u: (where, u) if end else (u, where)
                corners = [(*xy(lo), bottom), (*xy(lo), top), (*xy(hi), top), (*xy(hi), bottom)]
                m.face(color, corners if end == positive else corners[::-1])

            # End piers rise into the curved gable, broad faces stop at the spring.
            if near:
                for i in range(bays+1):
                    mid = a + (b-a)*i/bays
                    u, v = max(a, mid-.39), min(b, mid+.39)
                    panel(u, v, 0, min(limit(u), limit(v))-.04, 'rose', .09)
            for i in range(51 if near else 0):
                z = 1.15 + i*4.12
                # Split the upper storeys at the step and clip each side separately.
                spans = [(a, split), (split, b)] if end and z > left[0][1]-2 else [(a, b)]
                for u, v in spans:
                    while u < v and limit(u) < z+1.64:
                        u += .2
                    while v > u and limit(v) < z+1.64:
                        v -= .2
                    if v-u > .25:
                        panel(u, v, z, z+1.64, 'rose', .055)
                        panel(u, v, z-.2, z, 'bronze', .055)
    return m


def fifteenth(near):
    """Two sloping glass blades, separated by a lower spine. Local u runs southeast."""
    m = Model(5213)
    peak = SITES['fifteenth'][2]
    def point(u, v, h):
        return (1001+(u-v)/sqrt(2), 1457+(u+v)/sqrt(2), h)

    # Clockwise in district XY, counterclockwise in Blender. Each end tapers
    # towards the top. The two high corners sit at opposite ends of the plan.
    blades = [
        [(-28,-4,166), (31.4,-6.3,peak), (31.4,-11.2,peak),
         (17.4,-16.05,182.5), (-13.7,-16.25,177), (-28,-12,166)],
        [(-30.8,12.1,178.8), (-16.7,17.1,177.5), (14.7,17.45,175),
         (28.65,12.8,169), (28.65,5,169), (-30.8,6.9,178.8)],
        [(-26.35,6.90,162), (27.05,5.19,162), (27.05,-6.32,162), (-26.35,-4.2,162)],
    ]
    for k, plan in enumerate(blades):
        color = ('blue', 'sky', 'smoke')[k]
        bottom = [point(u, v, .04 if k == 2 else 0) for u, v, h in plan]
        lid = [point(u, v, h) for u, v, h in plan]
        m.face('smoke', bottom[::-1])
        m.connect(bottom, lid, color)
        # Explicitly triangulate the non-planar folding roof.
        for i in range(1, len(lid)-1):
            m.face('silver', [lid[0], lid[i], lid[i+1]])
        for i, (u, v, h) in enumerate(plan):
            if (k == 0 and i == 0) or (k == 1 and i == 4):
                continue
            u2, v2, h2 = plan[(i+1) % len(plan)]
            length = dist((u, v), (u2, v2))
            def front(t, inset):
                return point(u+(u2-u)*t+(v-v2)*.072/length,
                             v+(v2-v)*t+(u2-u)*.072/length, (1-t)*h+t*h2-inset)
            # A silver silhouette rail follows each sloping parapet.
            m.face('aluminium', [front(0, .95), front(1, .95), front(1, 0), front(0, 0)])
            if near:
                n = max(1, round(length / 2.95))
                for j in range(n):
                    a, b = j/n, (j+.10)/n
                    m.face('aluminium', [(*front(a, 0)[:2], 0), (*front(b, 0)[:2], 0),
                                         front(b, .95), front(a, .95)])
    # Lidar resolves a higher roof deck between the two low end terraces.
    middle = [(-13.55, 6.47), (18.95, 5.61), (18.95, -5.76), (-13.55, -4.98)]
    roof = [point(u, v, 174) for u, v in middle]
    m.connect([point(u, v, 162) for u, v in middle], roof, 'smoke')
    m.face('silver', roof)
    if not near:
        m.colors = [{'silver': 'sky', 'aluminium': 'sky'}.get(c, c) for c in m.colors]
    return m


def seventeen(near):
    """707 17th Street, clipped plan, reflective upper and lower glass blocks."""
    m = Model(5223)
    corners = [(1603.9,1415.35), (1583.25,1436.3), (1583.17,1440.1), (1626.7,1483.4),
               (1630.45,1483.5), (1651.05,1462.65), (1651.2,1458.75), (1607.7,1415.5)]
    levels = [(0, None), (7, 'louver'), (81, 'smoke'), (85.6, 'louver'), (152, 'blue')]
    if near:
        for start, stop in ((7, 81), (85.6, 152)):
            for i in range(1, 18):
                z = start+i*(stop-start)/18
                levels.extend([(z-.28, 'smoke' if start == 7 else 'blue'), (z, 'slate')])
    for z, color in sorted(levels):
        ring = [(*xy, z) for xy in corners]
        if color is None:
            m.face('louver', ring[::-1])
        else:
            m.connect(prev, ring, color)
        prev = ring
    m.face('smoke', prev)
    roof = [(1638.4,1463.3), (1609.9,1434.95), (1602.65,1442.3), (1631.1,1470.6)]
    top = [(*p, SITES['seventeen'][2]) for p in roof]
    m.connect([(*p, 152) for p in roof], top, 'slate')
    m.face('silver', top)
    if not near:
        m.colors = [{'silver': 'blue', 'slate': 'louver'}.get(c, c) for c in m.colors]
    return m


if __name__ == '__main__':
    if not bpy.app.background:
        raise RuntimeError('Use background Blender')
    out = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise FileExistsError('Use an empty output folder')
    for name, make in zip(EAST, (wells, fifteenth, seventeen), strict=True):
        for lod in ('near', 'far'):
            near = lod == 'near'
            make(near).export(out / f'{name}_{lod}.glb', near)
