"""Ball Arena exterior study. Run in headless Blender 4.3, see README.md."""

from math import cos, sin, pi, radians, isfinite
from pathlib import Path
import sys

import bpy

# City34 district metres, relative to the centre of the main roof's bounds.
CENTER = (147.849, 1281.161)
C, S = cos(radians(71.6)), sin(radians(71.6))
FT = 0.3048
GROUND = (5186 - 5180) * FT
APEX = 137 * FT
# Linear base colours. The glass is opaque for long-distance rendering.
COLORS = {
    "silver": (0.59, 0.63, 0.66),
    "steel": (0.055, 0.081, 0.094),
    "oxide": (0.35, 0.073, 0.048),
    "precast": (0.69, 0.46, 0.34),
    "glass": (0.054, 0.16, 0.19),
    "plant": (0.29, 0.30, 0.29),
}


def world(u, v, z):
    """Plan axes point SSE and WSW. Blender's second axis points north."""
    return CENTER[0] + C*u - S*v, -CENTER[1] - S*u - C*v, GROUND + z


class Shell:
    """Loft closed rings. Each level supplies the finish of the band below it."""

    def __init__(self):
        self.vertices = []
        self.faces = []
        self.finishes = []

    def loft(self, outline, levels, pivots=None, lid="plant"):
        n = len(outline)
        area = sum(u*y - v*x for (u, v), (x, y) in zip(outline, outline[1:] + outline[:1]))
        # Negating district south reverses winding. Make top loops CCW in Blender.
        if pivots is None:
            pivots = [(0, 0)] * n
        if area > 0:
            outline = outline[::-1]
            pivots = pivots[::-1]
        for index, (height, scale, finish) in enumerate(levels):
            ring = list(range(len(self.vertices), len(self.vertices) + n))
            for (x, y), pivot in zip(outline, pivots, strict=True):
                u = pivot[0] + (x - pivot[0])*scale
                v = pivot[1] + (y - pivot[1])*scale
                self.vertices.append(world(u, v, height))
            if index == 0:
                self.faces.append(ring[::-1])
                self.finishes.append("steel")
            else:
                for i, current in enumerate(ring):
                    j = (i + 1) % n
                    self.faces.append([previous[i], previous[j], ring[j], current])
                    self.finishes.append(finish)
            previous = ring
        self.faces.append(ring)
        self.finishes.append(lid)

    def mass(self, plan, top, finish, base=0.03):
        self.loft(plan, [(base, 1, None), (top, 1, finish)])

    def object(self, name, near):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        # Share two pairs of visually similar finishes in the distance.
        aliases = {} if near else {"glass": "steel", "precast": "plant"}
        finishes = [aliases.get(f, f) for f in self.finishes]
        slots = {}
        for finish in dict.fromkeys(finishes):
            mat = bpy.data.materials.new(name + "_" + finish)
            color = COLORS[finish]
            if not near and finish == "plant":
                color = (.48, .39, .33)
            mat.diffuse_color = (*color, 1)
            mat.use_backface_culling = True
            slots[finish] = len(mesh.materials)
            mesh.materials.append(mat)
        for poly, finish in zip(mesh.polygons, finishes, strict=True):
            poly.material_index = slots[finish]
            poly.use_smooth = finish == "silver"
        if mesh.validate():
            raise ValueError("Invalid generated mesh")
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        return obj


