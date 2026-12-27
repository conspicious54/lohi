"""Write a labeled, offline SVG from the pinned source outlines and Survey clip."""
import argparse
from html import escape
import json
from pathlib import Path

from shapely import LineString, Polygon
from shapely.ops import nearest_points

from block import FOOT, HERE, select


def plan(previous):
    rows, excluded = select(previous)
    source = json.loads((HERE / "outlines.json").read_text())["records"]
    survey = json.loads((HERE / "context.json").read_text())
    ids = [r["BUILDING_I"] for r in rows]
    scale = 11
    ink, field, gray, teal, gold = "#193438", "#f9f7f1", "#e2e2da", "#126c68", "#b65329"
    x = lambda v: round(920 + (v + 365.5) * scale, 2)
    y = lambda v: round(169 + (v + 531) * scale, 2)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1840" height="1390" viewBox="0 0 1840 1390">',
           '<title>West 34th Avenue, north frontage between Wyandot and Vallejo</title>',
           '<desc>Nine teal footprints with Denver building IDs and recorded heights. '
           'Three earlier study footprints south of the street appear in orange.</desc>',
           '<defs><clipPath id="extent"><rect y="169" width="1840" height="1070"/></clipPath></defs>',
           f'<rect width="1840" height="1390" fill="{field}"/>',
           '<g font-family="DejaVu Sans, sans-serif">']
    add = svg.append

    def label(px, py, text, size=22, fill=ink, anchor="start", weight=400, rotate=0):
        add(f'<text x="{px}" y="{py}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" transform="rotate({rotate} {px} {py})">{escape(str(text))}</text>')

    def points(coords):
        return " ".join(f"{x(px)},{y(py)}" for px, py in coords)

    add(f'<rect width="1840" height="169" fill="{ink}"/>')
    label(52, 49, "LOHI     /     DENVER     /     BUILDING OUTLINES 2022", 20, "#9dd7cd", weight=700)
    label(48, 119, "West 34th Avenue", 58, field, weight=700)
    label(1788, 75, "North frontage", 36, field, "end", 700)
    label(1788, 114, "Denver building ID  •  Recorded height in metres", 23, "#b9dbcf", "end")
    add('<g clip-path="url(#extent)">')
    for r in source:
        key = r["BUILDING_I"]
        fill = teal if key in ids else gold if key in excluded else gray
        line = ink if key in ids else "#874226" if key in excluded else "#c7c9c1"
        add(f'<polygon fill="{fill}" stroke="{line}" stroke-width="1.6" points="{points(r["rings"][0])}"/>')
    for street in survey["streets"]:
        coords = points(street["geom"][1])
        add(f'<polyline points="{coords}" fill="none" stroke="#82938c" stroke-width="2.5" stroke-dasharray="11 7"/>')
    for t in survey["trees"]:
        add(f'<circle cx="{x(t["x"])}" cy="{y(t["y"])}" r="7" fill="#79a156" stroke="#375937" stroke-width="2"/>')

    for r in source:
        key = r["BUILDING_I"]
        if key not in ids + excluded:
            continue
        north = key in ids
        sy = -498 if north else -453.8
        outline = Polygon(r["rings"][0])
        segment = outline.intersection(LineString([(-447, sy), (-283, sy)]))
        cx, cy = x(segment.centroid.x), y(sy)
        label(cx, cy, key, 18, "white", "middle", 700)
        if north:
            label(cx, cy + 26, f'{r["BLDG_HEIGH"] * FOOT:.2f}', 18, "#d9f2e8", "middle")
    a, b = nearest_points(*(Polygon(r["rings"][0]) for r in rows[:2]))
    cx, cy = x((a.x + b.x)/2), y((a.y + b.y)/2)
    add(f'<circle cx="{cx}" cy="{cy}" r="12" stroke="#ffca63" stroke-width="5" fill="none"/>')
    add(f'<path d="M {cx} {cy-12} v -32 h 43" fill="none" stroke="#ffca63" stroke-width="3"/>')
    add(f'<rect x="{cx+39}" y="{cy-63}" width="126" height="37" rx="5" fill="#ffd177"/>')
    label(cx+102, cy-38, f"{a.distance(b):.3f} m", 20, ink, "middle", 700)
    for sx, sy, street, rot in [(-433.25, -497, "N WYANDOT ST", -90),
                                 (-297.72, -496, "N VALLEJO ST", -90),
                                 (-365.5, -474.18, "W 34TH AVE", 0)]:
        px, py = x(sx), y(sy)
        add(f'<rect x="{px-132}" y="{py-24}" width="264" height="48" fill="{field}" '
            f'transform="rotate({rot} {px} {py})"/>')
        label(px, py+8, street, 23, ink, "middle", 700, rot)
    add('</g>')
    label(63, 236, "N", 23, ink, "middle", 700)
    add(f'<path fill="{ink}" d="M63 250 l-13 49 13 -10 13 10 Z"/>')
    add(f'<rect y="1239" width="1840" height="151" fill="{ink}"/>')
    for px, hue, text in [(54, "#53b3a8", "New frontage"), (307, "#f19461", "West34 source"),
                          (583, gray, "Other outlines"), (852, "#9dc579", "2015 tree points"),
                          (1161, "#ffd177", "Closest gap")]:
        add(f'<rect x="{px}" y="1275" width="23" height="23" rx="3" fill="{hue}"/>')
        label(px+36, 1294, text, 22, field)
    label(53, 1354, "City and County of Denver   /   Street centerlines shown dashed   /   Review only", 20, "#bad3cb")
    add(f'<path stroke="{field}" stroke-width="4" d="M1512 1294 h220 m-220 -11 v22 m110 -22 v22 m110 -22 v22"/>')
    for i in range(3):
        label(1512 + i*110, 1336, str(i*10) + (" m" if i == 2 else ""), 19, field, "middle")
    add("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", type=Path, default=HERE.parent / "Review/city.json")
    print(plan(parser.parse_args().previous), end="")
