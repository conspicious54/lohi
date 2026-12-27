"""Selected City and County of Denver controls, in district east/north metres.

Use south = -north when comparing with LoHi. See README for layer and query.
"""

import math

ORIGIN = (254.772, 214.515)
YAW = math.atan2(0.151, 37.063)
OUTLINE = [
    (270.842, 214.582),
    (256.349, 214.523),
    (254.445, 216.223),
    (254.359, 237.398),
    (283.718, 237.518),
    (291.422, 237.549),
    (291.479, 223.504),
    (289.754, 223.497),
    (284.056, 223.474),
    (284.059, 221.250),
    (283.900, 221.249),
    (270.815, 221.235),
    (270.826, 218.654),
]
HEIGHT_FT = 20
PARCEL = [(254.44, 214.349), (291.735, 214.347), (291.736, 244.881), (254.441, 244.883)]
# Outer rectangles conservatively cover the nearby outlines. Used for tests only.
BOUNDS = {
    45365: (296.03, 214.35, 334.0, 221.79),
    45510: (303.50, 230.13, 310.77, 236.74),
    45584: (297.30, 237.73, 301.43, 241.0),
    1508213: (197.69, 214.58, 235.69, 239.94),
}
PECOS = [(244.68, 207.34), (244.64, 284.54)]


def local(x, y):
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return (
        math.cos(YAW) * dx + math.sin(YAW) * dy,
        -math.sin(YAW) * dx + math.cos(YAW) * dy,
    )
