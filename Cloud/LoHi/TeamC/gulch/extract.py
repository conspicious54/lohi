"""Reproduce the small district-metre input from a full survey and River/South."""
import argparse
import json
from pathlib import Path

import shapely as sh

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("survey", type=Path)
parser.add_argument("south", type=Path)
parser.add_argument("out", type=Path)
args = parser.parse_args()
district = json.loads((args.survey / "DistrictXY.json").read_text())
south = json.loads(args.south.read_text())
trees = json.loads((args.survey / "ReviewXY.json").read_text())
if district["axes"] != ["east", "south"] or district["origin"] != [-105.0093008, 39.76018]:
    raise ValueError("Unexpected district frame")


def feature(layer, key):
    record, = [f for f in district["layers"][layer] if f["props"]["OBJECTID"] == key]
    kind, coords = record["geom"]
    return record["props"], sh.geometry.shape(dict(type=kind, coordinates=coords))


def polygons(geometry):
    # Keep holes and split parts, with sub-decimetre simplification for habitat only.
    def ring(line):
        return [[round(x, 3), round(y, 3)] for x, y in line.coords]

    return [[ring(p.exterior), *map(ring, p.interiors)] for p in sh.get_parts(geometry)
            if p.geom_type == "Polygon" and p.area > .05]


paths = {}
for key in ("5714c", "5714b", "5714a", "5713", "1585"):
    route = south["lines"][key]
    p, g = feature("Trails", route["id"])
    xy = route["xy"][::-1]
    if (sh.LineString(xy).difference(g).length > .001 or
            route["surface"] != "Concrete" or p["WIDTH_FT"] != route["width_ft"]):
        raise ValueError(f"Survey/extract mismatch on {key}")
    paths[key] = dict(width=route["width_m"], xy=xy)
p, spur = feature("Trails", 5715)
if p["TYPE_CLASS"] != "Park Circulation" or p["SURFACE_TYPE"] != "Concrete":
    raise ValueError("Review 5715")
paths["5715"] = dict(width=p["WIDTH_FT"] * .3048, xy=list(spur.coords))
network = sh.union_all([sh.LineString(v["xy"]) for v in paths.values()])
structures = {s["id"]: s["outline"] for s in south["structures"]
              if s["id"] in (31, 230, 485, 587, 740, 742)}
bank = {k: polygons(feature("Land", k)[1].simplify(.075))
        for k in (871, 872, 873, 874)}
water = polygons(feature("Water", 7153282)[1].intersection(sh.box(-800, 1910, -592, 2469.078)))
sites = [t for t in trees if network.distance(sh.Point(t["x"], t["y"])) < 15]
hold, = [g for g in south["gaps"] if g["xy"][0] == paths["1585"]["xy"][-1]]
if hold["enabled"]:
    raise ValueError("Review Colfax")
with args.out.open("x") as file:
    json.dump(dict(paths=paths, structures=structures, land=bank, river=water,
                   trees=sites, colfax_hold=hold["xy"]), file, separators=(",", ":"))
    file.write("\n")
