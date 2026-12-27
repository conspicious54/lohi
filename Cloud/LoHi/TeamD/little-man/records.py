"""Read-only, optional online check of the local site excerpt against Denver Open Data."""

import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely import LineString, Polygon

PORTAL = "https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/"
ORIGIN = (-151.629, 80.587)


def get(layer, where, fields):
    query = urlencode(
        {"where": where, "outFields": fields, "outSR": 4326, "returnGeometry": "true", "f": "json"}
    )
    with urlopen(PORTAL + layer + "/query?" + query, timeout=30) as response:
        result = json.load(response)
    if result.get("exceededTransferLimit") or not result.get("features"):
        raise ValueError("Missing or incomplete records for " + layer)
    return result["features"]


def local(points):
    for lon, lat in points:
        yield (
            (lon + 105.0093008) * 111320 * math.cos(math.radians(39.76018)) - ORIGIN[0],
            ORIGIN[1] + (lat - 39.76018) * 111320,
        )


def verify():
    site = json.loads(Path(__file__).with_name("site.json").read_text())
    expected = {b["id"]: b for b in site["buildings"]}
    if (
        set(expected) != {38776, 38961, 38703, 1319124, 38625}
        or tuple(site["district_m"]) != ORIGIN
    ):
        raise ValueError("Unexpected identity or anchor")

    def compare(a, b, label):
        delta = a.hausdorff_distance(b)
        if not delta <= 0.002:
            raise ValueError(f"{label} has moved by {delta:.3f} m")
        print(label, "within 2 mm of rounded local vertices")

    buildings = get(
        "ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111",
        "BUILDING_I IN (38776,38961,38703,1319124,38625)",
        "BUILDING_I,BLDG_HEIGH,GROUND_ELE",
    )
    for code, b in expected.items():
        parts = [f for f in buildings if f["attributes"]["BUILDING_I"] == code]
        # Only the largest exterior ring is used for each preview mass.
        f = max(parts, key=lambda f: Polygon(f["geometry"]["rings"][0]).area)
        attrs = f["attributes"]
        if (attrs["BLDG_HEIGH"], attrs["GROUND_ELE"]) != (b["height_ft"], b["ground_ft"]):
            raise ValueError(f"Height record changed for {code}")
        compare(Polygon(local(f["geometry"]["rings"][0])), Polygon(b["outline"]), code)
    parcels = get(
        "ODC_PROP_PARCELS_A/FeatureServer/245",
        "SITUS_ADDRESS_LINE1='1575 BOULDER ST'",
        "SITUS_ADDRESS_LINE1",
    )
    compare(Polygon(local(parcels[0]["geometry"]["rings"][0])), Polygon(site["parcel"]), "Parcel")
    roads = get(
        "ODC_TRANS_STREET_L/FeatureServer/145",
        "OBJECTID IN (368142,350905,368225)",
        "OBJECTID,FULLNAME",
    )
    if {f["attributes"]["FULLNAME"] for f in roads} != set(site["streets"]):
        raise ValueError("Centerline IDs have changed")
    for f in roads:
        street = f["attributes"]["FULLNAME"]
        compare(
            LineString(local(f["geometry"]["paths"][0])),
            LineString(site["streets"][street]),
            street,
        )


if __name__ == "__main__":
    verify()
