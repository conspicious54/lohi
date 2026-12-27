"""Optional spot checks of five public USGS EPT nodes. No point clouds are written."""

import math
from io import BytesIO
from urllib.request import urlopen

import laspy
import numpy as np
from pyproj import Transformer

from survey import NORTH, WEST

SOURCE = "https://usgs-lidar-public.s3.amazonaws.com/CO_DRCOG_2_2020/ept-data/"
NODES = ("7-49-67-63", "8-98-135-126", "9-197-270-253", "10-394-541-507", "11-789-1083-1014")


def sample():
    transformer = Transformer.from_crs(4326, 3857, always_xy=True)
    east0, north0 = transformer.transform(WEST, NORTH)
    scale = math.cos(math.radians(NORTH))
    points = []
    for node in NODES:
        with urlopen(SOURCE + node + ".laz", timeout=40) as response:
            data = laspy.read(BytesIO(response.read()))
        points.append(
            np.array(
                [
                    (np.asarray(data.x) - east0) * scale,
                    (north0 - np.asarray(data.y)) * scale,
                    np.asarray(data.z) - 1600,
                ]
            ).T
        )
    return np.concatenate(points)


def report(xyz):
    x, y, z = xyz.T
    for label, left, top, right, bottom in [
        ("West grade", -209, 65, -205, 67),
        ("East grade", -165, 73, -163, 81),
        ("Bridge", -187, 68.9, -180, 70),
        ("West roof", -204, 72, -192, 84),
        ("East deck", -169, 73, -167, 87),
        ("Head house", -191, 76, -188, 81),
        ("Pergola", -171, 91, -167, 100),
    ]:
        h = z[(x > left) & (x < right) & (y > top) & (y < bottom)]
        print(f"{label:12} n={len(h):4d} median={np.median(h):6.3f} m")
    # High returns inside the diagonal band behind the RV.
    mask = (x > -185) & (x < -169) & (y > 72) & (y < 88) & (abs(x + y + 96.5) < 1.1) & (z > 13)
    print(f"Sign band    n={mask.sum():4d} peak={z[mask].max():8.3f} m")


if __name__ == "__main__":
    report(sample())
