"""Run after build.py with Blender 4.3 in background mode. All geometry is in Commons (U,-V,Z)."""
import bpy,json,math
from mathutils import Vector
from pathlib import Path
ROOT=Path(__file__).resolve().parent
data=json.loads((ROOT/'work/kit.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def material(col):
    m=bpy.data.materials.new(col)
    m.diffuse_color=tuple((int(col[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    m.roughness=.75
    return m
brick,stone,iron,glass,frame,trim,ground,asphalt,cream,sand,fog,warm=[material(c) for c in
 'A75438 D4B68D 3F514E 345664 93AEA8 EBCDA2 C3C9B6 657575 EEECE0 D9C2A6 B4C1BD C9AC91'.split()]
def new(name,faces,mats):
    v=[];idx={};polys=[]
    for ring,slot in faces:
        p=[]
        for k in ring:
            a=tuple(k)
            if a not in idx:idx[a]=len(v);v.append(a)
            p.append(idx[a])
        polys.append(p)
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(v,[],polys);mesh.update()
    assert not mesh.validate()
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
    for m in mats:mesh.materials.append(m)
    for f,(_,slot) in zip(mesh.polygons,faces):f.material_index=slot
    return obj
def p(x,y,z):return (x,-y,z)
def shell(m):
    h=m['h'];faces=[];hero=m['building']==28964
    for tri in m['roof']:
        faces.extend([([p(*pt,h) for pt in tri[::-1]],1),([p(*pt,0) for pt in tri],0)])
    for ring in m['rings']:
        for i,a in enumerate(ring):
            b=ring[i-1]
            faces.append(([p(*a,0),p(*b,0),p(*b,h),p(*a,h)],0))
    obj=new('Outline %s • %s'%(m['building'],m['oid']),faces,[brick if hero else [warm,sand,fog][m['oid']%3],iron if hero else cream])
    import bmesh
    bm=bmesh.new();bm.from_mesh(obj.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert abs(bm.calc_volume(signed=True)-m['area']*h)<.7
    bm.free()
    return obj
for m in data['buildings']:shell(m)
# Exact solid-only exchange. No glass, projected hardware, street or generated grade.
bpy.ops.export_scene.gltf(filepath=str(ROOT/'Platte.glb'),export_format='GLB',export_extras=True)
windows=[]
for m in data['buildings']:
    hero=m['building']==28964
    ring=m['rings'][0];h=m['h']
    for i,(x,y) in enumerate(ring):
        q,r=ring[i-1];L=math.hypot(q-x,r-y)
        if L<5 or h<5:continue
        dx,dy=(q-x)/L,(r-y)/L
        def quad(a,b,z,t,slot,depth):
            def at(u,w):return p(x+u*dx-depth*dy,y+u*dy+depth*dx,w)
            windows.append(([at(a,z),at(b,z),at(b,t),at(a,t)],slot))
        if hero:
            n=max(1,round(L/6.35));rows=1
            for z in (1.15,h-.9,h-1.6):quad(0,L,z,z+.32,1,.08)
        else:
            n=max(1,round(L/4));rows=max(1,round(h/3.4))
        for k in range(n):
            d=L/n;a=d*(k+.17);b=d*(k+.83)
            for j in range(rows):
                z,t=(2,h-3.3) if hero else ((j+.27)*h/rows,(j+.75)*h/rows)
                quad(a,b,z,t,0,.03)
                # Concept only. Place double doors on the center bay of the Platte-facing wall.
                if hero and y<162 and r<162 and k==n//2:
                    quad(a-.15,b+.15,.05,4.25,2,.12)
                    for lo,hi in [(a+.10,(a+b)/2-.075),((a+b)/2+.075,b-.10)]:
                        quad(lo,hi,.20,3.5,0,.14)
                        quad(lo,hi,1.7,1.85,1,.16)
                    quad(a-.6,b+.6,4.05,4.5,1,.15)
                if hero:
                    for u in (a,b):quad(u-.11,u+.11,z-.15,t+.15,1,.06)
                    for u in (a+(b-a)/3,b-(b-a)/3):quad(u-.05,u+.05,z,t,2,.04)
                    for c in range(1,8):
                        u=z+(t-z)*c/8
                        quad(a,b,u-.05,u+.05,2,.04)
                    for u in (z,t):quad(a-.23,b+.23,u-.14,u+.14,1,.1)
new('Indicative fenestration',windows,[glass,stone,frame])
new('Study ground',[([(-550,-430,-.08),(650,-430,-.08),(650,100,-.08),(-550,100,-.08)],0)],[ground])
for key,z,mat in [('roadfill',-.06,asphalt),('walkfill',-.04,cream)]:
    new(key,[([p(x,y,z) for x,y in ring[::-1]],0) for ring in data[key]],[mat])
scene.world=bpy.data.worlds.new('Sky')
scene.world.color=(.7,.79,.85)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=3.4;sun.data.angle=.12
sun.rotation_euler=(.6,-.44,-.12)
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=False;scene.cycles.max_bounces=2
scene.render.resolution_x=1500;scene.render.resolution_y=900;scene.render.resolution_percentage=100
def shoot(center,delta,size,name):
    cam.location=Vector(center)+Vector(delta);cam.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=size;scene.render.filepath=str(ROOT/(name+'.png'));bpy.ops.render.render(write_still=True)
shoot((-228,-208,4),(124,82,91),205,'Powerhouse')
