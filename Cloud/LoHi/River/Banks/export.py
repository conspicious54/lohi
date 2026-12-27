"""Create open terrain skins, a water sheet and removable stone groups in Blender 4.3."""
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
kit=json.loads((root/'Kit.json').read_text())
rows=kit['sections']
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
rng=random.Random(7153282)
def rgb(code):
    return tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))
def mix(a,b,t):
    return tuple((1-t)*x+t*y for x,y in zip(a,b))
def color(c,f):
    return tuple(min(1,x*f) for x in c)+(1,)
def item(name,verts,faces,tint,stone=False):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    assert not mesh.validate()
    mesh.calc_loop_triangles()
    assert all(t.area>1e-10 and (stone or t.normal.z>0) for t in mesh.loop_triangles)
    ob=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(ob)
    for p in mesh.polygons:
        p.use_smooth=not stone
    ob['datum']='Relative metres above modeled water'
    layer=mesh.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
    for k,shade in zip(layer.data,tint):
        k.color=shade
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    mat.diffuse_color=tint[len(tint)//2]
    nodes=mat.node_tree.nodes
    v=nodes.new('ShaderNodeVertexColor')
    v.layer_name=layer.name
    shader=nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value=.34 if name=='Platte water' else .87
    mat.node_tree.links.new(v.outputs['Color'],shader.inputs['Base Color'])
    mesh.materials.append(mat)
    print('HEALTH',name,len(verts),len(mesh.loop_triangles))
def height(u,d):
    # Smooth relief dies away at the wet edge. The outer shoulder is a design aid.
    noise=.045*math.sin(u*2+d*3)+.035*math.cos(u*1.45-d*4)+.10*math.sin(u*.11+d*.39)
    return (1.52+noise)*(1-math.exp(-d/3.9))
def surface(which):
    verts,faces,colors=[],[],[]
    prev=None
    for u,w,e,west,east in rows:
        curr=[]
        ds=([0,.018,.04,.075,.13,.21,.34,.5,.66,.79,.87,.925,.96,.982,1]
            if which==0 else [0,.04,.09,.17,.27,.39,.53,.69,.84,1])
        for i,t in enumerate(ds):
            if which==0:
                v=w+t*(e-w)
                z=0
                near=min(v-w,e-v)
                tone=mix(rgb('80ACA1'),rgb('2E7582'),1-math.exp(-near*.38))
                f=1+.019*math.sin(u*.82+t*27)+.027*math.sin(u*.17-t*33)
            else:
                width=west if which==1 else east
                if width==0 and i:
                    curr.append(curr[0])
                    continue
                d=width*t
                v=w-d if which==1 else e+d
                z=height(u,d)
                x=max(0,min(1,(d-.35)/1.9+.1*math.sin(.7*u)))
                tone=mix(rgb('927E60'),rgb('B5A576'),x)
                tone=mix(tone,rgb('72935B'),min(1,max(0,(d-1.25)/2.9+.18*math.sin(.21*u+d))))
                f=rng.uniform(.83,1.1)+.07*math.cos(u*.4+d)
            curr.append(len(verts))
            verts.append((u,-v,z))
            colors.append(color(tone,f))
        if prev:
            for a,b,c,d in zip(prev,prev[1:],curr[1:],curr):
                ids=list(dict.fromkeys((a,b,c,d)))
                if len(ids)>2:
                    if which==1:
                        ids.reverse()
                    faces.append(ids)
        prev=curr
    item(['Platte water','West bank','East bank'][which],verts,faces,colors)
for n in range(3):
    surface(n)
for lid in (1225,1226):
    verts,faces,colors=[],[],[]
    for u,v,r,d,k in kit['stones']:
        if k!=lid:
            continue
        z=height(u,d)-r*.12
        theta=rng.random()*math.tau
        sides=rng.choice((5,6,7))
        aspect=rng.uniform(.6,.92)
        depth=rng.uniform(.48,.97)
        shade=rgb(rng.choice(('937E69','756E64','9F9483','7C817B','6E695F','BEAA8E')))
        first=len(verts)
        for j,(scale,h) in enumerate(((.75,-.77),(1,.02),(.58,.8))):
            for i in range(sides):
                angle=math.tau*i/sides+rng.uniform(-.09,.09)
                length=scale*r*rng.uniform(.78,1)
                x,y=length*math.cos(angle),aspect*length*math.sin(angle)
                verts.append((u+math.cos(theta)*x-math.sin(theta)*y,
                    -v+math.sin(theta)*x+math.cos(theta)*y,z+depth*r*(h+rng.uniform(-.12,.12))))
                colors.append(color(shade,.82+.11*j))
        for j in range(2):
            for i in range(sides):
                a=first+j*sides+i
                b=first+j*sides+(i+1)%sides
                faces.append([a,b,b+sides,a+sides])
        faces.append(list(reversed(range(first,first+sides))))
        faces.append(list(range(first+2*sides,first+3*sides)))
    item('Riprap study '+str(lid),verts,faces,colors,stone=True)
dest=root/'Banks.glb'
if dest.exists():
    raise FileExistsError(dest)
bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',export_extras=True)
if '--render' in sys.argv:
    scene.world=bpy.data.worlds.new('Sky')
    scene.world.color=(.72,.82,.89)
    bpy.ops.object.light_add(type='SUN')
    sun=bpy.context.object
    sun.data.energy=3.9
    sun.data.angle=.115
    sun.rotation_euler=(.65,-.81,-.2)
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.max_bounces=2
    scene.cycles.use_denoising=False
    scene.render.resolution_x=1400
    scene.render.resolution_y=750
    scene.render.resolution_percentage=100
    focus=Vector((313,-249,1))
    delta=Vector((-18,42,28))
    cam.location=focus+delta
    cam.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=31
    scene.render.filepath=str(root/'Riprap.png')
    bpy.ops.render.render(write_still=True)
