"""Masonry envelope, closed storefronts, entry and approach. District metres."""

from forms import box, group, prism, rail, rod
from lettering import address, blade

FLOOR = 3.91
NORTH = 70.74
EAST = -166.56
WEST = -204.49
BACK = 88.43


def facade(side, wall, start, end, low, high, openings, clay):
    """Opaque piers around inset transoms. A positive depth points outside."""

    def block(mat, u, v, z, w, d, h):
        if side == "north":
            box(mat, u, wall - v, z, u + w, wall - v - d, z + h)
        elif side == "east":
            box(mat, wall + v, u, z, wall + v + d, u + w, z + h)
        elif side == "south":
            box(mat, u, wall + v, z, u + w, wall + v + d, z + h)
        else:
            box(mat, wall - v, u, z, wall - v - d, u + w, z + h)

    edge = start
    for i, (u, w, kind) in enumerate(openings):
        if u > edge:
            block(clay, edge, -0.31, low, u - edge, 0.31, high - low)
        edge = u + w
        block("iron", u, -0.24, low, w, 0.11, high - low)
        panes = 2 if w > 1.65 else 1
        rows = 4 if kind == "garage" else 2
        sash = 0.066
        mid = high - low
        for col in range(panes):
            for row in range(rows):
                v = mid / rows if rows > 2 else (0.53 if row else mid - 0.53)
                z = low + row * mid / rows if rows > 2 else (high - 0.53 if row else low)
                glass = ["glass", "sky", "shade", "glass"][(i + row + col) % 4]
                block(
                    glass if row else "shade",
                    u + w * col / panes + sash / 2,
                    -0.135,
                    z + sash / 2,
                    w / panes - sash,
                    0.029,
                    v - sash,
                )
                block("steel", u + w * col / panes, -0.124, z - 0.029, w / panes, 0.057, 0.059)
                if row == rows - 1:
                    block("steel", u + w * col / panes, -0.12, high - 0.051, w / panes, 0.068, 0.056)
            block("iron", u + w * col / panes, -0.136, low, 0.067, 0.091, mid)
        block("iron", u + w - 0.067, -0.137, low, 0.067, 0.092, mid)
        block(clay, u - 0.077, 0.022, high + 0.011, w + 0.154, -0.047, 0.108)
        block("bronze", u - 0.06, -0.06, high - 0.012, w + 0.12, 0.082, 0.027)
        block("flashing", u - 0.03, -0.17, low - 0.035, w + 0.06, 0.221, 0.05)
        if kind == "door":
            for c in range(panes):
                x = u + w * (c + 0.5) / panes
                block("steel", x - w / panes * 0.46, -0.08, low + 0.045, w / panes * 0.92, 0.034, 0.212)
                block("chrome", x + (0.31 if c == 0 else -0.31), -0.064, low + 0.77, 0.033, 0.094, 0.56)
                block("bronze", x - 0.18, -0.08, low + 1.33, 0.355, 0.034, 0.053)
    if end > edge:
        block(clay, edge, -0.31, low, end - edge, 0.31, high - low)
    assert edge <= end


