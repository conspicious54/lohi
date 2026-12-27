"""Make a self-contained comparison from the matched PNG pairs."""
from base64 import b64encode
from pathlib import Path
import argparse
import struct

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Commons Park • Tree study</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef1e9;color:#153c34;font:16px/1.4 system-ui,sans-serif}
main{max-width:1200px;width:94%;margin:2.3vh auto 3rem}header,nav,.tools,footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
header,footer{justify-content:space-between}h1{font-size:clamp(24px,3.2vw,45px);letter-spacing:-.04em;line-height:1.15;margin:.1em 0 .36em}
small{font-size:12px;letter-spacing:.15em;font-weight:800}button{font:inherit;font-weight:600;padding:.52em .97em;border:1px solid #b0c7bb;background:#fbfcf7;color:inherit;border-radius:30px;cursor:pointer}
button[aria-pressed=true]{color:white;background:#135949;border-color:#135949}button:hover{border-color:#105045}
figure{position:relative;overflow:hidden;margin:14px 0 10px;aspect-ratio:1800/1070;background:#536957;border-radius:12px;--cut:45%}
figure img{position:absolute;inset:0;display:block;width:100%;height:100%;pointer-events:none}
#old{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
#split{position:absolute;left:var(--cut);inset-block:0;width:3px;background:white;box-shadow:0 0 6px #172d2270}
#split:after{content:"↔";display:grid;place-items:center;width:37px;height:37px;border-radius:50%;position:absolute;left:-17px;top:48%;background:white;color:#174538;font-size:24px}
b{position:absolute;top:14px;background:#123a31e6;color:white;font-size:13px;padding:6px 12px;border-radius:7px}
#left{left:12px}#right{right:12px}input{position:absolute;inset:0;opacity:0;width:100%;height:100%;cursor:ew-resize;margin:0}
figure:focus-within{outline:3px solid #dc8524;outline-offset:3px}.tools{gap:5px}.tools button{padding:.33em .76em;font-size:14px}
p{margin:8px 0}.detail{font-size:14px;color:#46665d;max-width:83ch}
@media(max-width:620px){button{font-size:14px}b{top:7px;font-size:11px;padding:4px 8px}#split:after{width:25px;height:25px;left:-11px;top:45%;font-size:17px}}
</style>
<main><header><div><small>LOHI  /  DENVER  /  COMMONS PARK</small><h1>Tree canopy study</h1></div>
<nav aria-label="View"><button id="bank" aria-pressed="true">Riverbank</button>
<button id="meadow" aria-pressed="false">Meadow</button></nav></header>
<figure id="view"><img id="new" alt="Proposed tree forms"><img id="old" alt="Original tree proxies">
<div id="split"></div><b id="left">Before</b><b id="right">After</b>
<input type="range" min="0" max="100" value="45" id="cut" aria-label="Share of original view"></figure>
<footer><div class="tools"><button data-cut="100">Before</button><button data-cut="50">Split</button>
<button data-cut="0">After</button></div><strong>271 tree sites &nbsp;·&nbsp; 366 recorded stems</strong></footer>
<p id="story" aria-live="polite"></p>
<p class="detail">Drag across the image or use the arrow keys. Both views use the same camera and lighting.
Crown sizes, branching and colours are interpretations of historical City and County of Denver records.
This flat study cannot establish in-game clearance.</p></main>
<script>
const images=IMAGES;
const el=id=>document.getElementById(id);
function show(view){
 el('old').src=images[view+'Before'];el('new').src=images[view+'After'];
 el('bank').setAttribute('aria-pressed',view==='Bank');el('meadow').setAttribute('aria-pressed',view==='Meadow');
 el('story').textContent=view==='Bank'?'Compare the open boughs of the ponderosa pines with the upright cottonwood crowns near the river.':
 'Look for the three-stem cottonwood at site 11920 and the lighter honey locusts beside the walk.';
}
function split(value){
 el('cut').value=value;el('view').style.setProperty('--cut',value+'%');
 el('left').hidden=value<20;el('right').hidden=value>80;el('split').hidden=value==0||value==100;
}
el('bank').onclick=()=>show('Bank');el('meadow').onclick=()=>show('Meadow');
el('cut').oninput=e=>split(+e.target.value);
document.querySelectorAll('[data-cut]').forEach(b=>b.onclick=()=>split(+b.dataset.cut));
show('Bank');
</script></html>"""


def generate(root):
    import json
    images = {}
    for view in ("Bank", "Meadow"):
        for phase in ("Before", "After"):
            key = view + phase
            data = (root / (key + ".png")).read_bytes()
            if data[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", data, 16) != (1800, 1070):
                raise ValueError("Expected full-resolution matched views")
            images[key] = "data:image/png;base64," + b64encode(data).decode()
    return PAGE.replace("IMAGES", json.dumps(images))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    (args.folder / "Compare.html").write_text(generate(args.folder), encoding="utf-8")
