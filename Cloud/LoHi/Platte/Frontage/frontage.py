"""Reversible Platte frontage proposal. Pure Python geometry in Commons U, -V, Z."""
import math
import json
from pathlib import Path

# OID, building ID, height, edge count, anchor at start of front wall, body material.
PROFILES = {
    2298968: (32722, 14.9352, 12, (-130.9802, 135.9696), 'umber'),
    2307344: (34092, 13.4112, 18, (-70.1669, 135.7072), 'rust'),
    2309237: (35850, 25.908, 11, (12.0661, 135.3388), 'iron'),
    2309236: (35850, 18.8976, 8, (20.8483, 135.2964), 'terracotta'),
}
# Start and end indices follow the exterior in Blender coordinates.
WALLS = {
    2298968: [(11,10,'corner'),(0,11,'corner'),(1,0,'corner'),(10,9,'corner')],
    2307344: [(3,2,'row'),(4,3,'store'),(2,1,'works')],
    2309237: [(5,4,'lantern'),(8,7,'lantern'),(7,6,'lantern')],
    2309236: [(1,0,'office'),(0,7,'office')],
}
PALETTE = dict(umber='935746',rust='9F5140',terracotta='B56348',clay='C77B56',ember='824738',
               shadow='4F3028',charcoal='242C33',iron='39404A',steel='536271',copper='548684',
               gold='D9A65A',mortar='CD9B77',limestone='E7CC9E',plaster='DAB788',tile='ECDDBF',
               trim='A68D72',birch='C69966',glass='345461',mid='456571',sky='6B93A2',deep='243742',
               glow='B28349',teal='216264',fabric='984437',canvas='F7E3C4',white='FCF5E2',
               graphite='52606B',roof='9A9590',street='656B70',ground='B6B3A6',walk='DFDBCC',
               warm='C9AC91',sand='D9C2A6',fog='B4C1BD',plain='EEECE0')

def selected(kit):
    found = {m['oid']:m for m in kit['buildings'] if m['oid'] in PROFILES}
    assert len(found)==4 and len(kit['buildings'])==37
    for key, m in found.items():
        ident,h,n,anchor,_=PROFILES[key]
        p=m['rings'][0]
        assert (m['building'],m['h'],len(p),tuple(p[WALLS[key][0][0]]))==(ident,h,n,anchor)
    return found

def geo(x,v,z):
    return x,-v,z

def shell(m, before):
    h=m['h']
    wall=['warm','sand','fog'][m['oid']%3] if before else PROFILES[m['oid']][-1]
    faces=[]
    for tri in m['roof']:
        faces.append(('plain' if before else 'roof',[geo(*pt,h) for pt in tri[::-1]]))
        faces.append((wall,[geo(*pt,0) for pt in tri]))
    for ring in m['rings']:
        for i,a in enumerate(ring):
            b=ring[i-1]
            faces.append((wall,[geo(*a,0),geo(*b,0),geo(*b,h),geo(*a,h)]))
    return faces

