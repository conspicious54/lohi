"""Illustrative landscape for evaluating the bridge. Kept outside the game export."""
import math, random
from math import sin,cos,pi,sqrt
import numpy as np
def build(env):
    globals().update(env)
    rng=random.Random(2712)
    ran=rng.uniform
    pick=rng.choice
    def col(h):
        return tuple(((h>>k&255)/255.)**2.2 for k in (16,8,0))
    def smooth(x):
        x=min(1,max(0,x))
        return x*x*(3-2*x)
    def offset(x):
        return max(-13.15,x)*.257+32*smooth((-x-70)/90)-45*smooth((x-72)/72)
    def trail(x,s):return 40.74045+max(0,x-24)*.21+32*smooth((-x-70)/90) if s>0 else -46.91+offset(x)*.9577
    def elev(x,y):
        # Project d = V - (333 - .257*max(U,-160)) in the Commons frame.
        d=-25-y+offset(x)
        z=-3.35+max(7.9*smooth((d+8)/24),8.23*smooth((-d-35)/26))
        outside=abs(y-offset(x))
        z+=smooth((outside-31)/9)*.05*(sin(x*.11)+cos(y*.43))
        z+=smooth((outside-48)/40)*(.85+.58*sin(.1*x)+.53*sin(.16*y)+.36*cos(.15*x+.08*y))
        # Keep the west underpass independent of the displaced elevation.
        z=z+(4.878-z)*(1-smooth((abs(y-trail(x,1))-2.4)/3))
        z=z+(4.55-z)*(1-smooth((abs(y-trail(x,-1))-2.6)/2))
        return z
    def batch():
        return [[],[],[]]
    def append(buf,pts,cells,color):
        points,faces,inks=buf;n=len(points)
        points.extend(pts)
        faces.extend([tuple(j+n for j in cell) for cell in cells])
        inks.extend([color]*len(pts))
    terrain=tint('Meadow  •  shore')
    noise_bump(terrain,3,.084,.5)
    def finish(name,buf,mat=terrain):
        pts,faces,colors=buf
        o=mesh(name,pts,faces,mat)
        attr=o.data.color_attributes.new(name='COLOR_0',type='FLOAT_COLOR',domain='POINT')
        attr.data.foreach_set('color',np.array([(*c,1.) for c in colors],dtype='f').ravel())
        return o
    def slab(buf,a,b,c,d,tone):append(buf,[a,b,c,d],[(0,1,2,3)],tone)
    bed=batch()
    for x in range(-228,148,2):
        for y in range(-165,164,2):
            q=[(i,j,elev(i,j)) for i,j in [(x,y),(x+2,y),(x+2,y+2),(x,y+2)]]
            z=sum(p[2] for p in q)*.25
            dirt=col(0x94836d); meadow=col(0x899243)
            k=smooth((z-2.45+.43*sin(.5*x+.89*y))/2.05)
            val=ran(.95,1.03)+.085*sin(x*.18+y*.32)+.065*sin(y*.53)
            slab(bed,*q,tuple(val*(s*(1-k)+t*k) for s,t in zip(dirt,meadow)))
    finish('Common ground  •  schematic contours',bed)
    path=batch()
    for s,w,h in [(1,2.37,4.998),(-1,2.5,4.649)]:
        for i in range(-160,121,2):
            def pt(x,d,height=h):return (x,trail(x,s)+d,height)
            for l,r,tone in [(-w,-w+.25,0xcac3b3),(-w+.25,w-.25,0xb3ab9d),(w-.25,w,0xcac3b3)]:
                slab(path,pt(i,l),pt(i+1.98,l),pt(i+1.98,r),pt(i,r),tuple(n*ran(.95,1.025) for n in col(tone)))
            slab(path,pt(i+1.98,-w),pt(i+2,-w),pt(i+2,w),pt(i+1.98,w),col(0x877a6a))
            for l in (-w,w):
                slab(path,pt(i,l),pt(i+2,l),pt(i+2,l,h-.3),pt(i,l,h-.3),col(0x81776c))
    finish('West and east paths  •  alignment guides',path)
    river=material('Platte  •  glacial green',col(0x2c696b),.21)
    noise_bump(river,1.27,.069,.48,(.72,2.34,1))
    p=river.node_tree.nodes['Principled BSDF']
    p.inputs['Metallic'].default_value=.15
    p.inputs['IOR'].default_value=1.333
    mesh('Water  •  project datum −19.20 m',[(-230,-130,0),(150,-130,0),(150,110,0),(-230,110,0)],[(0,1,2,3)],river)
    def stick(b,a,d,ra,rb,c,n=7):
        axis=Vector(d)-Vector(a);axis.normalize()
        e=axis.orthogonal().normalized();f=axis.cross(e)
        arr=[]
        for p,r in [(a,ra),(d,rb)]:
            for i in range(n):
                t=2*pi*i/n
                arr.append(tuple(Vector(p)+r*(cos(t)*e+sin(t)*f)))
        append(b,arr,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],c)
    def lump(buf,x,y,z,w,d,h,c,n=7):
        vertices=[(x,y,z-h)]
        for i in [-.62,0,.62]:
            for j in range(n):
                t=(j+i*.36)*2*pi/n
                f=ran(.78,1.18)*sqrt(1-i*i)
                vertices.append((x+w*f*cos(t),y+d*f*sin(t),z+h*(i+ran(-.125,.125))))
        vertices.append((x,y,z+h))
        faces=[]
        for j in range(n):
            a=1+j;b=1+(j+1)%n
            faces.extend([(0,b,a),(a+2*n,b+2*n,1+3*n)])
            for m in (0,n):
                faces.extend([(m+a,m+b,m+a+n),(m+b,m+b+n,m+a+n)])
        append(buf,vertices,faces,c)
    rocks=batch();grass=batch()
    stones=[col(i) for i in (0x736c60,0x998975,0x958878,0x706a63,0xafa18e,0x616566,0x78705d,0xada390)]
    for i in range(3500):
        x=ran(-157,125);sign=pick([-1,1])
        y=offset(x)+sign*(ran(18,29) if i<2700 else ran(12,22))
        z=elev(x,y);r=ran(.14,1.05)
        if z<-1.7:z=-r*ran(.4,1.4)
        lump(rocks,x,y,z-.17*r,r,ran(.45,1.1)*r,r*ran(.45,1.17),pick(stones),6)
    finish('Riprap  •  riverbank',rocks)
    greens=[col(h) for h in (0x69813c,0x969543,0xb9ae5b,0x76893b,0x4c6f34,0x97a346,0x658444)]
    for i in range(6500):
        x=ran(-138,120);s=pick([-1,1])
        y=offset(x)+s*ran(25,49)
        if abs(y-trail(x,s))<2.95 or abs(y-trail(x,-s))<3:continue
        z=elev(x,y)
        if z<.4 or (abs(x)<11 and abs(y)>39):continue
        a=ran(.13,.55)
        if i%5==0:
            lump(grass,x,y,z-.05,a*2,a*1.6,a*1.6,pick(greens),5)
            continue
        for j in range(10):
            t=j*2.397;u=cos(t);v=sin(t)
            H=ran(.45,1.65)*a;r=ran(.07,.53)*a
            X=x+u*r;Y=y+v*r
            append(grass,[(X,Y,z-.1),(X+.04*v,Y-.04*u,z-.1),(X+.5*H*u+.07,Y+.5*H*v,z+H)],[(0,1,2)],pick(greens))
    finish('Sedges and willow scrub',grass)
    leafmat=tint('Cottonwood  •  summer')
    leafmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.73
    def tree_proto(k):
        b=batch()
        wood=col(0x68513c)
        stick(b,(0,0,-.7),(.19,0,5.8),.28,.098,wood)
        shades=[[0x586e25,0x70862c,0x8e9d3e,0x536b30],[0x596a28,0x394c27,0x748337,0x82953f],[0x869738,0x69742b,0x9eab41,0xa0a33c],[0x748a43,0x4b6c37,0x657d36,0x899343]][k%4]
        for j in range(12):
            turn=2.3999*j+k
            z=3.1+j*.25;radius=(2.7-j*.13)*ran(.77,1.2)
            h=ran(1.75,3.75)
            m=(.17+.51*radius*cos(turn),.51*radius*sin(turn),z+.43*h)
            stick(b,(.14,0,z-1.2),m,.113,.074,wood)
            for k2 in [-1,1]:
                t=turn+.36*k2
                center=(.18+radius*cos(t),radius*sin(t),z+h+ran(-.32,.34))
                stick(b,m,center,.067,.018,wood,5)
                tone=col(pick(shades))
                for _ in range(11):
                    theta=ran(0,6.28);r=ran(.22,1.38)
                    xx=center[0]+cos(theta)*r;yy=center[1]+sin(theta)*r
                    zz=center[2]+ran(-.85,.92);a=ran(.51,1.25)
                    lump(b,xx,yy,zz,a,a*.94,a*1.05,tuple(t*ran(.78,1.28) for t in tone),5)
        return finish('Cottonwood canopy variant '+str(k),b,leafmat)
    prototypes=[tree_proto(k) for k in range(6)]
    anchors=[]
    for i in range(870):
        x=ran(-201,141);s=pick([-1,1])
        y=trail(x,s)+s*ran(5,75)
        if i<95:y=trail(x,s)-s*ran(5,10)
        if abs(x)<13 or (x>2 and (abs(y)<33 or x<76 and abs(y)<52)):continue
        if abs(y)>142 or abs(y-offset(x))<26:continue
        if x>6 and x<85 and -60<y<0:continue
        if any((x-X)**2+(y-Y)**2<42 for X,Y in anchors):continue
        anchors.append((x,y))
    for i,(x,y) in enumerate(anchors):
        o=prototypes[i] if i<len(prototypes) else link('Cottonwood',pick(prototypes).data)
        o.location=(x,y,elev(x,y)-.14)
        h=ran(.68,1.86)
        o.scale=(h,h,h*ran(.8,1.2))
        o.rotation_euler.z=ran(0,6.28)
    # Soft ridgelines give the review cameras a finite horizon.
    for i in range(3):
        ridges=batch()
        for j in range(300):
            def point(j,high):
                t=j*math.tau/300
                r=350+i*130
                return (cos(t)*r,sin(t)*r,(-22 if not high else
                      (18+13*i+8*sin(9*t+i)+3*cos(28*t)+ran(-4,4))))
            slab(ridges,point(j,0),point(j+1,0),point(j+1,1),point(j,1),
                 col([0x769297,0x99acaf,0xb6c6ce][i]))
        finish('Atmospheric horizon',ridges)
    for side,ys in [('west',[39.23,42.25]),('east',[-45.64,-48.67])]:
        for yy in ys:
            for xx in (-4.56,0,4.56):
                light=bpy.data.lights.new('Trail fill','AREA')
                light.energy=58
                light.shape='RECTANGLE'
                light.size=1.65
                light.size_y=.31
                light.color=(1.,.79,.58)
                obj=link('Portal '+side,light,studio)
                obj.location=(xx,yy,8.59)
                obj.rotation_euler.z=math.pi/2
    # Gradient for the horizon in ground-level review cameras.
    coord=wt.nodes.new('ShaderNodeTexCoord')
    sep=wt.nodes.new('ShaderNodeSeparateXYZ')
    ramp=wt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color=(1.65,1.91,2.0,1.)
    ramp.color_ramp.elements[1].color=(.28,.59,1.0,1.)
    ramp.color_ramp.elements[1].position=.4
    wt.links.new(coord.outputs['Normal'],sep.inputs[0])
    invert=wt.nodes.new('ShaderNodeMath')
    invert.operation='MULTIPLY'
    invert.inputs[1].default_value=-1
    wt.links.new(sep.outputs['Z'],invert.inputs[0])
    wt.links.new(invert.outputs[0],ramp.inputs[0])
    wt.links.new(ramp.outputs[0],bg.inputs['Color'])
    print('Context trees',len(anchors))