def shell():
    group("Linger_Shell")
    # Keep the outside wall inboard of the parcel along the two street edges.
    prism(
        "brick",
        [
            (WEST, NORTH + 0.31),
            (EAST - 0.31, NORTH + 0.31),
            (EAST - 0.31, BACK - 0.31),
            (WEST, BACK - 0.31),
        ],
        0.18,
        8.86,
    )
    for z, h in ((0.18, 0.81), (3.31, 3.91), (6.45, 8.99)):
        box("brick", WEST, NORTH, z, EAST, NORTH + 0.31, h)
    for z, h in ((0.18, 0.81), (3.31, 4.58), (6.64, 8.99)):
        box("brick", EAST - 0.31, NORTH + 0.31, z, EAST, BACK, h)
    for z, h in ((0.18, 4.34), (6.45, 8.95)):
        box("brick", WEST, BACK - 0.31, z, EAST - 0.31, BACK, h)
    group("Linger_Front")
    north = [
        (-202.91, 2.5, "sash"),
        (-198.89, 2.4, "sash"),
        (-194.88, 2.4, "sash"),
        (-190.94, 2.42, "sash"),
        (-186.83, 2.4, "sash"),
        (-182.86, 1.78, "sash"),
        (-180.58, 2.06, "door"),
        (-177.11, 2.05, "sash"),
        (-173.52, 1.36, "sash"),
        (-170.69, 2.61, "garage"),
    ]
    lower = [
        (-188.3, 1.52, "sash"),
        (-185.18, 2.8, "garage"),
        (-181.08, 2.68, "garage"),
        (-177.26, 2.12, "sash"),
        (-173.5, 1.36, "sash"),
        (-170.69, 2.61, "garage"),
    ]
    facade("north", NORTH, WEST, EAST, 0.81, 3.31, lower, "brick")
    facade("north", NORTH, WEST, EAST, 3.91, 6.45, north, "brick")
    facade(
        "east",
        EAST,
        NORTH + 0.31,
        BACK,
        0.81,
        3.31,
        [(72.39, 2.18, "garage"), (78.18, 3.63, "garage"), (82.74, 0.95, "sash"), (85.30, 1.75, "sash")],
        "brick",
    )
    facade(
        "east",
        EAST,
        NORTH + 0.31,
        BACK,
        4.58,
        6.64,
        [
            (72.35, 2.42, "garage"),
            (76.01, 2.27, "garage"),
            (78.59, 2.27, "garage"),
            (81.18, 2.27, "garage"),
            (84.56, 1.75, "garage"),
            (86.95, 0.51, "sash"),
        ],
        "brick",
    )
    facade(
        "south",
        BACK,
        WEST,
        EAST - 0.31,
        4.34,
        6.45,
        [(x, 2.28, "sash") for x in (-202.93, -199, -195.09, -191.16, -187.27, -183.32, -179.4)],
        "brick",
    )
    for y in (74.1, 78.7, 83.2):
        box("steel", WEST - 0.028, y, 4.6, WEST, y + 2.38, 6.65)
        box("glass", WEST - 0.045, y + 0.055, 4.69, WEST - 0.025, y + 2.325, 6.59)
        box("iron", WEST - 0.068, y + 1.16, 4.69, WEST - 0.036, y + 1.22, 6.59)
    for z, t in ((6.81, 0.035), (8.72, 0.04), (8.92, 0.105)):
        box("bronze", WEST - 0.019, NORTH - 0.043, z, EAST + 0.045, NORTH + 0.18, z + t)
        box("bronze", EAST - 0.17, NORTH + 0.18, z, EAST + 0.045, BACK, z + t)
    for x in (-201.17, -193.31, -185.51, -167.15):
        rod("flashing", (x, NORTH - 0.067, 0.31), (x, NORTH - 0.067, 8.74), 0.05, 8)
    for y in (75.41, 84.18):
        rod("iron", (EAST + 0.082, y, 0.4), (EAST + 0.082, y, 8.84), 0.049, 8)
    # Buff masonry return and glazed pavilion at the south end.
    group("Linger_Wing")
    box("buff", -173.03, 88.39, -0.18, -164.29, 103.28, 9.63)
    box("brick", -175.81, 88.41, 2.34, -173.01, 91.64, 9.44)
    for z, zz in ((-0.18, 0.63), (3.32, 4.33), (6.88, 9.64)):
        box("buff", -164.29, 88.39, z, -163.98, 103.28, zz)
    bars = [
        (89.30, 1.05, "sash"),
        (91.07, 3.44, "garage"),
        (94.97, 3.45, "garage"),
        (98.89, 3.44, "garage"),
    ]
    facade("east", -163.98, 88.39, 103.28, 0.63, 3.32, bars, "buff")
    facade("east", -163.98, 88.39, 103.28, 4.33, 6.88, bars, "buff")
    for z in (3.59, 9.45):
        box("flashing", -173.09, 88.33, z, -163.91, 103.34, z + 0.11)
    box("iron", -166.50, 87.98, 3.29, -163.87, 88.39, 3.54)
    box("steel", -166.41, 88.27, 0.36, -164.26, 88.40, 3.29)
    for x in (-166.36, -165.31):
        box("glass", x, 88.23, 0.48, x + 0.95, 88.28, 3.19)
    for i in range(3):
        x = -172.47 + i * 2.71
        box("steel", x, 103.24, 4.14, x + 2.23, 103.33, 7.01)
        box("shade", x + 0.068, 103.32, 4.22, x + 2.162, 103.36, 6.92)


def entrance():
    group("Linger_Walk")
    # Upper walkway, retaining plinth at the high end and a short steel bridge.
    box("concrete", -204.42, 68.53, 2.11, -186.98, NORTH, FLOOR - 0.16)
    box("concrete", -204.46, 68.49, FLOOR - 0.16, -177.72, NORTH + 0.01, FLOOR)
    for y in (68.55, 70.55):
        box("steel", -187.06, y, 3.44, -177.72, y + 0.15, 3.76)
        for z in (3.43, 3.73):
            box("iron", -187.06, y - 0.046, z, -177.72, y + 0.196, z + 0.031)
    for x in (-183.19, -177.88):
        box("steel", x, 68.52, 0.36, x + 0.144, 68.69, 3.49)
        box("concrete", x - 0.063, 68.465, 0.31, x + 0.21, 68.74, 0.67)
    for x in (-186.91, -184.6, -182.18, -179.97, -177.97):
        box("steel", x, 68.69, 3.49, x + 0.09, 70.55, 3.75)
    group("Linger_Entry")
    rail((-200.59, 68.55), (-177.79, 68.55), FLOOR, upright=True)
    rail((-177.79, 68.55), (-177.79, 70.68), FLOOR, upright=True)
    box("bronze", -178.32, 70.60, 4.84, -177.35, 70.75, 6.06)
    box("paper", -178.27, 70.583, 4.90, -177.40, 70.62, 6.01)
    for j in range(11):
        for x in (-178.20, -177.84):
            box("bronze", x, 70.58, 4.99 + j * 0.081, x + 0.275, 70.586, 5.007 + j * 0.081)
    for x in (-180.86, -177.91):
        rod("iron", (x, 70.68, 6.28), (x, 70.29, 6.28), 0.028)
        rod("steel", (x, 70.29, 6.28), (x, 70.29, 6.16), 0.035, 10, 0.142)
        rod("light", (x, 70.29, 6.16), (x, 70.29, 6.126), 0.088, 10)
    address()
    blade()
