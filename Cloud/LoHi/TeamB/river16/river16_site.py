"""District metres from public WGS84 control points. No Blender or GIS dependency."""

import math

# Survey/fetch.py precision. Denver bridge 503, D-02-PR-068.
NW_EDGE = ((-105.00709228, 39.75660823), (-105.00706251, 39.75663600))
SE_EDGE = ((-105.00645005, 39.75616161), (-105.00648140, 39.75613767))
LENGTH = 242 * 0.3048
WALK = 10.4 * 0.3048
DECK = 12 * 0.3048  # Denver trail 1626
TRAIL = ((-105.00708780, 39.75663170), (-105.00647877, 39.75615786))
# Individual segments bracketing the axis, followed by independent station targets.
SECTIONS = {
    "trail 2869": ((-105.00691763, 39.75661239), (-105.00697288, 39.75654034), 12.519),
    "NHD 7153282 NW": ((-105.00710753, 39.75628462), (-105.00690800, 39.75655369), 16.758),
    "NHD 7153282 SE": ((-105.00663773, 39.75632829), (-105.00677313, 39.75616362), 50.323),
    "trail 226": ((-105.00655909, 39.75621485), (-105.00652982, 39.75624361), 63.134),
}


def district(point):
    lon, lat = point
    return (lon + 105.0093008) * 111320 * math.cos(math.radians(39.76018)), (39.76018 - lat) * 111320


def midpoint(edge):
    a, b = map(district, edge)
    return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


NW, SE = midpoint(NW_EDGE), midpoint(SE_EDGE)
MAPPED = math.dist(NW, SE)
DX, DY = (SE[0] - NW[0]) / MAPPED, (SE[1] - NW[1]) / MAPPED
INSET = (MAPPED - LENGTH) / 2
X, Y = NW[0] + INSET * DX, NW[1] + INSET * DY
YAW = -math.atan2(DY, DX)  # Blender Y is north, district Y is south.


def local(point):
    x, y = district(point)
    return (x - X) * DX + (y - Y) * DY, (x - X) * DY - (y - Y) * DX


# Interpolate 10 m back along the last segment of Promenade 3446.
p, q = local((-105.00729607, 39.75678945)), local(TRAIL[0])
PROMENADE = (-10, p[1] + (q[1] - p[1]) * (-10 - p[0]) / (q[0] - p[0]), 30 * 0.3048)
# First vertex beyond the approach on Commons Park path 225.
COMMONS = (*local((-105.00640788, 39.75610757)), 10 * 0.3048)


def check_site():
    if abs(MAPPED - 74.204) > 0.001 or abs(math.degrees(YAW) + 45.138) > 0.001:
        raise ValueError("Bridge axis changed")
    print(f"District start ({X:.3f}, {Y:.3f}), end ({X + DX * LENGTH:.3f}, {Y + DY * LENGTH:.3f})")
    for point, end in zip(TRAIL, (0, LENGTH)):
        station, offset = local(point)
        print(f"Trail 1626 end relative to model, along {station - end:.3f} m, across {offset:.3f} m")
        if abs(offset) > 0.15 or abs(station - end) > 1.61:
            raise ValueError("Outside reference trail fit")
    for label, (a, b, target) in SECTIONS.items():
        (s, t), (u, v) = local(a), local(b)
        if t * v >= 0:
            raise ValueError(f"{label} misses axis")
        crossing = s + (u - s) * t / (t - v)
        print(f"{label} at {crossing:.3f} m")
        if abs(crossing - target) > 0.001 or not 0 < crossing < LENGTH:
            raise ValueError(f"{label} crossing changed")


if __name__ == "__main__":
    check_site()
