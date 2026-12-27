"""Embed matched frames and per-view estimates in an offline gallery."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import struct

from sightline import choose, info, project

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Commons Park • Tree detail</title>
<style>
body{max-width:1160px;width:94%;margin:3vh auto;background:#f4f3ec;color:#173733;font:16px/1.45 system-ui,sans-serif}
header,nav,footer{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
small{font-weight:700;letter-spacing:2px}h1{margin:2px 0;font-size:clamp(26px,4vw,44px);letter-spacing:-.04em}
nav{gap:5px}button{font:inherit;color:inherit;border:1px solid #a6c0b7;background:#fff;border-radius:50px;padding:.44em .88em;cursor:pointer}
button[aria-pressed=true]{background:#154b42;color:white}button:focus-visible{outline:3px solid #d67d31}
img{display:block;width:100%;height:auto;margin:15px 0;border-radius:10px}p{margin:6px 0;max-width:90ch}
footer{font-size:clamp(16px,2vw,21px)}#guide{font-size:14px;color:#395953}
@media(max-width:500px){button{font-size:14px}footer{gap:4px}}
</style>
<header><div><small>COMMONS PARK   /   PATH 420</small><h1>How much detail survives?</h1></div>
<nav aria-label="Tree level"></nav></header>
<img id="frame" width="1600" height="900" alt="Matched view through trees on path 420">
<footer aria-live="polite"><strong id="label"></strong><span id="counts"></span></footer>
<p id="summary"></p>
<p id="guide">Each frame uses the same trail camera. The counts cover 26 candidate trees in the view,
before occlusion, batching or extra passes. Primitives estimate potential submissions.
Actual engine draw calls and frame times remain unmeasured.</p>
<script>
const levels=LEVEL_DATA;
const el=id=>document.getElementById(id);
function show(key){
 const item=levels[key];el('frame').src=item.png;el('label').textContent=key+' detail';
 el('counts').textContent=item.triangles.toLocaleString('en-US')+' triangles  ·  '+item.primitives+' primitives';
 el('summary').textContent=item.summary;
 document.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.textContent===key));
}
for(const key in levels){const b=document.createElement('button');b.textContent=key;
 b.onclick=()=>show(key);document.querySelector('nav').appendChild(b)}
show('Mixed');
</script></html>"""


def make(near, folder, images):
    _, view = choose(near, folder)
    text = {
        "Near": "All trees use the detailed branch and leaf geometry.",
        "Mixed": "Eight near, thirteen middle and five far trees, chosen by projected height.",
        "Middle": "Merged leaf clusters keep the main branches and reduce the number of small gaps.",
        "Far": "A stress test at walking distance. Look for angular crowns and wider gaps between pine tiers.",
    }
    data = {}
    for name, summary in text.items():
        if name == "Mixed":
            counts = view["mixed_triangles"], view["mixed_primitives"]
        else:
            layer = info(near if name == "Near" else folder/(name+".glb"))
            rows = [r for r in layer.values() if project(r[0])[0]]
            counts = sum(r[1] for r in rows), sum(r[2] for r in rows)
        image = (images/(name+".png")).read_bytes()
        if image[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack_from(">II", image, 16) != (1600, 900):
            raise ValueError("Expected a matched 1600 by 900 PNG")
        data[name] = dict(summary=summary, triangles=counts[0], primitives=counts[1],
                          png="data:image/png;base64,"+b64encode(image).decode())
    with (images/"Compare.html").open("x", encoding="utf-8") as file:
        file.write(PAGE.replace("LEVEL_DATA", json.dumps(data)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("near", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("images", type=Path)
    args = parser.parse_args()
    make(args.near, args.folder, args.images)
