"""Blender 4.3.2. Join source exports in a local, disposable review frame."""
from pathlib import Path
import json
import math
import sys
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from plant import plant

folder, bridge, canopy = map(Path, sys.argv[sys.argv.index('--')+1:])
fit = json.loads((folder/'fit.json').read_text())
probes = json.loads((folder/'probes.json').read_text())
Z = fit['deck_m']-fit['water_proxy_m']
yaw = math.radians(45.138)
project = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((-190.4234, 396.2204, Z))
uv = project @ Matrix.Translation((.402,-205.975,-Z)) @ Matrix.Rotation(math.pi/4, 4, 'Z')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = np.random.default_rng(503)
out = folder/'Crossing16.glb'
if out.exists():
    raise FileExistsError(out)


def load(path):
    old = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return sorted(set(scene.objects)-old, key=lambda ob: ob.name)


def surface(name, xyz, faces, colors, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(xyz.reshape(-1,3).tolist(), [], faces)
    me.update()
    assert not me.validate()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    layer = me.color_attributes.new(name='Tint', type='FLOAT_COLOR', domain='POINT')
    colors = np.broadcast_to(colors, xyz.shape).reshape(-1,3)
    rgba = np.column_stack((np.clip(colors,0,1), np.ones(len(colors)))).astype('f')
    layer.data.foreach_set('color', rgba.ravel())
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get('Principled BSDF')
    vc = nodes.new('ShaderNodeVertexColor')
    vc.layer_name = layer.name
    mat.node_tree.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .31 if name == 'Water' else .89
    me.materials.append(mat)
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons),dtype=bool))
    return ob


def sheet(name, x, y, z, colors):
    ids = np.arange(x.size).reshape(x.shape)
    pts = np.stack((x, y, z), axis=-1)
    faces = np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]), axis=-1)
    f = faces.reshape(-1,4)
    return surface(name, pts, np.vstack([f[:,[0,1,2]],f[:,[0,2,3]]]).tolist(), colors)


src = np.load(folder/'ground.npz')
grid = src['height']
lo, hi, span = src['limits']
n, m = grid.shape
w, e = src['shore'][:,:,None]
sx, ty = np.meshgrid(np.linspace(lo, hi, m), np.linspace(-span, span, n))


def ground(s, t):
    i, j = np.clip((s-lo)*4,0,m-1.0001), np.clip((t+span)*4,0,n-1.0001)
    a, b = np.floor(i).astype(int), np.floor(j).astype(int)
    u, v = i-a, j-b
    return ((1-np.maximum(u,v))*grid[b,a]+np.minimum(u,v)*grid[b+1,a+1]
            + np.maximum(0.,u-v)*grid[b,a+1]+np.maximum(0.,v-u)*grid[b+1,a])


def tint(s, t, near, land):
    d = np.clip(near/3.6,0,1)[...,None]
    if land:
        dry = np.array([.22,.336,.115])
        k = np.clip(np.abs(np.gradient(grid,axis=1))*5,0,.65)[...,None]
        dry = dry*(1-k)+np.array([.108,.193,.074])*k
        result = dry*d + np.array([.32,.255,.159])*(1-d)
        value = 1+.063*np.sin(.77*s+.34*t)+.064*np.cos(.5*t+.245*s)
    else:
        result = np.array([.038,.189,.227])*d + np.array([.141,.361,.322])*(1-d)
        value = 1+.047*np.sin(5*s+2*t)+.022*np.cos(t*4.2+s*8.4)
    return result*(value+rng.uniform(-.047,.047,s.shape))[...,None]


soil = sheet('Ground',sx,ty,grid,tint(sx,ty,np.maximum(w-sx,sx-e),True))
r = np.linspace(0,1,105)[None,:]
x = w + (e-w)*r
y = np.broadcast_to(ty[:,:1], x.shape)
water = sheet('Water',x,y,np.zeros_like(x),tint(x,y,np.minimum(x-w,e-x),False))
triangles = src['tris']
points, ids = np.unique(triangles.reshape(-1,2), axis=0, return_inverse=True)
paving = surface('Trails', np.column_stack((points,ground(*points.T)+.04)), ids.reshape(-1,3).tolist(),
                 np.array([.61,.525,.395]))

trees = []
tree_frame = uv @ Matrix.Translation((220,-335,0))
for tree in load(canopy):
    M = tree_frame @ tree.matrix_world
    x,y,_ = M.translation
    if lo+1 < x < hi-1 and abs(y) < span-1:
        M.translation.z = float(ground(x,y))-.035
        tree.matrix_world = M
        trees.append(tree)
    else:
        bpy.data.objects.remove(tree, do_unlink=True)
