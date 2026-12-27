"""Two overhead previews plus an across-junction shoulder check from the HALL readback."""
import xml.etree.ElementTree as ET

import shapely as sh

def render(report,context):
    surfaces,bridges,paths=context
    out=['''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="938" viewBox="0 0 1200 938">
<title>Confluence and stadium junctions in the exported southern studies</title>
<style>text{font:16px sans-serif;fill:#133e45}.cap{font:bold 13px sans-serif;letter-spacing:1.4px}
.title{font:40px Georgia,serif}.sub{font:bold 20px sans-serif}.small{font:14px sans-serif}
.label{font:bold 14px sans-serif;stroke:#f5f6ed;stroke-width:4;paint-order:stroke}
.warn{font:bold 16px sans-serif;fill:#9f311f}.tick{font:bold 12px sans-serif;fill:#36494c}</style>
<rect width="1200" height="938" fill="#f9f8f0"/>
<text class="cap" x="28" y="32">SOUTH PLATTE  /  THREE-STUDY REVIEW</text>
<text class="title" x="26" y="80">Two open crossings and one shared edge</text>
<text x="28" y="114">The coloured walks are exported surfaces. Gray deck outlines and dashed axes show where a transfer remains on hold.</text>
<text class="sub" x="28" y="160">276  ·  Confluence</text><text class="sub" x="614" y="160">707  ·  Stadium</text>''']
    for bridge,x0,cx,cy,scale in [(276,28,17,672,5.1),(707,614,-612,1922,8)]:
        width,height=558,346
        out.append(f'<svg x="{x0}" y="178" width="{width}" height="{height}" overflow="hidden"><rect width="100%" height="100%" fill="#e9eee4"/>')
        def xy(p):
            return (p[0]-cx)*scale+width/2,(p[1]-cy)*scale+height/2
        bounds=sh.box(cx-width/(2*scale),cy-height/(2*scale),cx+width/(2*scale),cy+height/(2*scale))
        def coords(line):
            return 'M'+' '.join('%.1f,%.1f'%xy(p) for p in line.coords)
        def draw(g,c,stroke='none',sw=1,other=''):
            for part in sh.get_parts(g.intersection(bounds).simplify(.018)):
                if part.geom_type=='Polygon':
                    d=''.join(coords(r)+'Z' for r in (part.exterior,*part.interiors))
                elif part.geom_type=='LineString':
                    d=coords(part)
                else:
                    continue
                out.append(f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" fill-rule="evenodd" {other}/>')
        def label(x,y,text):
            out.append(f'<text class="label" x="{x}" y="{y}">{text}</text>')
        water=surfaces['W_water'].plan
        draw(water,'#b0d4dd')
        for k in ['E_water','G_water']:
            second=surfaces[k].plan
            draw(second,'#b0d4dd')
            draw(second.intersection(water),'#6799b6')
        draw(bridges[bridge],'#b6bbb7','#747d7b')
        for k,color in [('W','#087861'),('E','#c66a22'),('G','#66539c')]:
            draw(surfaces[k].plan,color)
        draw(paths[bridge],'none','#9b3c2b',2,'stroke-dasharray="7 5"')
        for end in (['276_W','276_E'] if bridge==276 else ['stadium_W','707_E']):
            q=report['ports'][end]
            x,y=xy(q['target_xy'])
            out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="white" stroke="#153740" stroke-width="2"/>')
        if bridge==276:
            label(36,40,'Fishback')
            label(407,289,'Centennial')
        else:
            label(130,40,'Fishback')
            label(18,280,'Gulch')
            label(382,285,'Centennial')
            label(34,172,'Seam')
            draw(surfaces['W'].plan.intersection(surfaces['G'].plan),'none','#f7ef70',3)
        out.append(f'<g transform="translate({124 if bridge==707 else 0} 0)"><path d="M20,308v8h{10*scale}v-8" fill="none" stroke="#153740" stroke-width="2"/><text class="tick" x="20" y="334">10 m</text></g>')
        out.append('<circle cx="528" cy="32" r="22" fill="#fbfaf5"/><path d="M528 16l-6 17 6-4 6 4Z" fill="#153740"/><text class="tick" x="523" y="49">N</text></svg>')
        d=report['crossings'][str(bridge)]
        out.append(f'<text x="{x0}" y="555" class="warn">{d["missing_axis_m"]:.3f} m without pavement · {d["missing_off_deck_m"]:.3f} m beyond deck outline</text>')
        out.append(f'<text x="{x0}" y="582">East minus west, after datum correction &nbsp; {d["east_minus_west_m"]:+.3f} m</text>'.replace('&nbsp;','&#160;'))
    out.append('''<rect x="28" y="610" width="1144" height="228" rx="10" fill="#ecede4"/>
<text class="sub" x="50" y="647">Stadium shoulders</text>
<text x="50" y="680">Four pavement vertices meet along 3.048 m.</text>
<text x="50" y="707">The local seam is flat. Datum correction leaves</text>
<text x="50" y="730">a 1.345 mm difference in model elevation.</text>
<text x="50" y="765">At +3.5 m toward the river the Gulch shoulder</text>
<text x="50" y="788">is 0.578 m higher. Refit both ground surfaces.</text>
<text class="cap" x="545" y="647">GULCH MINUS FISHBACK  /  GROUND LEVEL</text>''')
    rows=[r for r in report['shoulder_20mm_insets'] if r['across_m'] in (-15,-9,-6,-3,-1.8,1.8,2.5,3,3.5)]
    for i,r in enumerate(rows):
        x=556+i*67
        h=r['gulch_minus_west_m']*155
        color='#66539c' if h>=0 else '#087861'
        out.append(f'<rect x="{x}" y="{781-max(0,h)}" width="33" height="{abs(h)}" fill="{color}"/>')
        out.append(f'<text class="tick" x="{x+16}" y="{771-max(0,h)}" text-anchor="middle">{r["gulch_minus_west_m"]:+.2f}</text>')
        out.append(f'<text class="tick" x="{x+16}" y="810" text-anchor="middle">{r["across_m"]:+g} m</text>')
    out.append('''<path d="M545,781 H1143" stroke="#173740"/>
<text class="small" x="28" y="872">Dark blue marks duplicate water. Heights are modeled metres. Shoulder probes lie 20 mm on either side of the pavement seam plane.</text>
<text class="small" x="28" y="900">District X east, Y south. North is up. The two plans use different scales. No game clearance or crossing approval is implied.</text>
</svg>''')
    svg='\n'.join(out)
    ET.fromstring(svg)
    return svg
