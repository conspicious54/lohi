"""Rebuild the portable route overlay. No external tile or data requests."""
import csv,json,base64
from pathlib import Path
p=Path(__file__).resolve().parent
m=json.loads((p/'Camera.json').read_text())
r=json.loads((p/'MeshChecks.json').read_text())['routes']
def project(u,v):
 return [round(a+u*(b-a)/400+v*(c-a)/400,2) for a,b,c in zip(m['origin'],m['alongU'],m['alongV'])]
for d in r.values():d['points']=[]
for row in csv.DictReader((p/'WalkTargets.csv').open()):
 r[row['route']]['points'].append(project(float(row['u_m']),float(row['v_m'])))
notes=['The paved circuit follows the edge of the meadow, turns by the river and returns through the pine stand.',
'This longer circuit follows the outer fork and the natural surface of trail 229.',
'The flared pad ends 2.63 m from trail 233 in the model. Turn around here. The city plan shows separate routes.',
'The three-foot-wide spur is the tightest route. Check its side clearance in the game before routing bike traffic here.',
'This return follows trail 423 toward 19th Street and turns at the fork before the end of the study.']
for d,n in zip(r.values(),notes):d['note']=n
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Commons Park · Five walks</title>
<style>*{box-sizing:border-box}body{background:#f9f7ef;margin:0 auto;font:16px/1.4 system-ui,sans-serif;color:#143e3e;max-width:1170px;padding:1rem}header,section,footer{display:flex;justify-content:space-between;align-items:center;gap:1rem}header{border-bottom:1px solid #a5b1a9;padding:.55rem 0;letter-spacing:.15em;font: bold .72rem monospace;text-transform:uppercase}h1{font:500 clamp(2.3rem,5vw,3.65rem) Georgia,serif;letter-spacing:-.035em;margin:.8rem 0}nav{display:flex;gap:.35rem;flex-wrap:wrap}button{cursor:pointer;border:1px solid #b0c0b7;padding:.5em .8em;font:inherit;font-size:.88rem;background:none;color:inherit;border-radius:.35em}button[aria-pressed=true]{color:#fff;background:#125956;border-color:#125956}svg{display:block;width:100%;margin-top:.8rem;background:#d0cfc9;border-radius:.4rem}section strong{color:#a44825;font-variant-numeric:tabular-nums}section{flex-wrap:wrap;gap:.1rem}footer{display:block;border-top:1px solid #b0c0b7;font-size:.85rem;color:#516961;padding:1rem 0;margin-top:1em}p{margin:.55em 0}.stats{display:flex;gap:1em;margin-top:.58rem;flex-wrap:wrap}#figure{position:relative}#figure span{position:absolute;top:2%;left:4%;font-size:clamp(.6rem,1.6vw,.95rem);letter-spacing:.18em;color:#17525a}#figure em{position:absolute;bottom:4%;right:4%;font-size:clamp(.67rem,1.6vw,.95rem)}@media(max-width:580px){header{letter-spacing:.04em}body{font-size:.92rem;padding:.7rem}button{font-size:.83rem}.stats{gap:.6em}h1{font-size:2rem}}</style>
<header><span>LoHi • Denver</span><span>16th → 19th Street</span></header>
<section><h1>Five walks in Commons Park</h1><span>Blender study · 271 tree sites</span></section>
<nav aria-label="Choose a horizontal walk trace"></nav>
<div id="figure"><svg viewBox="0 0 1780 1040" role="img" aria-label="Selected walking route over the park model"><image width="1780" height="1040" href="data:image/png;base64,IMAGE"/><g fill="none" stroke-linejoin="round" stroke-linecap="round"><path id="halo" stroke="#fff8d7" stroke-width="15"/><path id="path" stroke="#bb4529" stroke-width="8"/><circle id="start" r="13" stroke="#fff" stroke-width="5" fill="#b73b26"/><circle id="traveler" r="10" fill="#ffffff" stroke="#17463d" stroke-width="5"/></g></svg><span>South Platte River</span><em>Little Raven Street side</em></div>
<div class="stats" aria-live="polite"></div><p id="note"></p>
<footer>The dot tracks distance along the overhead trace. The figures measure the proposed geometry in plan. Returns count both directions. Current elevation, trees and game collision still need checking.<br>City and County of Denver · USGS · ParkArt Commons Park</footer>
<script>const routes=DATA;const $=s=>document.querySelector(s);let raf=null;function select(key){cancelAnimationFrame(raf);for(const b of document.querySelectorAll('button'))b.setAttribute('aria-pressed',b.textContent===key);const r=routes[key];const points=r.points;const path=$('#path');for(const a of [path,$('#halo')])a.setAttribute('d','M'+points.join(' L'));const start=$('#start');start.setAttribute('cx',points[0][0]);start.setAttribute('cy',points[0][1]);$('.stats').innerHTML='<b>'+r.lengthM.toFixed(2)+' m</b><span>'+r.targets+' targets</span><span>'+r.minLateralClearanceM.toFixed(2)+' m to nearest path edge</span>';$('#note').textContent=r.note;const t=performance.now();const ball=$('#traveler');const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;ball.style.display=reduced?'none':'';if(!reduced){const length=path.getTotalLength();function frame(now){const pct=Math.min(1,(now-t)/12000);const p=path.getPointAtLength(length*pct);ball.setAttribute('cx',p.x);ball.setAttribute('cy',p.y);if(pct<1)raf=requestAnimationFrame(frame)}raf=requestAnimationFrame(frame)}}
for(let key of Object.keys(routes)){let b=document.createElement('button');b.textContent=key;b.onclick=()=>select(key);$('nav').appendChild(b)} select(Object.keys(routes)[0])
</script></html>"""
(p/'Walks.html').write_text(page.replace('DATA',json.dumps(r,separators=(',',':'))).replace('IMAGE',base64.b64encode((p/'Commons.png').read_bytes()).decode()))
