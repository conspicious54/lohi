"""Optional refresh of the small public source extracts for the north frontage."""
import argparse
import csv
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

STREETS = {350194, 352339, 354141, 347648, 363580, 350856, 352269}
FIELDS = ("BUILDING_I", "BLDG_HEIGH", "GROUND_ELE")
LAYER = ("https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/"
         "ODC_PROP_BUILDINGOUTLINES_A/FeatureServer/111/query")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path, help="LoHi source root with generated Survey files")
    parser.add_argument("output", type=Path, help="New directory for review")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new directory to avoid changing the pinned fixtures")
    sys.path.insert(0, str(args.kit / "Neighborhood/Review"))
    from City34 import geo, project

    query = dict(geometry=",".join(map(str, geo(-433, -424) + geo(-298, -540))),
                 geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326,
                 outFields=",".join(FIELDS), returnGeometry="true", f="json")
    url = LAYER + "?" + urlencode(query)
    with urlopen(url, timeout=30) as response:
        data = json.load(response)
    if data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError("Incomplete building query")
    records = []
    for feature in data["features"]:
        record = {k: feature["attributes"][k] for k in FIELDS}
        record["rings"] = [[project(*p) for p in ring] for ring in feature["geometry"]["rings"]]
        records.append(record)
    outlines = dict(source="City and County of Denver, Building Outlines 2022",
                    units="district metres east and south, heights and ground elevations in feet",
                    query=url, records=sorted(records, key=lambda r: r["BUILDING_I"]))
    root = args.kit / "Survey"
    district = json.loads((root / "DistrictXY.json").read_text())
    streets = [s for s in district["layers"]["Streets"] if s["props"]["OBJECTID"] in STREETS]
    if len(streets) != len(STREETS) or district["origin"] != [-105.0093008, 39.76018]:
        raise ValueError("Review Survey alignment or identifiers")
    trees = []
    with (root / "Trees.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            x, y = float(row["x"]), float(row["y"])
            if -432 < x < -300 and -524 < y < -476:
                trees.append(dict(site=int(row["site_id"]), species=row["species"],
                                  x=x, y=y, date=row["inventory_date"]))
    context = dict(source="City and County of Denver, LoHi Survey street and tree clip",
                   origin=district["origin"], axes=district["axes"], units=district["units"],
                   streets=streets, trees=trees)
    args.output.mkdir()
    for name, payload in [("outlines", outlines), ("context", context)]:
        (args.output / (name + ".json")).write_text(json.dumps(payload, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
