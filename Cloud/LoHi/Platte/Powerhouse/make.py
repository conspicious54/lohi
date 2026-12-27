"""Produce a measured body, reversible detail layers and matched study renders."""
import bpy, json, math, sys, bmesh
from pathlib import Path
from mathutils import Vector
from math import cos,sin,pi,hypot
R=Path(__file__).resolve().parent
data=json.loads((R.parent/'work/kit.json').read_text())
m=next(g for g in data['buildings'] if g['building']==28964)
assert m['oid']==2259806 and m['h']==19.5072
# The bay groups are keyed to this precise ring indexing. Do not silently
# transfer them to a refreshed dataset with different start points.
r=m['rings'][0]
anchors={0:[-222.057,160.195],9:[-229.1224,204.4882],13:[-228.3375,292.0903],
         22:[-272.5967,242.8007],38:[-222.0584,160.1045]}
assert len(r)==39 and all(r[k]==pt for k,pt in anchors.items())
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
def material(name,hex,rough=.72):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=tuple((int(hex[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    mat.roughness=rough
    return mat
ms=[material(n,c) for n,c in [
    ('Brick','A75438'),('Slate','3F514E'),('Glass','345664'),('Stone','D4B68D'),('Glazing bar','93AEA8'),
    ('Buff','D4B896'),('Red clay','9D4F38'),('Fired arch','713727'),('Iron','283537'),('Coping','E4CEAE'),
    ('Metal','63675F'),('Upper roof','D7DAD5'),('Roof light','708C92'),('Dark glass','263C46'),
    ('Flashing','8F988E'),('Pale glass','496473'),('Brick pier','AD6145'),('Low brick','804432'),
    ('Base','C7B594'),('Road','657575'),('Verge','EEECE0'),('Lawn','ABB099')]]
ms[2].roughness=.28;ms[12].roughness=.24
parts={}
def face(layer,slot,*pts):
    parts.setdefault(layer,[]).append((pts,slot))
def attach():
    out=[]
    for name,faces in parts.items():
        pts=[];polys=[];seen={};materials=sorted(set(slot for _,slot in faces))
        for coords,slot in faces:
            ids=[]
            for p in coords:
                xyz=tuple(round(float(u),5) for u in p)
                if xyz not in seen:seen[xyz]=len(pts);pts.append(xyz)
                ids.append(seen[xyz])
            assert len(set(ids))==len(ids),(name,coords)
            polys.append(ids)
        geo=bpy.data.meshes.new(name);geo.from_pydata(pts,[],polys);geo.update()
        assert not geo.validate()
        o=bpy.data.objects.new(name,geo);s.collection.objects.link(o);out.append(o)
        for j in materials:geo.materials.append(ms[j])
        for poly,(_,slot) in zip(geo.polygons,faces):
            poly.material_index=materials.index(slot)
            assert poly.area>1e-9,(name,poly.index)
    parts.clear()
    return out
def loc(x,y,z):
    return (x,-y,z)
def shell(H,tag,brick,roof):
    for tri in m['roof']:
        face(tag,roof,*[loc(*v,H) for v in tri[::-1]])
        face(tag,brick,*[loc(*v,0) for v in tri])
    for ring in m['rings']:
        for i,a in enumerate(ring):
            b=ring[i-1]
            face(tag,brick,loc(*a,0),loc(*b,0),loc(*b,H),loc(*a,H))
def frame(base,end):
    a,b=base;x,y=end;length=hypot(a-x,b-y)
    dx,dy=(x-a)/length,(b-y)/length
    def pt(t,z,d):return a+t*dx+dy*d,-b+t*dy-dx*d,z
    return pt,length
def rect(fn,layer,col,u,v,z,h,d):
    face(layer,col,fn(u,z,d),fn(v,z,d),fn(v,h,d),fn(u,h,d))
def facade(fn,group,mat,a,b,z,h,d,front=.01):
    rect(fn,group,mat,a,b,z,h,d)
    corners=[(a,z),(b,z),(b,h),(a,h)]
    for (i,j),(k,l) in zip(corners,corners[1:]+corners[:1]):
        face(group,mat,fn(i,j,front),fn(k,l,front),fn(k,l,d),fn(i,j,d))
    rect(fn,group,mat,b,a,z,h,front)
def baseline():
    h=m['h'];shell(h,'Prior body',0,1)
    ring=m['rings'][0]
    for i,A in enumerate(ring):
        P,L=frame(A,ring[i-1])
        if L<5:continue
        def q(a,b,z,t,col,d):rect(P,'Prior glazing',col,a,b,z,t,d)
        n=max(1,round(L/6.35))
        for z in (1.15,h-.9,h-1.6):q(0,L,z,z+.32,3,.08)
        for k in range(n):
            a=L/n*(k+.17);b=L/n*(k+.83);z=2;t=h-3.3
            q(a,b,z,t,2,.03)
            if A[1]<162 and ring[i-1][1]<162 and k==n//2:
                q(a-.15,b+.15,.05,4.25,4,.12)
                for lo,hi in [(a+.1,(a+b)/2-.075),((a+b)/2+.075,b-.10)]:
                    q(lo,hi,.2,3.5,2,.14);q(lo,hi,1.7,1.85,3,.16)
                q(a-.6,b+.6,4.05,4.5,3,.15)
            for u in (a,b):q(u-.11,u+.11,z-.15,t+.15,3,.06)
            for u in (a+(b-a)/3,b-(b-a)/3):q(u-.05,u+.05,z,t,4,.04)
            for c in range(1,8):
                u=z+(t-z)*c/8;q(a,b,u-.05,u+.05,4,.04)
            for u in (z,t):q(a-.23,b+.23,u-.14,u+.14,3,.1)
def arch(P,c,z,r,lo,shade):
    def v(R,angle,d):return P(c+R*cos(angle),z+R*sin(angle),d)
    def band(R,T,depth,mat,layer='Fanlight frames'):
        for i in range(16):
            u,w=i*pi/16,(i+1)*pi/16
            face(layer,mat,v(R,u,depth),v(T,u,depth),v(T,w,depth),v(R,w,depth))
    for i in range(16):
        a,b=i*pi/16,(i+1)*pi/16
        face('Glazing',shade,P(c,z,.045),v(r,a,.045),v(r,b,.045))
    band(r-.04,r+.05,.081,8)
    band(r+.05,r+.23,.113,7,'Archivolts')
    band(r+.23,r+.27,.14,16,'Archivolts')
    for i in range(1,16):
        a=i*pi/16
        face('Archivolts',6,v(r+.05,a,.117),v(r+.23,a,.117),v(r+.23,a+.012,.117),v(r+.05,a+.012,.117))
    band(.37*r,.37*r+.045,.084,8)
    for i in range(1,6):
        a=i*pi/6
        face('Fanlight frames',8,v(.37*r,a-.043,.085),v(r,a-.016,.085),v(r,a+.016,.085),v(.37*r,a+.043,.085))
    if lo is not None:
        rect(P,'Glazing',shade,c-r,c+r,lo,z,.045)
        for x in (c-r,c+r):facade(P,'Iron surrounds',8,x-.065,x+.065,lo,z,.078)
        for x in (c-r/2,c,c+r/2):rect(P,'Sashes',8,x-.023,x+.023,lo,z,.067)
        n=round((z-lo)/.86)
        for j in range(n):
            y=lo+(z-lo)*j/n;rect(P,'Sashes',8,c-r,c+r,y,y+.048,.068)
        facade(P,'Sills',5,c-r-.21,c+r+.21,lo-.19,lo,.19)
    else:facade(P,'Sills',5,c-r-.19,c+r+.19,z-.17,z,.17)
    rect(P,'Fanlight frames',8,c-r,c+r,z-.075,z+.075,.095)
def bays(a,b,n,style='pair'):
    P,L=frame(m['rings'][0][a],m['rings'][0][b])
    # Keep physical relief shallow on the sidewalk face. Retain at least
    # 0.75 m from the mapped centerline, checked against exported triangles.
    if style=='portal':
        wall=P
        P=lambda u,z,d:wall(u,z,d*.035)
    w=L/n
    for z,h,t,d in [(.02,.85,18,.13),(.85,1.1,9,.21),(1.1,1.47,17,.09),
                   (10.76,10.97,17,.135),(13.72,13.86,7,.16),(14.04,14.28,16,.22),(14.28,14.4,5,.28)]:
        intervals=[(.08,L-.08)]
        if style=='portal' and z<3:intervals=[(.08,L*.5-2.24),(L*.5+2.24,L-.08)]
        for start,end in intervals:
            facade(P,'Coursing',t,start,end,z,h,d,-.04)
    for k in range(n+1):
        c=max(.48,min(L-.48,k*w))
        facade(P,'Piers',16,c-.36,c+.36,1.1,14.02,.235,-.025)
        for z,mat in [(1.20,5),(10.68,17),(13.35,17),(13.72,5)]:facade(P,'Capitals',mat,c-.46,c+.46,z,z+.19,.28,.2)
    for k in range(n):
        c=(k+.5)*w
        if style=='portal' and k==n//2:
            facade(P,'Entry',8,c-2.23,c+2.23,.06,5.15,.18)
            for j in range(4):
                a=c-2.09+1.05*j;rect(P,'Entry',12,a,a+.95,.23,4.92,.192)
                rect(P,'Entry',8,a,a+.95,3.60,3.7,.21)
                facade(P,'Entry',5,a+.14,a+.18,1.05,1.76,.26,.18)
            facade(P,'Entry',8,c-2.56,c+2.56,5.13,5.39,.43,-.08)
            arch(P,c,8.32,1.55,5.83,2)
        elif style=='single':arch(P,c,8.47,1.55,2.17,2 if k%2 else 15)
        else:
            for j,dx in enumerate([-w*.191,w*.191]):
                arch(P,c+dx,8.55,min(1.18,w*.136),2.2,2 if (k+j)%3 else 15)
        arch(P,c,11.91,1.18,None,13)
def roof():
    ring=m['rings'][0]
    def rooflight(a,b,z):
        # Small gable and six frame subdivisions.
        def at(x,t,h):return (-245.0+.009*(t-205)+x,-t,h)
        for sign in [-1,1]:
            def panel(l,r,i,j,h,mat):
                def q(x,y):return at(x*sign,y,z+.34-.26*x+h)
                corners=[q(l,i),q(l,j),q(r,j),q(r,i)]
                face('Roof lights',mat,*(corners if sign>0 else corners[::-1]))
            panel(0,1.25,a,b,0,12)
            for j in range(7):
                t=a+j*(b-a)/6;panel(0,1.25,t-.04,t+.04,.016,8)
            for x in [0,.6,1.2]:panel(x,x+.046,a,b,.014,8)
            face('Roof lights',8,at(1.25*sign,a,z),at(1.25*sign,b,z),at(1.25*sign,b,z-.24),at(1.25*sign,a,z-.24))
        for t in [a,b]:
            face('Roof lights',10,at(-1.25,t,z-.22),at(1.25,t,z-.22),at(1.25,t,z),at(0,t,z+.34),at(-1.25,t,z))
    def pt(x,t,h):return (-245.0+.009*(t-205)+x,-t,h)
    def gable(a,b,x1,x2,height,kind):
        # Two wing roofs. The narrow projection over the return stays flat.
        mid=(x1+x2)/2;half=(x2-x1)/2
        def at(t,x,offset=0):return pt(x,t,height-abs(x-mid)*(height-14.4)/half+offset)
        for side in (-1,1):
            outside=mid+half*side
            bands=[mid,mid+5.5*side,outside] if not kind else [mid,outside]
            for i,(l,r) in enumerate(zip(bands,bands[1:])):
                corners=[at(a,l),at(b,l),at(b,r),at(a,r)]
                face('Roof cladding',11 if (kind or i==0) else 10,*(corners if side>0 else corners[::-1]))
            for j in range(1,round((b-a)/1.32)):
                t=a+j*1.32
                corners=[at(t,mid,.04),at(t+.054,mid,.04),at(t+.054,outside,.04),at(t,outside,.04)]
                face('Seams',14,*(corners if side>0 else corners[::-1]))
        for t in [a,b]:
            poly=[at(t,x1),at(t,mid),at(t,x2)]
            face('Gables',6,*(poly if t==a else poly[::-1]))
            for x in (x1,x2):
                face('Flashing',10,at(t,mid,.04),at(t,x,.04),at(t,x,-.23),at(t,mid,-.23))
    gable(160.47,204.46,-17.25,23.36,16.42,True)
    gable(204.51,292.10,-15.58,15.84,19.08,False)
    for v in (208.4,220.9,232.7,256.7,268.2,280.0):rooflight(v-2.48,v+2.48,19.15)
def after():
    shell(14.4,'Municipal outline 28964',6,10)
    bays(13,9,11);bays(14,13,4);bays(38,37,5,'portal')
    bays(37,32,5,'single');bays(2,0,4,'single')
    bays(26,24,4);bays(18,15,4)
    bays(22,20,2,'single')
    # The short return projects beyond the east wall.
    bays(4,3,1,'single')
    P,L=frame(m['rings'][0][3],m['rings'][0][2])
    Q,W=frame(m['rings'][0][5],m['rings'][0][4])
    for wall,l in [(P,L),(Q,W)]:
        for z,h in [(.05,1.05),(10.7,10.88),(14.15,14.39)]:
            facade(wall,'Return',5,.04,l-.04,z,h,.16,-.04)
        arch(wall,l*.5,8.5,1.07,2.2,13)
    for a,b in [(38,37),(14,13)]:
        P,L=frame(m['rings'][0][a],m['rings'][0][b])
        for i in range(9):
            x=L/2+(i-4)*.53
            facade(P,'Louver',8,x-.145,x+.145,14.61,15.77-abs(i-4)*.09,.21,-.65)
            for z in (14.80,14.99,15.18):
                rect(P,'Louver',10,x-.15,x+.15,z,z+.035,.23)
    roof()
def context():
    face('Context',21,(-550,-430,-.08),(650,-430,-.08),(650,100,-.08),(-550,100,-.08))
    for key,z,mat in [('roadfill',-.06,19),('walkfill',-.04,20)]:
        for tri in data[key]:face('Context',mat,*[loc(*a,z) for a in tri[::-1]])
    return attach()
baseline();before=attach()
after();hero=attach()
for obj in [before[0],hero[0]]:
    bm=bmesh.new();bm.from_mesh(obj.data)
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
    assert abs(bm.calc_volume(signed=True)/obj.dimensions.z-m['area'])<.10
    bm.free()
for o in hero:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(R/'Powerhouse.glb'),export_format='GLB',use_selection=True)
for o in hero:o.select_set(False)
context()
s.world=bpy.data.worlds.new('Sky');s.world.color=(.72,.80,.89)
bpy.ops.object.light_add(type='SUN');sun=bpy.context.object;sun.data.energy=3.1;sun.data.angle=.12
sun.rotation_euler=(-.48,.63,-.13)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO'
s.render.engine='CYCLES';s.cycles.samples=3 if "--draft" in sys.argv else 10;s.cycles.use_denoising=False;s.cycles.max_bounces=2
s.render.resolution_x=1600;s.render.resolution_y=930
s.render.resolution_percentage=45 if '--draft' in sys.argv else 100
s.render.threads_mode='FIXED';s.render.threads=2
report=dict(components=len(hero),faces=sum(len(o.data.polygons) for o in hero),cameras={})
for name,center,delta,width in [('Hall',(-242,-223,7),(135,81,59),163),('Portal',(-239,-170,8),(37,115,23),65)]:
    cam.location=Vector(center)+Vector(delta);cam.rotation_euler=(-Vector(delta)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=width
    for phase in ('Before','After'):
        for o in hero:o.hide_render=phase=='Before'
        for o in before:o.hide_render=phase!='Before'
        s.render.filepath=str(R/(name+phase+'.png'))
        bpy.context.view_layer.update()
        matrix=[[round(v,6) for v in r] for r in cam.matrix_world]
        if phase=='Before':report['cameras'][name]=[matrix,width]
        else:assert [matrix,width]==report['cameras'][name]
        if '--after-only' in sys.argv and phase=='Before':
            assert json.loads((R/'Matched.json').read_text())['cameras'][name]==[matrix,width]
            assert (R/(name+'Before.png')).exists()
            continue
        bpy.ops.render.render(write_still=True)
(R/'Matched.json').write_text(json.dumps(report,indent=2)+'\n')
