"""Generate an overview from the checked bank mesh profiles and central route records."""
import argparse
import xml.etree.ElementTree as ET
import shapely as sh

from build import BRIDGE_PATHS, ROOT, LEFT, RIGHT, Path, read, derive

def draw(layers):
    wet,banks,bridges,trails=layers
    out=['''<svg width="1200" height="640" viewBox="0 0 1200 640" xmlns="http://www.w3.org/2000/svg">
<title>Central South Platte shoreline and fitted bank limits</title>
<style>text{font:16px sans-serif;fill:#163b42}.cap{font:bold 13px sans-serif;letter-spacing:1.5px}
.head{font:36px Georgia,serif}.label{font:bold 15px sans-serif;stroke:#f1f3ec;stroke-width:5;paint-order:stroke}
.warn{font:bold 16px sans-serif;fill:#9c321a}.num{font:15px monospace}</style>
<rect width="1200" height="640" fill="#fbfaf5"/>
<text x="32" y="32" class="cap">SOUTH PLATTE    /    15TH TO 19TH STREET</text>
<text x="30" y="78" class="head">Water and bank limits</text>
<text x="535" y="72">Blue · mapped water</text><text x="718" y="72">Green · fitted banks</text>
<text x="907" y="72">Red · path overlap</text>
<rect x="28" y="100" width="1144" height="381" rx="9" fill="#eaf0e8"/>
<g transform="translate(345,-178) scale(1.75)">''']
    def trace(g,fill,stroke,width):
        for part in sh.get_parts(g.simplify(.10)):
            if part.geom_type=='Polygon':
                rings=[part.exterior,*part.interiors]
            elif part.geom_type=='LineString':
                rings=[part]
            else:
                continue
            p=''.join('M'+' '.join('%.2f,%.2f'%q for q in r.coords) for r in rings)
            out.append(f'<path d="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" fill-rule="evenodd"/>')
    trace(wet,'#80bdc9','#376d80',.65)
    for b in banks:
        trace(b,'#8aa767','#57794a',.42)
    for k,b in bridges.items():
        trace(b,'#c6c9c7','#858988',.6)
    for k,(g,width) in trails.items():
        trace(g.intersection(sh.box(LEFT-9,170,RIGHT+9,365)),'none','#435c59',.73)
        if k not in BRIDGE_PATHS:
            trace(g.intersection(wet),'none','#ca4026',2.5)
    for u,span in [(LEFT,(280,367)),(RIGHT,(170,254))]:
        out.append(f'<path d="M{u},{span[0]}V{span[1]}" stroke="#263f42" stroke-width="1" stroke-dasharray="4 2"/>')
    out.append('''</g>
<text class="label" x="53" y="299">15th</text>
<text class="label" x="320" y="265">16th</text>
<text class="label" x="1047" y="131">19th</text>
<text class="label" x="474" y="222">West bank</text>
<text class="label" x="736" y="359">East bank</text>
<path d="M175,357L192,310H222 M1096,209L1042,293H1011" fill="none" stroke="#9c321a" stroke-width="2"/>
<text class="warn" x="230" y="312">A</text><text class="warn" x="993" y="299">B</text>
<path d="M866,428v7h175v-7" stroke="#163b42" stroke-width="2" fill="none"/>
<text x="931" y="458">100 m</text>
<path d="M1110 423l16 -31 -31 16 12 3Z" fill="#163b42"/><text class="cap" x="1131" y="392">N</text>
<text class="warn" x="30" y="519">A · 15th Street approach</text><text class="warn" x="623" y="519">B · 19th Street approach</text>
<text x="30" y="548">57.88 m of trail 2869 overlaps water in plan.</text>
<text x="623" y="548">10.60 m of trail 424 overlaps water in plan.</text>
<text x="30" y="577">Check trail 2868 and the local wall before moving the shoreline.</text>
<text x="623" y="577">Check the ramp, trails 426 and 2871 and the bridge landing.</text>
<text class="cap" x="30" y="617">DENVER GIS AND USGS HYDROGRAPHY   ·   COMMONS U INCREASES TO THE RIGHT   ·   BRIDGES AND TRAILS FOR REFERENCE</text>
</svg>''')
    text='\n'.join(out)
    ET.fromstring(text)
    return text
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('central',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    _,_,layers=derive(read(ROOT/'Reference.json'),read(args.central))
    with args.out.open('x',encoding='utf8') as f:
        f.write(draw(layers))