class Wall:
    def __init__(self,m,i,j,parts):
        ring=m['rings'][0]
        self.a,self.v=ring[i]
        x,y=ring[j]
        self.h=m['h']
        self.length=math.hypot(x-self.a,y-self.v)
        self.dx,self.dy=(x-self.a)/self.length,(self.v-y)/self.length
        self.parts=parts
    def pt(self,t,z,d):
        assert -.001 <= t <= self.length+.001 and -.001 <= z <= self.h+.001
        assert 0 < d <= (.62 if z >= 2.8 else .28)
        return self.a+t*self.dx+d*self.dy,-self.v+t*self.dy-d*self.dx,z
    def face(self,group,color,pts):
        self.parts.setdefault(group,[]).append((color,pts))
    def prism(self,group,color,points,d,back=.006):
        assert d>back
        front=[self.pt(x,z,d) for x,z in points]
        rear=[self.pt(x,z,back) for x,z in points]
        self.face(group,color,front)
        self.face(group,color,rear[::-1])
        for i,q in enumerate(front):
            self.face(group,color,[rear[i-1],rear[i],q,front[i-1]])
    def box(self,group,color,a,b,z,t,d,back=.006):
        assert a<b and z<t,(a,b,z,t)
        self.prism(group,color,[(a,z),(b,z),(b,t),(a,t)],d,back)
    def window(self,a,b,z,t,n,seed,bar='charcoal',door=False,high=False):
        # Scaled solid frames over inset panels. No cuts in the survey shell.
        B=self.box
        mid=(a+b)/2
        layer='Storefronts' if z<.8 else 'Upper glazing'
        B(layer,bar,a,b,z,t,.113,.015)
        gap=.052 if not door else .082
        w=(b-a-gap)/n
        transom=t-min((t-z)*.29,.72)
        for k in range(n):
            x=a+k*w+gap
            y=x+w-gap
            choice=['glass','mid','deep','glass','mid'][(seed*3+k//2)%5]
            if door:choice='deep'
            B(layer,choice,x,y,z+.082,transom-.025,.128,.111)
            B(layer,'sky' if high else 'mid',x,y,transom+.03,t-.061,.128,.111)
            if not high and z>1 and (seed*7+k)%6==2:
                stop=transom-.21-.145*(seed%3)
                B(layer,'trim',x+.02,y-.02,stop,transom-.025,.134,.128)
                B(layer,'plaster',x+.02,y-.02,stop-.041,stop,.137,.116)
            if high and (k+seed)%3==1:
                B(layer,'steel',x,y,transom-.27,transom-.035,.132,.128)
            if door:
                u=y-.105 if not k else x+.105
                B(layer,'gold',u-.018,u+.018,.88,1.45,.202,.124)
                B(layer,'iron',x,y,z+.03,z+.17,.144,.128)
        if not door and not high:
            B('Masonry','limestone',a-.072,b+.072,z-.105,z+.015,.206,.05)
        if high:
            B(layer,'iron',a,b,z,z+.102,.186,.107)
    def arch(self,x,z,w):
        r=w*.5
        rise=.43
        # A shallow segmental opening with separate radial lintel stones.
        def curve(i,outer):
            u=math.pi*i/12
            return x+(r+outer)*math.cos(u),z+(rise+outer)*math.sin(u)
        self.prism('Upper glazing','deep',[curve(i,0) for i in range(13)],.102,.012)
        for k in range(12):
            self.prism('Masonry','clay' if k%3 else 'mortar',
                       [curve(k+.014,0),curve(k+.014,.175),curve(k+.986,.175),curve(k+.986,0)],.18,.055)
        self.box('Masonry','limestone',x-.081,x+.081,z+.34,z+.67,.204,.11)
    def shade(self,a,b,z,tint):
        # The small pitched hood remains above the walking plane.
        self.box('Canopies','iron',a,b,z+.14,z+.22,.425,.11)
        for j in range(9):
            x=a+(b-a)*j/9+.001
            y=a+(b-a)*(j+1)/9-.001
            col='canvas' if j%2==1 and tint=='teal' else tint
            self.face('Canopies',col,[self.pt(x,z+.12,.61),self.pt(y,z+.12,.61),
                                      self.pt(y,z+.47,.15),self.pt(x,z+.47,.15)])
            self.box('Canopies',col,x,y,z,z+.125,.612,.58)
    def plaque(self,x,z,number):
        # Small brass street numbers on the address side, original linework.
        glyphs={
            '1': [[(.08,.74),(.48,1),(.48,0)],[(.13,0),(.81,0)]],
            '2': [[(0,.79),(.2,1),(.65,1),(.84,.81),(.84,.65),(0,0),(.86,0)]],
            '3': [[(0,1),(.67,1),(.84,.82),(.84,.65),(.65,.48),(.33,.48)],
                  [(.65,.48),(.84,.32),(.84,.17),(.67,0),(0,0)]],
            '4': [[(.7,0),(.7,1),(0,.32),(.88,.32)]],
            '5': [[(.84,1),(0,1),(0,.53),(.68,.53),(.84,.37),(.84,.15),(.67,0),(0,0)]],
            '6': [[(.84,1),(.19,1),(0,.79),(0,.16),(.16,0),(.67,0),(.84,.16),(.84,.37),(.68,.52),(0,.52)]],
            '7': [[(0,1),(.84,1),(.22,0)]],
            '9': [[(.84,.49),(.17,.49),(0,.67),(0,.84),(.16,1),(.67,1),(.84,.82),(.84,.16),(.68,0),(0,0)]],
            '0': [[(0,.18),(0,.82),(.16,1),(.67,1),(.84,.82),(.84,.18),(.67,0),(.16,0),(0,.18)]]}
        self.box('Addresses','iron',x-.485,x+.485,z-.052,z+.244,.198,.073)
        for j,digit in enumerate(str(number)):
            for stroke in glyphs[digit]:
                pts=[(x-.395+j*.217+.158*u,z+.192*v) for u,v in stroke]
                for (a,b),(c,d) in zip(pts,pts[1:]):
                    scale=.011/math.hypot(a-c,b-d)
                    u,v=(b-d)*scale,(c-a)*scale
                    self.prism('Addresses','gold',[(a-u,b-v),(c-u,d-v),(c+u,d+v),(a+u,b+v)],.211,.194)
    def classic(self,a,b,count,kind):
        B=self.box
        width=(b-a)/count
        H=self.h
        wall={'corner':'umber','store':'clay','works':'rust','slim':'plaster'}[kind]
        accent={'corner':'limestone','store':'mortar','works':'clay','slim':'tile'}[kind]
        B('Masonry',wall,a,b,.02,H-.035,.061)
        for z,h,d,mat in [(0,.21,.134,'trim'),(3.92,.21,.248,accent),(4.13,.085,.267,'shadow'),
                          (H-1.16,.13,.23,accent),(H-.46,.24,.294,'shadow'),
                          (H-.245,.24,.355,accent)]:
            B('Masonry',mat,a,b,z,z+h,d,.056)
        for k in range(count):
            l=a+k*width
            r=l+width
            x=(l+r)/2
            for j in range(3):
                u=l+width*(.15+.35*j)
                B('Masonry',accent,u-.087,u+.087,H-.792,H-.445,.26,.05)
            for u in [l+.17,r-.17]:
                B('Piers',wall,u-.134,u+.134,.15,H-1.055,.18,.055)
                for z,h,mat in [(.12,.44,'limestone'),(3.57,.32,accent),(H-1.54,.25,accent)]:
                    B('Piers',mat,u-.164,u+.164,z,z+h,.224,.066)
            entry=(k%3==1 or count<=2)
            if entry:
                for start,end in [(l+.39,x-.93),(x+.93,r-.39)]:
                    self.window(start,end,.42,3.42,1,k)
                self.window(x-.9,x+.9,.014,3.42,2,k,door=True)
            else:
                self.window(l+.39,r-.39,.42,3.42,4,k)
            if kind=='store' or (kind=='corner' and k%3!=2):
                self.shade(l+.32,r-.32,3.18,'teal' if kind=='store' else 'fabric')
            elif entry:
                B('Canopies','iron',l+.25,r-.25,3.49,3.63,.585,.08)
                B('Canopies','gold',l+.25,r-.25,3.515,3.56,.595,.575)
            if k==min(1,count-1) and kind!='corner' and self.dx>.95:
                self.plaque(x,3.696,{'store':1537,'slim':1549,'works':1553}[kind])
            elif kind=='corner' and count==1:
                self.plaque(x,3.696,2401)
            floors=3 if kind=='corner' else 2
            step=(H-5.5)/floors
            for level in range(floors):
                z=4.77+level*step
                arch=(level==floors-1 and kind in ('works','corner'))
                top=z+step-(1.01 if arch else .73)
                units=2 if kind in ('corner','store') else 1
                for j in range(units):
                    u=x+(j-(units-1)/2)*(width-.66)/units
                    half=(width-.83)/(2*units)-.13
                    self.window(u-half,u+half,z,top,2 if units==2 else 4,k+level+j)
                    if arch:self.arch(u,top,2*half)
                    else:B('Masonry',accent,u-half-.086,u+half+.086,top,top+.145,.148,.06)
    def office(self,tower):
        H=self.h
        B=self.box
        width=self.length
        n=max(2,round(width/(3.05 if tower else 5.35)))
        step=(width-.09)/n
        levels=5 if tower else 4
        floor=(H-4.67)/levels
        for k in range(n):
            x=.045+step*k
            y=x+step
            edge=.18 if tower else .31
            a=x+edge
            b=y-edge
            bar='charcoal' if tower else 'iron'
            if k in (1,n-2):
                mid=(a+b)/2
                self.window(mid-.9,mid+.9,.02,3.68,2,k,bar,door=True)
                if b-a>2.3:
                    for u,v in [(a,mid-.91),(mid+.91,b)]:
                        self.window(u,v,.23,3.68,1,k,bar)
                if tower and self.dx>.95 and k==1:
                    self.plaque(mid,3.185,1615)
            else:self.window(a,b,.23,3.68,3,k,bar)
            for l in range(levels):
                z=4.18+l*floor
                self.window(a,b,z,z+floor-.38,2 if tower else 3,k+l,bar,high=True)
                B('Ribs','steel',a,b,z-.31,z-.015,.17,.059)
            for u,v in [(x+.003,a),(b,y-.003)]:
                B('Ribs','iron' if tower else 'clay',u,v,0,H-.4,.238,.009)
                B('Ribs','copper' if tower else 'mortar',u+.045,v-.045,.21,H-.51,.255,.232)
        for z,h,d,col in [(3.68,.21,.588,'iron'),(3.875,.067,.596,'copper'),
                          (H-.66,.51,.302,'iron'),(H-.17,.155,.358,'steel')]:
            B('Ribs',col,.034,width-.034,z,z+h,d,.024)

def layers(m, before=False):
    parts={}
    if before:
        # Same generic window grid as the corridor's first studio pass.
        for i in range(len(m['rings'][0])):
            w=Wall(m,i,i-1,parts)
            if w.length<5:continue
            bays=max(1,round(w.length/4))
            rows=max(1,round(w.h/3.4))
            for x in range(bays):
                a=(x+.17)*w.length/bays
                b=(x+.83)*w.length/bays
                for y in range(rows):
                    z=(y+.27)*w.h/rows
                    t=(y+.75)*w.h/rows
                    w.face('Generic','glass',[w.pt(a,z,.03),w.pt(b,z,.03),w.pt(b,t,.03),w.pt(a,t,.03)])
    else:
        for i,j,style in WALLS[m['oid']]:
            w=Wall(m,i,j,parts)
            if style=='row':
                for a,b,n,kind in [(.025,26.48,5,'store'),(26.49,34.13,1,'slim'),
                                     (34.14,w.length-.025,4,'works')]:
                    w.classic(a,b,n,kind)
            elif style in ('office','lantern'):
                w.office(style=='lantern')
            else:
                w.classic(.025,w.length-.025,max(1,round(w.length/5)),style)
    return parts
