"""Illustrative Front Range riparian groups for the 16th Street study only."""
from collections import Counter
from math import cos, sin, tau, hypot
from random import Random
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def require(value, message):
    if not value:
        raise ValueError(message)


def plant(scene):
    """Add one independently removable vertex-coloured layer before GLB export."""
    require(scene.objects.get('Planting') is None, 'Planting already exists')
    bpy.context.view_layer.update()

    def points(ob):
        return [ob.matrix_world @ v.co for v in ob.data.vertices]

    def tree(name, flat=False):
        ob = scene.objects[name]
        verts = points(ob)
        if flat:
            for p in verts:
                p.z = 0
        return BVHTree.FromPolygons(verts, [list(f.vertices) for f in ob.data.loop_triangles],
                                    all_triangles=True)

    terrain = tree('Ground')
    trails = tree('Trails', True)
    water = tree('Water', True)
    span = [o for o in scene.objects if o.name.startswith('River16_')]
    require(len(span) == 9, 'Expected the nine bridge pieces')
    outer = max(abs(p.y) for o in span for p in points(o))
    require(outer < 5.9, 'Check revised bridge width')
    # The water mesh uses 25 cm sections from the same height and shore grid.
    edges = {}
    for p in points(scene.objects['Water']):
        row = round(4*p.y)
        a, b = edges.get(row, (100, -24))
        edges[row] = min(a, p.x), max(b, p.x)
    require(set(edges) == set(range(-164, 165)), 'Check water extent')
    rng = Random(160421)
    rand = rng.uniform
    vertices, faces, colors, sites = [], [], [], []
    counts = Counter()
    limits = [100., 100., 100., 100.]

    def root(x, y):
        hit = terrain.ray_cast((x, y, 30), (0, 0, -1))[0]
        require(hit is not None, 'Root outside study')
        return hit

    def vertex(p, tint, k):
        vertices.append(tuple(p))
        colors.extend([min(1., c*k) for c in tint] + [1.])
        return len(vertices)-1

    def shoot(a, b, ra, rb, tint):
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()
        v = axis.cross(u)
        f = len(vertices)
        for o, r, light in [(a, ra, .67), (b, rb, 1.1)]:
            for j in range(4):
                vertex(o+r*(cos(tau*j/4)*u+sin(tau*j/4)*v), tint, light)
        for j in range(4):
            i, k = f+j, f+(j+1)%4
            faces.extend([(i, k, k+4), (i, k+4, i+4)])
        faces.extend([(f,f+2,f+1), (f,f+3,f+2), (f+4,f+5,f+6), (f+4,f+6,f+7)])

    def head(o, r, h, tint):
        # Scattered oval sprays on the ends of red-brown willow stems.
        n = 6
        bottom = vertex(o-V((0,0,h*.84)), tint, .39)
        for j in range(2):
            for i in range(n):
                t = tau*(i+j*.42)/n
                rad = r*rand(.76,1.08)*(1-.21*j)
                vertex(o+V((rad*cos(t),rad*sin(t),h*(j*.82-.39+rand(-.1,.1)))),
                       tint, rand(.71,.95)+.26*j)
        top = vertex(o+V((0,0,h)), tint, 1.36)
        for i in range(n):
            a, b = bottom+1+i, bottom+1+(i+1)%n
            faces.extend([(bottom,b,a), (a,b,a+n), (b,b+n,a+n), (a+n,b+n,top)])

    def bush(x, y, r, h):
        base = root(x,y)
        base.z -= .066
        phase = rand(0,tau)
        bark = (.199,.082,.035)
        for k in range(8):
            a = phase+k*2.4
            width = rand(.29,.61)*r if k else .06*r
            tip = base + V((cos(a)*width,sin(a)*width,h*rand(.48,.78)))
            shoot(base, tip, .035*r, .013*r, bark)
            shade = rng.choice([(.089,.236,.105),(.161,.31,.118),(.197,.335,.141),
                                (.128,.288,.177),(.279,.378,.125)])
            head(tip, rand(.31,.48)*r, rand(.24,.4)*h, shade)
            if k%2 == 0:
                side = V((cos(a+.64),sin(a+.64),0))*.24*r
                head(tip+side-V((0,0,h*.13)), .27*r, .26*h, shade)

    def tuft(x, y, r, h, reed):
        phase = rand(0,tau)
        tint = rng.choice([(.237,.323,.065),(.267,.359,.112),(.322,.389,.105)] if reed
                          else [(.46,.376,.139),(.475,.45,.17),(.336,.357,.128)])
        for j in range(13 if reed else 10):
            a = phase+j*2.4
            axis = V((cos(a),sin(a),0))
            u = V((-axis.y,axis.x,0))
            b = V((x,y,0))+axis*rand(.04,.55)*r
            b = root(b.x,b.y)
            if b.z < .058:
                continue
            b.z -= .052
            center = b+axis*rand(.05,.18)*r+V((0,0,h*rand(.33,.56)))
            tip = center+axis*rand(.09,.38)*r+V((0,0,h*rand(.22,.58)))
            w = r*rand(.048,.097)
            first = vertex(b-u*w, tint, .41)
            vertex(b+u*w, tint, .54)
            vertex(center+u*w*.82, tint, .92)
            vertex(center-u*w*.82, tint, .82)
            vertex(tip, tint, rand(1.18,1.57))
            faces.extend([(first,first+1,first+2), (first,first+2,first+3), (first+3,first+2,first+4)])
            if reed and j%5 == 0:
                head(tip, .033, h*.108, (.41,.25,.087))

    def place(kind, x, y, radius, height):
        at = V((x,y,0))
        path = trails.find_nearest(at)[3]
        wet = water.find_nearest(at)[3]
        available = min(path-1.04, wet-.075, abs(y)-6.02, x+23.85, 99.85-x, 40.85-abs(y))
        r = min(radius, available/1.18)
        willow = kind == 'willow'
        if r < (.39 if willow else .185) or root(x,y).z < .096:
            return
        if any(hypot(x-a,y-b) < (r+c)*.63 for a,b,c in sites):
            return
        start, face0 = len(vertices), len(faces)
        if willow:
            bush(x,y,r,min(height,4.42*r))
        else:
            tuft(x,y,r,min(height,2.7*r),kind == 'reed')
        if start == len(vertices):
            return
        reach = max(hypot(u-x,v-y) for u,v,z in vertices[start:])
        # The convex disk contains every projected face, not just the root.
        margins = (path-reach, wet-reach, abs(y)-reach, abs(y)-reach-outer)
        require(margins[0] >= 1 and margins[1] > .01 and margins[2] >= 6 and margins[3] > .1, margins)
        require(min(z for u,v,z in vertices[start:]) > 0, 'Check water datum')
        require(all(-24<u<100 and -41<v<41 for u,v,z in vertices[start:]), 'Study bounds')
        if len(faces) > 49500:
            del vertices[start:]
            del faces[face0:]
            del colors[start*4:]
            return
        limits[:] = map(min, limits, margins)
        sites.append((x,y,r))
        counts[kind] += 1

    # Compose groups flanking each underpass. These are inferred planting locations.
    for x,y,r,h in [(17.54,-7.01,.83,2.88),(17.78,-8.28,.86,2.24),(10.19,-6.99,.9,2.46),(9.27,-7.84,1.13,2.89),(7.45,-9.16,1.32,2.43),
                    (13.55,7.87,1.1,2.61),(5.91,8.38,1.88,3.43),(11.72,14.88,1,2.4),
                    (59.81,6.95,.85,2.13),(58.31,7.93,1.55,2.67),(65.76,6.86,.68,1.7),(67.23,7.87,1.51,2.4),(55.83,9.21,1.71,3.22),
                    (59.28,-8.73,1.86,3.27),(68.25,-8.51,1.71,2.28),(57.07,-10.84,1.63,3.09)]:
        place('willow',x,y,r,h)
    for x,y,r,h in [(6.68,6.97,1.03,2.12),(4.15,10.21,1.89,3.14),(1.75,15.21,1.63,2.81),
                    (68.11,-7.56,1.21,1.76),(70.23,-11.21,1.69,3.19),(72.44,-13.3,1.87,3.47),
                    (60.98,-7.38,1.07,2.44),(57.05,-7.93,1.31,2.86)]:
        place('willow',x,y,r,h)
    for sign in (-1,1):
        for y in (8.6,13,18.6,23.7,29.1,34.3,37.8):
            w,e = edges[round(sign*y*4)]
            place('willow',e+rand(3.6,6.5),sign*y,rand(1.23,2.15),rand(2.1,3.85))
            place('willow',w-rand(1.25,1.78),sign*y,rand(.82,1.44),rand(1.65,2.68))
    for x,y in [(17.47,-9.56),(9.22,-7.62),(6.82,8.35),(13.11,7.37),
                (59.55,7.98),(66.02,7.32),(61.48,-8.12),(67.4,-7.94)]:
        for k in range(14):
            place('grass',x+rand(-1.42,1.42),y+rand(-1.64,1.64),rand(.35,.72),rand(.41,.9))
    for x,y in [(17.15,-6.66),(17.86,-8.35),(10,-6.86),(8.57,-7.42),
                (6.38,8.75),(13.62,6.91),(59.93,7.2),(58.90,8.37),
                (65.71,6.98),(60.78,-7.12),(68.53,-8.36),(69.03,-9.12)]:
        for _ in range(18):
            place('grass',x+rand(-1.22,1.22),y+rand(-1.12,1.12),rand(.29,.66),rand(.59,1.14))
    for k in range(77):
        side = k%2
        y0 = rng.choice((-1,1))*rand(7.1,39.65)
        setback = rand(.68,2.07) if not side else rand(1.15,3.76)
        reed = side and setback < 2.95
        for j in range(7):
            y = y0+rand(-1.3,1.3)
            x = edges[round(y*4)][side] + (2*side-1)*(setback+rand(-.59,.59))
            place('reed' if reed else 'grass',x,y,rand(.33,.73),rand(.62,1.31) if reed else rand(.47,.95))

    require(0 < len(faces) < 50000 and len(counts)==3, 'Planting budget or missing family')
    me = bpy.data.meshes.new('Planting')
    me.from_pydata(vertices, [], faces)
    me.update()
    require(not me.validate(), 'Invalid vegetation mesh')
    layer = me.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT')
    layer.data.foreach_set('color', colors)
    mat = bpy.data.materials.new('Riparian foliage')
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    vc = mat.node_tree.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Tint'
    mat.node_tree.links.new(vc.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = .91
    me.materials.append(mat)
    ob = bpy.data.objects.new('Planting', me)
    scene.collection.objects.link(ob)
    print('PLANTING',dict(counts),len(faces),'triangles. Horizontal lower bounds in metres: trails, water, |y|, bridge',limits)
    return ob
