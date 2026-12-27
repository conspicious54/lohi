"""Regenerate selected Denver records. Print to stdout for review, never replace inputs."""

import json
import math
from urllib.parse import urlencode
from urllib.request import urlopen

NORTH = 39.76018
WEST = -105.0093008
N = 111320
E = N * math.cos(math.radians(NORTH))


def project(lon, lat):
    return [round((lon - WEST) * E, 3), round((NORTH - lat) * N, 3)]


def query(service, layer, fields, **args):
    url = (
        "https://services1.arcgis.com/zdB7qR0BtYrg0Xpl/arcgis/rest/services/"
        f"ODC_{service}/FeatureServer/{layer}/query?"
    )
    url += urlencode(dict(f="json", outSR=4326, returnGeometry="true", outFields=fields, **args))
    with urlopen(url, timeout=30) as response:
        data = json.load(response)
    if data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError(f"Check source {url}")
    records = []
    for feature in data["features"]:
        geom = feature["geometry"]
        parts = geom.get("paths") or geom["rings"]
        records.append(
            {**feature["attributes"], "parts": [[project(*p) for p in part] for part in parts]}
        )
    return {"url": url, "records": sorted(records, key=lambda row: row["OBJECTID"])}


def collect():
    outlines = query(
        "PROP_BUILDINGOUTLINES_A",
        111,
        "OBJECTID,BUILDING_I,BLDG_HEIGH,GROUND_ELE",
        where="BUILDING_I IN (38961,38282,38776,38625,38006)",
    )
    parcel = query(
        "PROP_PARCELS_A",
        245,
        "OBJECTID,SITUS_ADDRESS_LINE1",
        where="SITUS_ADDRESS_LINE1='2000 W 30TH AVE'",
    )
    walks = query(
        "TRANS_SIDEWALKS_L",
        143,
        "OBJECTID",
        inSR=4326,
        geometryType="esriGeometryEnvelope",
        geometry=",".join(map(str, [WEST - 207 / E, NORTH - 102 / N, WEST - 162 / E, NORTH - 65 / N])),
    )
    if len([r for r in outlines["records"] if r["BUILDING_I"] == 38961]) != 2:
        raise ValueError("Expected two features for 38961")
    return {
        "source": "City and County of Denver, projected district metres east and south, heights in feet",
        "outlines": outlines,
        "parcel": parcel,
        "sidewalks": walks,
    }


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2))
