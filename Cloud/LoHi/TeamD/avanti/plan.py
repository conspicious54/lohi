"""Measure the complete exported overhead silhouette including rails and eaves."""

import json
import sys
from pathlib import Path

from shapely import LineString, Polygon, box, union_all
from shapely.affinity import rotate, translate

from survey import BOUNDS, ORIGIN, OUTLINE, PARCEL, PECOS, YAW


def audit(folder):
    faces = json.loads((folder / "faces.json").read_text())
    mesh = translate(
        rotate(
            union_all([Polygon(f) for f in faces], grid_size=0.001),
            YAW,
            origin=(0, 0),
            use_radians=True,
        ),
        *ORIGIN,
    )
    guide = Polygon(OUTLINE)
    coverage = mesh.intersection(guide).area / guide.area
    assert mesh.is_valid and coverage > 0.986
    separation = {k: mesh.distance(box(*bounds)) for k, bounds in BOUNDS.items()}
    assert min(separation.values()) > 4.0
    distance = mesh.distance(LineString(PECOS))
    assert distance > 9.25
    parcel = Polygon(PARCEL)
    assert parcel.covers(mesh)
    return {
        "BUILDING_I": 45520,
        "outline_m2": guide.area,
        "complete_projection_m2": mesh.area,
        "outline_covered_fraction": coverage,
        "outside_outline_m2": mesh.difference(guide).area,
        "outside_parcel_m2": mesh.difference(parcel).area,
        "neighbor_gap_m": separation,
        "Pecos_centerline_gap_m": distance,
    }


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
