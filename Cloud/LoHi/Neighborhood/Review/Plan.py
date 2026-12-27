"""Build the offline review HTML on stdout using the supplied study, NumPy and Shapely."""
import base64
from pathlib import Path
import json,sys
from shapely.geometry import Polygon
from shapely.ops import unary_union
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Pipeline'))
from hall import sections
p=Path(__file__).resolve().parents[1]
data=json.loads((p/'Review/city.json').read_text())
def path(ring):
 return 'M'+' L'.join(f'{(x+389)*20.0:.2f},{(y+466)*20.0:.2f}' for x,y in ring)+'Z'
def poly(ring):return f'<path d="{path(ring)}"/>'
def rows(layer):
 return ''.join(poly(z['rings'][0]) for z in data[layer]['records'])
model=''
for asset in sorted((p/'Review/FlatStudy').glob('*.hall')):
 _,v,f=next(sections(asset))
 xy=v['pos'][:,:2].astype('float64')*.01
 tops=unary_union([Polygon(xy[t]) for t in f if Polygon(xy[t]).area>1e-5]).buffer(.0001).simplify(.003)
 model+=poly(tops.exterior.coords)
old=poly([[-360.253,-439.075],[-360.253,-457.724],[-380.481,-457.724],[-380.481,-439.075]])
labels=''.join(f'<text x="{(x+389)*20:.1f}" y="240" text-anchor="middle">{n}</text>' for x,n in [(-384.03,2242),(-377.99,2240),(-370.08,2232),(-358.86,2220)])
metrics=json.loads((p/'Review/FlatStudy/fit.json').read_text())
s='''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LoHi | West 34th study</title><style>
:root{font:16px/1.48 -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;color:#183537;background:#eeeae1}*{box-sizing:border-box}body{margin:auto;padding:2em 1.25em;width:min(100%,1040px)}header,footer{display:flex;justify-content:space-between;gap:1em;align-items:center;flex-wrap:wrap}header{border-bottom:1px solid #a9afa1;padding-bottom:.9em;font:bold .72rem/1.5 monospace;letter-spacing:.1em;text-transform:uppercase}
h1{font:normal clamp(2rem,5vw,3.9rem)/1.06 Georgia,serif;margin:.52em 0 .32em;letter-spacing:-.038em}p{max-width:66ch;margin:.6em 0 1.15em}label{display:inline-flex;align-items:center;gap:.38em;cursor:pointer;border:1px solid #c1c5b9;padding:.45em .79em;border-radius:3px;background:#fcfbf6;font-size:.9rem}nav{display:flex;flex-wrap:wrap;gap:6px;margin:1.1em 0 .65em}input{margin:0;width:1em;height:1em}svg{background:#17353b;width:100%;border-radius:4px}svg text{font-weight:650;font-size:21px;fill:#fff5d1;paint-order:stroke;stroke:#17353b;stroke-width:4;stroke-linejoin:round}.info{display:grid;gap:1.55em;grid-template-columns:1fr 1fr}h2{font-size:1em;margin:.8em 0 .32em}small,footer{font-size:.85rem;color:#496156}footer{border-top:1px solid #a9afa1;padding-top:1.1em}footer a{color:inherit}table{font-size:.92em;min-width:100%;border-collapse:collapse}th,td{padding:.27em .22em;text-align:right;border-bottom:1px solid #c7cabb}th:first-child,td:first-child{text-align:left}@media(max-width:660px){.info{display:block}body{padding:1.2em .82em}label{font-size:.79em}footer{margin-top:1.2em}} </style>
<header><span>LoHi / Denver</span><span>West 34th Avenue &nbsp; • &nbsp; Exterior study</span></header>
<h1>Four addresses, one placeholder</h1>
<p>The surveyed block crosses three real buildings. The two outer homes extend beyond it, so removing the placeholder alone cannot establish clearance.</p>
<nav aria-label="Map layers">
<label><input type="checkbox" style="accent-color:#398570" data-id="model" checked>Model shell</label>
<label><input type="checkbox" style="accent-color:#b88023" data-id="outline" checked>City outlines</label>
<label><input type="checkbox" style="accent-color:#cb624e" data-id="stock" checked>Old template</label>
<label><input type="checkbox" style="accent-color:#697982" data-id="parcel" checked>Lots</label></nav>
<svg viewBox="0 0 800 600" role="img" aria-label="South side of West 34th Avenue, with the original central building crossing both its neighbors">
<defs><pattern id="grid" width="100" height="100" patternUnits="userSpaceOnUse"><path d="M0 100V0H100" stroke="#335057" stroke-width="2" fill="none"/></pattern></defs>
<rect width="800" height="600" fill="url(#grid)"/><text x="400" y="36" text-anchor="middle" style="letter-spacing:3px;font-size:17px">WEST 34TH AVENUE</text>
<g id="parcel" fill="none" stroke="#a2b9ba" stroke-width="1.3" stroke-dasharray="5 4">_PARCEL_</g>
<g id="model" fill="#467e70" stroke="#87cfaf" stroke-width="2.7">_MODEL_</g>
<g id="outline" fill="none" stroke="#f3c574" stroke-width="2.7">_OUTLINE_</g>
<g id="stock" fill="#f57d69" fill-opacity=".075" stroke="#fc8977" stroke-width="3" stroke-dasharray="10 6">_OLD_</g>_LABELS_
<path d="M21 562v10h100v-10" stroke="#efebd9" stroke-width="2" fill="none"/><text x="135" y="576">5 m</text><path d="M747 571v-39m-10 16 10-16 10 16" stroke="#fff5d1" fill="none" stroke-width="2.5"/><text x="739" y="520">N</text>
</svg>
<p><strong>Plan overlap &nbsp; · &nbsp; _BEFORE_% to _AFTER_%</strong><br><small>Shared area divided by combined area. Both the old template and the proposed shells are compared with the same Denver outlines, clipped at the 2220 lot line. This measures plan fit only.</small></p><div class="info"><section><h2>What needs checking</h2><p>Confirm the seam at 2214 to the east and the narrow gap west of 2232. The proposed walk and garage threshold need the current street grade before any vehicle or pedestrian test.</p></section>
<section><h2>Height above study ground</h2><table><thead><tr><th>Address</th><th>Built</th><th>Denver</th><th>Model</th></tr></thead><tbody><tr><td>2220<sup>1</sup></td><td>2005</td><td>9.45 m</td><td>9.31 m</td></tr><tr><td>2232</td><td>1891</td><td>7.32 m</td><td>7.22 m</td></tr><tr><td>2240 / 2242</td><td>2012</td><td>9.75 m</td><td>9.85 m</td></tr></tbody></table><small>¹ Denver combines 2220 with 2214. Only 2220 is modeled here.</small></section></div>
<footer><span>Source · City and County of Denver</span><a href="_CITYURL_">Building Outlines 2022</a><a href="_LOTSURL_">Parcels</a><span>Flat study • no Unreal replay</span></footer>
<script>for(let input of document.querySelectorAll('input')){function sync(){document.getElementById(input.dataset.id).style.display=input.checked?'':'none'}input.addEventListener('change',sync);sync()}</script>
</html>'''
for k,v in {'PARCEL':rows('parcels'),'MODEL':model,'OUTLINE':rows('outlines'),'OLD':old,'LABELS':labels,'CITYURL':data['outlines']['source'],'LOTSURL':data['parcels']['source']}.items():s=s.replace('_'+k+'_',v)
s=s.replace('_BEFORE_',format(100*metrics['template']['overlap_over_union'],'.1f')).replace('_AFTER_',format(100*metrics['study']['overlap_over_union'],'.1f'))
d=p
assert 'data-view' not in s
s=s.replace('</style>','''
#tabs{display:flex;gap:0;border-bottom:1px solid #b5b8ad;margin-top:1.5em}
button{appearance:none;background:none;font:inherit;font-size:.92rem;font-weight:600;color:#344c48;border:none;cursor:pointer;padding:.62em 1.25em;border-bottom:3px solid transparent;margin-bottom:-1px}
button[aria-pressed=true]{color:#214938;border-color:#29795f}
button:hover{background:#f9f6ef}
figure{margin:1.1em 0 0} img{display:block;width:100%;border-radius:4px}figcaption{font-size:.9em;color:#3c554f;margin-top:.45em}
@media(max-width:570px){button{font-size:.85rem;padding:.6em .7em}}
</style>''')
nav='<div id="tabs" role="group" aria-label="Select a view">'+''.join(f'<button type="button" data-view="{key}" aria-pressed="{str(key=="plan").lower()}">{name}</button>' for key,name in [('plan','Site plan'),('street','Street study'),('brick','2232 detail')])+'</div><div id="plan">'
s=s.replace('<nav aria-label="Map layers">',nav+'<nav aria-label="Map layers">')
figures=''
for key,fname,title,cap in [('street','West34','Study of four homes on West 34th','Looking south from West 34th. From left to right, 2220, 2232, 2240 and 2242. The edges of the lawn and the trees are for context only.'),('brick','BrickCottage','Brick porch study for the 1891 home at 2232','The brick wall and story count follow public records. The porch, colors and openings are interpreted.')]:
 url='data:image/png;base64,'+base64.b64encode((d/(fname+'.png')).read_bytes()).decode()
 figures+=f'<figure id="{key}" hidden><img alt="{title}" width="1600" style="height:auto" src="{url}"><figcaption>Blender · {cap}</figcaption></figure>'
s=s.replace('</svg>','</svg></div>'+figures)
s=s.replace('</script>',"""const views=document.querySelectorAll('[data-view]'); function selectView(){const hash=location.hash.slice(1);const key=['street','brick'].includes(hash)?hash:'plan';for(const btn of views){const active=btn.dataset.view===key;btn.setAttribute('aria-pressed',active);document.getElementById(btn.dataset.view).hidden=!active;}}
for(const btn of views)btn.addEventListener('click',()=>{history.replaceState(null,'','#'+btn.dataset.view);selectView()});selectView();window.addEventListener('hashchange',selectView)
</script>""")
s=s.replace("history.replaceState(null,'','#'+btn.dataset.view);selectView()","try{history.replaceState(null,'','#'+btn.dataset.view);selectView()}catch(e){for(const item of views){const active=btn===item;item.setAttribute('aria-pressed',active);document.getElementById(item.dataset.view).hidden=!active}}")
sys.stdout.write(s)
