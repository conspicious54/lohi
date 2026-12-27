"""Draw a standalone, north-up inspection plan with a solid-to-city record key."""
from pathlib import Path
import argparse
import xml.etree.ElementTree as ET

import shapely as sh

from build import ROOT, JOIN, layer, read

def svg(base,data,kit):
    out=['''<svg xmlns="http://www.w3.org/2000/svg" width="1130" height="990" viewBox="0 0 1130 990">
<title>Rockmont Drive and the South Platte crossings</title>
<style>
text{font:15px sans-serif;fill:#16393f}
.name{font:36px Georgia,serif}.cap{font:bold 13px sans-serif;letter-spacing:1px}
.tag{font:bold 13px sans-serif;fill:#153942;paint-order:stroke;stroke:#f7f6ef;stroke-width:4}
.n{font:bold 11px sans-serif;text-anchor:middle;fill:#fff}
.cell{font:14px monospace}.aside{font:bold 15px sans-serif}
</style>
<rect width="1130" height="990" fill="#f7f6ef"/>
<text class="cap" x="26" y="32">DENVER   /   PLATTE STREET NORTH</text>
<text class="name" x="24" y="73">Rockmont Drive and the river crossings</text>
<text x="26" y="102">Follow the numbered outlines to the source IDs and modeled heights. North is up.</text>
<svg x="24" y="126" width="665" height="798" viewBox="300 -440 665 798" overflow="hidden">
<rect x="300" y="-440" width="665" height="798" fill="#e8ede3"/>''']
    def path(g,fill,stroke,width):
        def ring(r):
            return 'M'+' '.join('%.2f,%.2f'%pt for pt in r.coords)
        for part in sh.get_parts(g):
            if part.geom_type=='LineString':
                coords=ring(part)
            elif part.geom_type=='Polygon':
                coords=''.join(ring(r)+'Z' for r in [part.exterior,*part.interiors])
            else:
                continue
            out.append(f'<path fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{width}" d="{coords}"/>')
    for src,k,fill,stroke,w in [
        (base,'footprints','#c0c8bc','#93a299',.8),(data,'water','#91c5d1','none',0),
        (data,'trails','none','#839e7a',1.25),(base,'streets','none','#79867a',3),
        (data,'bridges','#b4b9b9','#7c8183',.9),(data,'roads','none','#ffffff',5),
        (data,'roads','none','#356566',2),(data,'buildings','#d28b57','#94462c',1.1)]:
        for oid,(p,g) in layer(src,k).items():
            if k=='bridges' and oid==808:
                continue
            path(g,fill,stroke,w)
    def caption(x,y,s,angle=0):
        out.append(f'<text class="tag" transform="translate({x},{y}) rotate({angle})">{s}</text>')
    caption(485,-86,'Rockmont Dr',-46)
    caption(672,-135,'South Platte River',-39)
    caption(345,-58,'Bridge 360')
    caption(330,-19,'Platte end')
    caption(397,101,'19th St')
    caption(603,-8,'20th St')
    caption(606,134,'Little Raven St',-51)
    out.append('''<path d="M425,-60 L469,-55 M407,-23 L444.53,-28.54 M443,96 L476,26 M600,-10 L561,-1" stroke="#16393f" stroke-width="1.3" fill="none"/>
<circle cx="444.531" cy="-28.536" r="6" fill="#bb3b1c" stroke="white" stroke-width="2"/>
<path d="M328,311 v8 h100 v-8" stroke="#16393f" fill="none" stroke-width="2"/>
<text class="cap" x="351" y="342">100 m</text>
<path d="M343,-412 l-8,27 8,-5 8,5Z" fill="#16393f"/><text class="cap" x="337" y="-365">N</text>''')
    rows=sorted(kit['model'],key=lambda m:m['point_xy'][1])
    for n,m in enumerate(rows,1):
        x,y=m['point_xy']
        dx,dy={5:(-23,-8),7:(15,-24),9:(12,-22),10:(11,21),
               12:(-19,15),13:(23,14),15:(-19,17),17:(-5,23),18:(24,12)}.get(n,(0,0))
        out.append(f'<g><title>Building {m["building"]}, outline {m["oid"]}</title>')
        if dx or dy:
            out.append(f'<path d="M{x},{y}l{dx},{dy}" stroke="#16393f"/>')
        out.append(f'<circle cx="{x+dx}" cy="{y+dy}" r="10.5" fill="#143f45" stroke="#fff"/><text class="n" x="{x+dx}" y="{y+dy+4}">{n}</text></g>')
    out.append('''</svg>
<text x="719" y="145" class="cap">#</text><text x="755" y="145" class="cap">BUILDING</text>
<text x="858" y="145" class="cap">OUTLINE</text>
<text text-anchor="end" x="1001" y="145" class="cap">H (m)</text>
<text text-anchor="end" x="1105" y="145" class="cap">AREA (m²)</text>''')
    for n,m in enumerate(rows,1):
        y=151+n*24
        if n%2:
            out.append(f'<rect x="712" y="{y-17}" width="398" height="24" fill="#e9ede3"/>')
        for x,s in [(718,str(n)),(755,m['building']),(858,m['oid']),(1001,f"{m['height_m']:.2f}"),(1105,f"{m['area_m2']:.1f}")]:
            a='start' if x<950 else 'end'
            out.append(f'<text class="cell" x="{x}" y="{y}" text-anchor="{a}">{s}</text>')
    out.append('''<rect x="711" y="762" width="400" height="161" rx="8" fill="#e0e9e6"/>
<text x="728" y="791" class="aside">Check the levels at bridge 360</text>
<text x="728" y="820">Rockmont overlaps the structure for 34.36 m.</text>
<text x="728" y="843">Keep 20th Street separate at both crossings.</text>
<text x="728" y="876">Orange shows the added outlines. Gray-green</text>
<text x="728" y="899">shows the existing Platte block for context.</text>
<text x="24" y="960">Denver public records · USGS hydrography · Horizontal study only. Path and road strokes indicate axes.</text>
</svg>''')
    text='\n'.join(out)
    root=ET.fromstring(text)
    assert len(root.findall('.//{*}g'))==24
    return text

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--snapshot',type=Path,default=ROOT/'Snapshot.json')
    args=p.parse_args()
    content=svg(read(args.base),read(args.snapshot),read(args.out/'Kit.json'))
    with (args.out/'Plan.svg').open('x',encoding='utf8') as f:
        f.write(content)