deck = load(bridge)
assert len(deck)==9
for ob in deck:
    ob.matrix_world = project @ ob.matrix_world
bpy.context.view_layer.update()
plant(scene)
bpy.ops.export_scene.gltf(filepath=str(out), export_extras=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
objects = load(out)
bpy.context.view_layer.update()
deck = [o for o in objects if o.name.startswith('River16_')]
assert len(deck)==9 and len(objects)==13+len(trees)


def bvh(objects):
    verts, faces = [], []
    for ob in objects:
        start = len(verts)
        me = ob.data
        verts.extend(ob.matrix_world @ p.co for p in me.vertices)
        faces.extend([start+i for i in t.vertices] for t in me.loop_triangles)
    return BVHTree.FromPolygons(verts, faces, all_triangles=True)


walk = bvh([scene.objects['Trails']])
ground_mesh = bvh([scene.objects['Ground']])
structure = bvh(deck)
obstacles = bvh([o for o in objects if o.name.startswith(('Planting','Tree ','River16_'))])
channel = bvh([scene.objects['Water']])
audit = dict(tree_sites=len(trees), deck_above_proxy_m=Z,
             meshes=len(objects), triangles=sum(len(o.data.loop_triangles) for o in objects))
down, up = (0,0,-1), (0,0,1)
for name, samples in probes.items():
    gaps, floors = [], []
    for x,y,z in samples:
        h = walk.ray_cast((x,y,15),down)[0]
        ground_z = ground_mesh.ray_cast((x,y,15),down)[0].z
        assert h and h.z > ground_z and abs(h.z-z)<.065, (name,x,y,z,h,ground_z)
        floors.append(h.z)
        hit = obstacles.ray_cast(h,up)[3]
        if abs(y) < 1.6:
            assert hit is not None
        if hit is not None:
            gaps.append(hit)
    audit[name] = dict(path_rays=len(samples), covered=len(gaps), minimum_gap_m=min(gaps),
                       below_2_5_m=sum(g<2.5 for g in gaps),
                       largest_step_m=float(abs(np.diff(np.reshape(floors,(-1,5)),axis=0)).max()))
    assert min(gaps) > 2.2
# Take cross sections past the paired piers. These probe air only.
free, blocked = [], []
for y in np.arange(-8.,8.01,.125):
    for x in np.arange(29.,40.01,.125):
        h = channel.ray_cast((x,y,1),down)[0]
        assert h and abs(h.z)<.002
        overhead = obstacles.ray_cast((x,y,-.01),up)[3]
        if overhead is not None and overhead < 2.01:
            blocked.append((x,y))
        elif abs(y)<1.501:
            free.append((x,y))
assert blocked and min(abs(y) for x,y in blocked)>1.5 and len(free)==25*89
audit['water'] = dict(clear_central_rays=len(free), other_blocked_rays=len(blocked),
                      closest_blocked_offset_m=min(abs(y) for x,y in blocked))
# Include both outer landing joins in the upper walk check.
upper = []
# Follow the flared centerlines through the first bend of 225. Densify
# each transition down to one millimetre on either side of the joint.
mouths = np.array([-10., 0., 73.7616, 80.79392])
near = mouths[:,None]+np.array([-.075,-.015,-.001,.001,.015,.075])
xs = np.sort(np.r_[np.linspace(-13.011,84.011,777), near.ravel()])
for x in xs:
    center = np.interp(x, [-13.,-10.,0.,73.7616,80.79392,81.583,82.759,84.154],
                       [.0096,.03921,0.,0.,.20507,.26226,.40998,.622])
    for y in center+np.linspace(-1.25,1.25,11):
        hit = structure.ray_cast((x,y,Z+2.2),down)[0]
        h = walk.ray_cast((x,y,Z+2.2),down)[0]
        assert hit or h, (x,y)
        top = max(v.z for v in (hit,h) if v is not None)
        assert abs(top-Z)<.2,(x,y,top)
        upper.append(top)
audit['upper_rays'] = len(upper)
audit['largest_upper_step_m'] = float(abs(np.diff(np.reshape(upper,(-1,11)),axis=0)).max())
assert audit['largest_upper_step_m'] < .052
print('CROSSING',json.dumps(audit))
(folder/'checks.json').write_text(json.dumps(audit,indent=2)+'\n')
