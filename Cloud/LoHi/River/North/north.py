"""Extract north-bend research geometry. Run from this directory with Shapely 2."""
import json, math, sys
from pathlib import Path
from shapely.geometry import shape, Point, LineString, box, Polygon
from shapely.ops import substring, unary_union

survey=Path(sys.argv[1]) if len(sys.argv)>1 else Path('../../Survey')
source=json.loads((survey/'DistrictXY.json').read_text())['layers']
def layer(name):
 return {r['props']['OBJECTID']:(r['props'],shape(dict(type=r['geom'][0],coordinates=r['geom'][1]))) for r in source[name]}
tr,br,st=map(layer,['Trails','Bridges','Streets'])
water=unary_union([g for p,g in layer('Water').values()])
T={i:g for i,(p,g) in tr.items()}
def xy(p):return [round(v,3)for v in p.coords[0]]
def coords(g):return [[round(x,3),round(y,3)] for x,y in g.coords]
# Fixed supplemental extract from Denver layers 228 and 143, 27 December 2026.
ramps={116500:[670.150,-327.848],116569:[666.182,-338.713],116453:[708.758,-318.898],116498:[714.958,-327.311]}
def gap(a,b):
 line=LineString([ramps[a],ramps[b]])
 hit=line.intersection(st[339472][1])
 assert hit.geom_type=='Point' and not hit.is_empty
 return dict(curb_ids=[a,b],xy=coords(line),distance_m=round(line.length,3),crosses_street=339472,at_xy=xy(hit),enabled=False)
gaps=[gap(116500,116569),gap(116453,116498)]
def crossing(i,j):
 hit=T[i].intersection(T[j])
 assert hit.geom_type=='Point'
 return hit
transfer=crossing(2874,2873); second=crossing(2874,2875); over=crossing(2874,2876)
assert br[290][1].covers(over)
a,b=[T[2874].project(p) for p in (transfer,second)]
parts={'2874a':substring(T[2874],0,a),'2874b':substring(T[2874],a,b),'2874c':substring(T[2874],b,T[2874].length)}
assert abs(sum(r.length for r in parts.values())-T[2874].length)<1e-6
ids=[1813,1814,1815,1816,1817,1818,2873,2875,2876,2877,2878,4332,4333,4419,4423,4424,4425,4428,4443,4444]
lines={str(i):T[i] for i in ids}|parts
def attrs(key,line):
 i=int(key.rstrip('abc'));p=tr[i][0]
 assert line.is_simple and p['WIDTH_FT']>0
 return dict(id=i,width_ft=p['WIDTH_FT'],width_m=round(.3048*p['WIDTH_FT'],4),surface=p['SURFACE_TYPE'],length_m=round(line.length,3),xy=coords(line))
def route(spec):
 keys=spec.split()
 pts=[]
 for k in keys:
  segment=coords(lines[k.lstrip('-')])
  if k.startswith('-'):segment.reverse()
  if pts:assert math.dist(pts[-1],segment[0])<.002,(k,pts[-1],segment[0])
  pts.extend(segment[bool(pts):])
 path=LineString(pts)
 # Spacing targets for walking or cycling, with exact first and last positions.
 samples=[xy(path.interpolate(i)) for i in range(0,math.ceil(path.length),2)]+[pts[-1]]
 assert max(math.dist(u,v) for u,v in zip(samples,samples[1:]))<=2.002
 return dict(sequence=keys,length_m=round(path.length,3),start=pts[0],end=pts[-1],targets_xy=samples)
routes={k:route(s)for k,s in {
 'park_loop':'4419 4423 4425 4428 -4333 4332',
 'north_bend':'4428 -4424 2874a 2873 2876 2878',
 'downstream':'-4424 2874a 2874b 2874c',
 'd5_south':'-4444','d5_north':'-1817 1818',
 'east_return':'-2875 2876 2877'}.items()}
assert routes['park_loop']['start']==routes['park_loop']['end']
r=routes['d5_south']['end'];s=routes['d5_north']['start']
assert 12<math.dist(r,s)<13 and LineString([r,s]).crosses(st[339472][1])
structures=[]
for i,j in [(398,4332),(397,4428),(290,2876),(422,4423)]:
 p,g=br[i]
 structures.append(dict(id=i,structure=p['STRUCTURE_NUM'],primary_trail=j,length_m=round(p['LENGTH_FT']*.3048,3),width_m=round(p['WIDTH_FT']*.3048,3),outline=coords(g.exterior),trail_overlap_m=round(g.intersection(T[j]).length,3),water_overlap_m=round(water.intersection(T[j]).length,3)))
sample_u,sample_v=623,206.473
stage=Point(.402+(sample_u+sample_v)/math.sqrt(2),205.975+(sample_v-sample_u)/math.sqrt(2))
sample=dict(lane=8,commons_uv=[sample_u,sample_v],xy=xy(stage),z=-10.19,
 gap_to_city_footprints_m={i:round(stage.distance(br[i][1]),3) for i in (398,397,290)})
study=dict(staged_sample=sample,units='metres',frame='LoHi district XY, east and south, no elevation',lines={k:attrs(k,v) for k,v in lines.items()},structures=structures,
 routes=routes,transfer_points=[xy(transfer),xy(second)],excluded_junction_xy=xy(over),rockmont_review=gaps,
 d5_break=dict(south=r,north=s,distance_m=round(math.dist(r,s),3)),east_crop_xy=routes['downstream']['end'])
Path('North.json').write_text(json.dumps(study,separators=(',',':')))
for key,r in routes.items():print(key,r['length_m'],len(r['targets_xy']))
print('Gaps',gaps,study['d5_break']);print('targets',sum(len(r['targets_xy'])for r in routes.values()))