def main_roof(shell, near):
    # Two half-ellipses separated by straight flanks. The projecting NE bay
    # is separate, so the curved end itself stops at v=-70.8.
    steps = 24 if near else 10
    plan, pivots = [], []
    for end in (1, -1):
        for j in range(steps + 1):
            a = j*pi/steps
            plan.append((end*56.2*cos(a), 2.8 + end*(18.2 + 55.4*sin(a))))
            pivots.append((0, 2.8 + end*18.2))
    levels = [(0, .949, None)]
    if near:
        levels += [(4.5, .949, "plant"), (8, .949, "glass"),
                   (23, .949, "oxide"), (23.3, .949, "precast")]
    levels += [(30.8, .949, "oxide"), (31.8, 1, "steel"), (32.65, 1, "steel")]
    # USGS 3DEP profile has a 36 m flat ridge. Shrink the two ends around
    # separate centres to maintain the ridge as the roof rolls down.
    for ratio in ([.84, .67, .49, .31, .15] if near else [.75, .5, .25]):
        levels.append((APEX - (APEX - 32.65)*ratio**2, ratio, "silver"))
    levels.append((APEX, .064, "silver"))
    shell.loft(plan, levels, pivots, "silver")


def north(shell, near):
    # Distinct 115 ft service wing and two raised volumes on the LoHi side.
    plant = [(-78, -25), (-83, -4), (-81.5, 14), (-71, 14),
             (-71, 18), (-52, 18), (-52, -27)]
    levels = [(.04, 1, None)]
    if near:
        levels += [(7.9, 1, "plant"), (24, 1, "oxide"),
                   (25.5, 1, "steel"), (34.3, 1, "plant")]
    levels.append((115*FT, 1, "steel" if near else "plant"))
    shell.loft(plant, levels)
    shell.mass([(-77.6, -20), (-66, -25.5), (-65, -11), (-67, -6),
                (-77.6, -10.3)], 130*FT - (.3 if near else 0), "plant", 34.8)
    shell.mass([(-71.7, 17), (-55, 17), (-55, 25), (-62, 25),
                (-62, 22), (-71.7, 22)], 128*FT, "plant", 0.05)
    shell.mass([(-78, -25), (-70, -40.5), (-47, -40), (-50, -24)], 86*FT, "oxide")
    shell.mass([(-66, 21.9), (-56, 21.9), (-51, 34), (-62, 34)], 100*FT, "glass")
    # Low annex at the north-east corner, connected by a stepped plinth.
    shell.mass([(-105, -73), (-105, -114.6), (-79, -128.7), (-50.5, -77),
                (-69, -61.7), (-71, -73)], 23*FT, "precast", .06)
    shell.mass([(-96, -26), (-71, -62), (-49, -78), (-34, -47),
                (-61, -3), (-90, -5)], 24*FT, "plant", .07)
    if near:
        shell.mass([(-85, -3), (-83, -22), (-74, -40.5),
                    (-68, -37), (-79, -4)], 50*FT, "precast", 7)
        shell.mass([(-56, -35), (-42, -58), (-30, -65),
                    (-27, -52), (-46, -27)], 86*FT - .08, "precast", 6)
        for v in (-19, -16, -13):
            shell.mass([(-77, v), (-68, v), (-68, v+.6), (-77, v+.6)],
                       130*FT, "steel", 39.2)


