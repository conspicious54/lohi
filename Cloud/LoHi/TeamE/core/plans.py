"""Team E core roof plans in LoHi district metres (east, south).

The Denver Building Outlines layer identifies *parts* by OBJECTID.
Only these five roof records are represented. Shared corners have one
coordinate so that the joined shell has no coincident party walls.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tower:
    building_id: int
    ground_ft: int
    corners: tuple
    roofs: tuple  # (OBJECTID, metres above ground, corner indices)


REPUBLIC = Tower(
    6659, 5230,
    ((1803.06, 1848.37), (1759.16, 1892.40),
     (1732.26, 1865.36), (1776.16, 1821.32)),
    ((2349072, 217.6, (0, 1, 2, 3)),),
)

# The two upper prisms interlock. Keep the offset, the west shoulders
# and the small south notches. Allow a little space for adjoining roofs.
CALIFORNIA = Tower(
    13496, 5221,
    (
        (1681.83, 1367.09), (1687.99, 1373.35), (1688.24, 1398.04),
        (1681.95, 1404.23), (1669.60, 1404.28), (1657.49, 1404.33),
        (1651.32, 1397.90), (1651.21, 1373.45), (1657.35, 1367.20),
        (1668.32, 1367.15), (1700.18, 1373.29), (1706.39, 1379.57),
        (1706.50, 1404.17), (1700.19, 1410.45), (1675.77, 1410.56),
        (1673.75, 1408.50), (1668.85, 1413.37), (1665.46, 1409.92),
        (1662.76, 1412.60), (1656.37, 1406.11), (1651.48, 1410.96),
        (1639.09, 1398.35), (1639.09, 1373.74), (1645.27, 1367.60),
        (1645.77, 1416.48), (1632.92, 1404.77), (1632.91, 1368.35),
        (1639.33, 1361.84), (1663.50, 1361.84),
        (1664.67, 1404.31),
    ),
    (
        (2095843, 216.1, (0, 1, 2, 3, 4, 29, 5, 6, 7, 8, 9)),
        (2095842, 203.3, (4, 3, 2, 1, 10, 11, 12, 13, 14, 15)),
        # Two slim steps inside the southwest record resolved by USGS 3DEP.
        (2095845, 184.9, (29, 4, 15, 16, 17)),
        (2095845, 158.8, (5, 29, 17, 18, 19)),
        (2095845, 110.9, (8, 7, 6, 5, 19, 20, 21, 22, 23)),
        (2095841, 58.8, (9, 8, 23, 22, 21, 20, 24, 25, 26, 27, 28)),
    ),
)

TOWERS = {'republic': REPUBLIC, 'california': CALIFORNIA}


def perimeter(tower, height):
    """Return the outside loop through a horizontal slice of one tower."""
    edges = set()
    for _, top, loop in tower.roofs:
        if top < height:
            continue
        for i, j in zip(loop, loop[1:] + loop[:1]):
            if (j, i) in edges:
                edges.remove((j, i))
            else:
                edges.add((i, j))
    following = dict(edges)
    loop = [min(following)]
    while loop[-1] in following:
        loop.append(following.pop(loop[-1]))
    assert len(loop) == len(edges) + 1 and loop[-1] == loop[0]
    return loop[:-1]