# Render a vector plan, with local insets for the two ambiguous junctions.
out=['<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="1010" viewBox="0 0 1480 1010" font-family="DejaVu Sans, sans-serif"><title>Cuernavaca north bend and Rockmont Drive route audit</title>']
def rect(x,y,w,h,color):
 out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{color}"/>')
def text(x,y,t,size=16,color='#163b36',bold=0):
 out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{t}</text>')
def path(pts,color,width,fill='none',dash='none'):
 d=' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)
 out.append(f'<polyline points="{d}" stroke="{color}" stroke-width="{width}" fill="{fill}" stroke-dasharray="{dash}" stroke-linejoin="round" stroke-linecap="round"/>')
def dot(p,r,c):
 out.append(f'<circle cx="{p[0]}" cy="{p[1]}" r="{r}" fill="{c}" stroke="white" stroke-width="2"/>')
teal,blue,orange,purple,ink='#097363','#27549c','#c6491b','#813f85','#173e37'
def view(name,x,y,w,h,left,top,scale):
 region=box(left,top,left+w/scale,top+h/scale)
 def at(p):return x+(p[0]-left)*scale,y+(p[1]-top)*scale
 def paint(g,stroke,width,fill='none'):
  if g.is_empty:return
  if hasattr(g,'geoms'):
   for gg in g.geoms:paint(gg,stroke,width,fill)
  else:path([at(p)for p in (g.exterior.coords if g.geom_type=='Polygon' else g.coords)],stroke,width,fill)
 out.append(f'<clipPath id="{name}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#{name})">')
 rect(x,y,w,h,'#f1efe8')
 paint(layer('Parks')[273][1].intersection(region),'none',0,'#d8e4c6')
 paint(water.intersection(region),'none',0,'#87c6d7')
 for n,(p,g)in st.items():
  if g.intersects(region):paint(g,'#d4d3c9'if n!=339472 else '#ab9a86',2 if n!=339472 else 6*scale)
 for n,(p,g)in tr.items():
  if g.intersects(region):paint(g,'#b8bbae',2.2)
 for p in structures:path([at(q)for q in p['outline']],'#57635b',1.2,'#fbf8ef')
 for keys,color in [(['1817','1818','4444'],purple),(['2874b','2874c','2875','2877'],blue),(['4419','4423','4425','4333','4332','4428','4424','2874a','2873','2876','2878'],teal)]:
  for key in keys:paint(lines[key],color,4.3 if name=='main' else 6)
 if name=='main':
  dot(at(xy(over)),6,orange)
  dot(at(gaps[0]['at_xy']),6,orange)
  dot(at(xy(stage)),6,purple)
 if name=='rock':
  for entry in gaps:
   pts=[at(p) for p in entry['xy']]
   path(pts,orange,3,'none','5,5')
   for p in pts:dot(p,5,orange)
 if name=='east':
  for p in [transfer,second]:dot(at(xy(p)),7,teal)
  dot(at(xy(over)),7,orange)
 out.append('</g>')
rect(0,0,1480,1010,'#fcfcf7');rect(0,0,1480,108,ink)
text(36,34,'LOHI   /   SOUTH PLATTE     •     TRAIL STUDY',14,'#b1e0c9',1)
text(35,79,'Cuernavaca and the north bend',34,'white',1)
text(1030,61,'Denver GIS   /   2D reference only',19,'#e2ede6')
view('main',32,135,859,765,460,-850,.86)
text(56,172,'↑  N',19,ink,1)
text(520,176,'D-5 turnaround',15,purple,1)
text(365,383,'D-5 north  •  722 m',16,purple,1)
text(47,560,'A   Rockmont gap',15,orange,1)
text(315,498,'Cuernavaca',18,ink,1)
text(695,340,'2878',15,teal,1)
text(716,619,'B    Bridge 290',16,orange,1)
text(651,681,'2874 east →',16,blue,1)
text(355,688,'397',16,ink,1)
text(212,852,'398',16,ink,1)
text(46,779,'Lane 8',15,purple,1)
path([(56,873),(142,873)],ink,3);text(153,878,'100 m',14)
text(922,160,'A    Rockmont Drive',24,ink,1)
view('rock',923,180,525,206,633,-354,5.0)
text(944,207,'1817',14,purple,1);text(1120,370,'4444',14,purple,1)
text(936,417,'The D-5 endpoints are 12.82 m apart. Orange pairs',16)
text(936,441,'mark curb ramps. Check the crossing before routing.',16)
text(922,494,'B    Downstream footbridge',24,ink,1)
view('east',923,516,525,257,1097,-346,2.53)
text(946,543,'2876',15,teal,1);text(1332,553,'2874 →',15,blue,1)
text(1145,751,'2873',15,teal,1);text(1255,711,'2875',15,blue,1)
text(936,803,'Use the two green branch points to reach the deck.',16)
text(936,827,'The orange overlap has no confirmed level transfer.',16)
text(936,876,'Crossing points and 2 m targets are in North.json.',15,ink,1)
for x,color,t in [(38,teal,'Park loop and north bend'),(375,blue,'East continuation and spurs'),(738,purple,'D-5 and staged sample'),(1068,orange,'Check continuity or level')]:
 path([(x,937),(x+29,937)],color,5);text(x+41,942,t,16,ink,1)
text(38,986,'Denver Parks and Recreation, Denver bridge and street records, USGS hydrography   •   District metres, north up   •   27 Dec 2026',14,'#53645e')
out.append('</svg>')
Path('North.svg').write_text(''.join(out))
