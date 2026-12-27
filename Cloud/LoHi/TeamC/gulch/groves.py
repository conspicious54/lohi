"""Private placement candidates for existing Grove foliage. No tree meshes."""
import csv

import numpy as np
import shapely as sh

from geometry import CHANNEL, HOLDS, LIMIT, RIVER, SOURCE, WALK

SPECIES = {"Cottonwood, Plains", "Cottonwood, Narrowleaf"}


def export(out, bank_triangles):
    ground = sh.STRtree(sh.polygons(bank_triangles[:, :, :2]))
    excluded = HOLDS | WALK | RIVER | CHANNEL
    sites = []
    transforms = []
    trunks = []
    for t in SOURCE["trees"]:
        x, y = t["x"], t["y"]
        site, species = t["site_id"], t["species"]
        p = sh.Point(x, y)
        hits = ground.query(p, predicate="intersects")
        if species not in SPECIES:
            reason = "hold for species match"
        elif not LIMIT.contains(p.buffer(.4)) or len(hits) == 0:
            reason = "hold at study limit"
        elif excluded.distance(p) < 2:
            reason = "hold near exclusion"
        else:
            # Interpolate the exported triangle at the inventory XY, including
            # shoulder grading. The actual runtime surface still needs a trace.
            a, b, c = bank_triangles[hits[0]]
            normal = np.cross(b-a, c-a)
            z = a[2] - (normal[0]*(x-a[0]) + normal[1]*(y-a[1])) / normal[2]
            idx = int(site)
            height = 8.5 + .25*(idx % 11)
            scale = height/10
            xyz = [f"{v * 100:.3f}" for v in (x, y, z)]
            transforms.append([idx % 3, *xyz, f"{scale:.3f}", (idx*137) % 360])
            trunks.append([len(transforms), site, *xyz, f"{24*scale:.3f}"])
            sites.append([site, species, x, y, "candidate", len(transforms), height])
            continue
        sites.append([site, species, x, y, reason, "", ""])

    def save(name, rows):
        with (out / name).open("x", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows(rows)

    save("Gulch.trees", transforms)
    save("GulchSites.csv", [["site_id", "species", "x_m", "y_m", "review",
                             "grove_row", "height_m"], *sites])
    save("GulchTrunks.csv", [["grove_row", "site_id", "x_cm", "y_cm", "z_cm",
                              "review_radius_cm"], *trunks])
    print(len(transforms), "cottonwood candidates,", len(sites)-len(transforms), "held sites")
