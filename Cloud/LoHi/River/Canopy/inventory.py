"""Check Commons records against the archived Denver inventory and extract stem counts."""
import argparse
from collections import Counter
import csv
import json
from math import dist, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / "Commons"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def indexed(rows, key):
    table = {}
    for row in rows:
        site = row[key]
        require(site not in table, f"Duplicate site {site}")
        table[site] = row
    return table


def inventory():
    records = indexed(json.loads((SOURCE / "Trees.json").read_text()), "id")
    require(len(records) == 271, "Unexpected number of Commons sites")
    for row in records.values():
        u, v = row["u"], row["v"]
        district = (.402 + (u+v)/sqrt(2), 205.975 + (v-u)/sqrt(2))
        require(dist(district, (row["x"], row["y"])) < .002, "Coordinate mismatch")
    return records


def crosscheck(root):
    records = inventory()
    with (root / "Commons.csv").open(newline="") as file:
        screened = indexed(csv.DictReader(file), "site_id")
    features = json.loads((root / "Source/Trees.geojson").read_text())["features"]
    raw = indexed((f["properties"] for f in features if f["properties"]["SITE_ID"] in records), "SITE_ID")
    require(records.keys() == raw.keys() and records.keys() <= screened.keys(), "Missing survey rows")
    for key, row in records.items():
        src, full = screened[key], raw[key]
        require(src["screen"] == "review" and full["LOCATION_NAME"] == "Commons Park", "Site screening")
        for axis in ("u", "v", "x", "y"):
            require(row[axis] == float(src[axis]), f"Moved site {key}")
        for field, col, prop in [("species", "species", "SPECIES_COMMON"),
                                 ("diameter", "diameter_class", "DIAMETER"),
                                 ("date", "inventory_date", "INVENTORY_DATE")]:
            require(row[field] == src[col] == full[prop], f"Changed {field} at {key}")
        require(1 <= int(full["STEMS"]) <= 10, "Review stem count")
    stems = {key: int(val["STEMS"]) for key, val in sorted(raw.items())}
    return dict(source="City and County of Denver, Parks, Medians, and Parkway Trees",
                sites=len(records), stems=sum(stems.values()),
                survey_years=dict(sorted(Counter(t["date"][:4] for t in records.values()).items())),
                single_stem=sum(v == 1 for v in stems.values()),
                multistem={key: v for key, v in stems.items() if v > 1})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path)
    parser.add_argument("--print", action="store_true")
    args = parser.parse_args()
    result = crosscheck(args.survey)
    if args.print:
        print(json.dumps(result, indent=2))
    else:
        require(result == json.loads((HERE / "stems.json").read_text()), "Review changed inventory")
        print(f'Matched {result["sites"]} survey records and {result["stems"]} stems')