def concourses(shell, near):
    # Peach precast sweep around the WSW end with glass ribbons.
    n = 20 if near else 7
    sweep = [(58.8*cos(a), 23 + 56.4*sin(a))
             for a in (radians(37 + i*132/n) for i in range(n+1))]
    levels = [(.08, 1, None)]
    if near:
        levels += [(5, 1, "plant"), (7.8, 1, "glass"), (8, 1, "steel"),
                   (14, 1, "precast"), (15.8, 1, "glass"), (16, 1, "steel")]
    shell.loft(sweep + [(0, 23)], levels + [(79*FT, 1, "precast")])
    # Angled glass lobby and projecting entrance at opposite ends of the arc.
    shell.mass([(50, 42), (48, -42), (57, -38), (69, 2),
                (90, 44.6), (59, 44.6)], 84*FT, "glass", .09)
    shell.mass([(12, -65), (22.4, -88.6), (39, -62), (36, -48)], 81*FT, "glass", .1)
    shell.mass([(-34, -69), (-32, -76), (-11, -67), (-24, -56)], 7.7, "plant", .11)
    count = 18 if near else 6
    arc = [(75.6*cos(a), 1 + 74.5*sin(a))
           for a in (radians(-62 + i*72/count) for i in range(count+1))]
    shell.mass(arc + [(40, 0)], 21.95 if near else 74*FT, "steel" if near else "precast", .12)
    if near:
        # Light piers between dark glazed bays, with a shallow steel cornice.
        for p, q in zip(arc, arc[1:]):
            x, y = p
            dx, dy = (q[0]-x)*.73, (q[1]-y)*.73
            shell.mass([(x+1, y), (x+dx+1, y+dy), (x+dx-1, y+dy+1),
                        (x-1, y+1)], 21.8, "precast", 1)
        shell.mass([(u*1.02, v*1.02) for u, v in arc] + [(40, 0)], 74*FT, "steel", 21.9)
        for i in range(7):
            # Full-height mullions accent the side of the glazed wedge.
            x, y = 70 + i*2.75, 4 + i*5.58
            shell.mass([(x-.45, y), (x+.32, y), (x+.53, y+.48),
                        (x-.2, y+.48)], 25.45, "steel", .15)
        for u in (62, 67, 72, 77, 82, 87):
            shell.mass([(u-1, 44), (u, 44), (u+1, 46.4), (u, 46.4)], 84*FT - .12, "steel", .13)
        shell.mass([(61, 44.3), (89, 44.3), (91, 48.7), (63, 48.7)], 20*FT, "steel", 5.6)
        shell.mass([(65, -35), (69, -39), (78, -20), (80, -5), (75, -5)],
                   16*FT, "plant", 4.4)
        shell.mass([(-37, 68), (-14, 77), (12, 78), (13, 83), (-15, 81),
                    (-37, 71)], 49*FT, "steel", 14.3)


def verify(mesh, near):
    mesh.calc_loop_triangles()
    triangles = mesh.loop_triangles
    if not 0 < len(triangles) <= (5000 if near else 600):
        raise ValueError(f"Triangle budget exceeded ({len(triangles)})")
    if any(t.area < 1e-6 or not isfinite(t.area) for t in triangles):
        raise ValueError("Invalid triangle")
    points = [v.co for v in mesh.vertices]
    if abs(min(p.z for p in points) - GROUND) > .001 or abs(max(p.z for p in points) - GROUND - APEX) > .001:
        raise ValueError("Height drift")
    ridge = [p for p in points if abs(p.z - GROUND - APEX) < .001]
    if (abs(sum(p.x for p in ridge) / len(ridge) - world(0, 2.8, APEX)[0]) > .01
            or abs(sum(p.y for p in ridge) / len(ridge) - world(0, 2.8, APEX)[1]) > .01):
        raise ValueError("Roof centre moved")
    if any(not (65 < p.x < 246 and 1144 < -p.y < 1384) for p in points):
        raise ValueError("District placement drift")
    keys = {tuple(sorted(tuple(points[i]) for i in t.vertices)) for t in triangles}
    if len(keys) != len(triangles):
        raise ValueError("Duplicate triangle")
    return len(triangles)


def bake(output, near):
    name = "arena_near" if near else "arena_far"
    shell = Shell()
    main_roof(shell, near)
    north(shell, near)
    concourses(shell, near)
    obj = shell.object(name, near)
    count = verify(obj.data, near)
    path = str(output / (name + ".glb"))
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True,
                              export_yup=True, export_animations=False)
    bpy.ops.import_scene.gltf(filepath=path)
    imported, = bpy.context.selected_objects
    if imported == obj or verify(imported.data, near) != count:
        raise ValueError("Round trip mismatch")
    print(f"{name}: {count} triangles, {len(imported.data.materials)} materials")


if __name__ == "__main__":
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError("Choose an empty directory")
    bake(output, True)
    bake(output, False)
