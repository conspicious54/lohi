"""Roof deck, service vehicles, headhouse and shade structure."""

from math import cos, pi, sin

from forms import box, group, prism, rail, rod, sweep

DECK = 9.52


def roofs(records):
    group("Linger_Roof")
    box("slate", -204.52, 70.72, 8.852, -166.55, 88.44, 9.02)
    for x in (-201, -197, -193, -189, -185):
        box("flashing", x, 71.01, 9.02, x + 0.035, 88.19, 9.056)
    for x, y in ((-201, 84.69), (-197.4, 78.6), (-193, 84.78), (-186.88, 83.01)):
        box("flashing", x, y, 9.016, x + 1.53, y + 1.13, 9.89)
        box("chrome", x - 0.04, y - 0.04, 9.88, x + 1.57, y + 1.17, 9.94)
        for j in range(5):
            box("steel", x + 0.15, y - 0.018, 9.17 + j * 0.13, x + 1.38, y, 9.205 + j * 0.13)
        rod("iron", (x + 0.766, y + 0.57, 9.94), (x + 0.766, y + 0.57, 10.01), 0.473, 12)
    upper = max(records, key=lambda r: r["BLDG_HEIGH"])["parts"][0][:-1]
    prism("flashing", upper, 9.012, 12.34)
    prism("chrome", upper, 12.33, 12.47)
    box("flashing", -186.65, 72.42, 12.46, -183.50, 76.66, 13.74)
    box("chrome", -186.70, 72.36, 13.73, -183.45, 76.72, 13.83)
    for z in (9.48, 9.68, 9.88, 10.08, 10.28, 10.48, 10.68, 10.88, 11.08, 11.28, 11.48, 11.68, 11.88):
        box("chrome", -186.73, 71.681, z, -181.67, 71.77, z + 0.04)
    box("wood", -183.81, 70.92, 9.015, -166.73, 88.19, DECK)
    for i in range(31):
        x = -183.33 + i * 0.544
        box("cedar" if i % 4 else "wood", x, 71.06, DECK, x + 0.537, 88.10, DECK + 0.016)
    for a, b in (
        ((-182, 71.03), (-166.84, 71.03)),
        ((-166.84, 71.03), (-166.84, 88.01)),
        ((-166.84, 88.01), (-171.14, 88.01)),
    ):
        rail(a, b, DECK)
    for y in (72.01, 76.24, 80.47, 84.7):
        box("wood", -167.73, y - 0.51, DECK, -166.95, y + 2.1, DECK + 0.46)
        box("cedar", -167.73, y - 0.51, DECK + 0.46, -167.59, y + 2.1, DECK + 0.79)


def trucks():
    group("Linger_Caravan")
    # RV body along the north-south axis. Sections taper toward the windshield.
    x = -174.36
    for direction in (-1, 1):
        for y in (84.53, 88.36, 89.09):
            center = x + direction * 1.024
            rod("rubber", (center - 0.133, y, 9.85), (center + 0.133, y, 9.85), 0.332, 16)
            rod("chrome", (center - 0.145, y, 9.85), (center + 0.145, y, 9.85), 0.176, 12)

    def body(y, w, roof):
        return [
            (x + u * w, y, z)
            for u, z in (
                (-0.90, 9.79),
                (-1, 10.11),
                (-1, roof - 0.32),
                (-0.92, roof - 0.12),
                (-0.69, roof),
                (0.69, roof),
                (0.92, roof - 0.12),
                (1, roof - 0.32),
                (1, 10.11),
                (0.90, 9.79),
            )
        ]

    sweep(
        "van",
        [
            body(82.39, 0.93, 11.21),
            body(82.77, 1.16, 11.76),
            body(83.41, 1.24, 11.99),
            body(89.94, 1.24, 11.99),
            body(90.39, 1.11, 11.66),
        ],
    )
    box("olive", x - 1.26, 83.40, 10.04, x + 1.26, 89.96, 10.68)
    box("chrome", x - 1.27, 83.37, 10.57, x + 1.27, 89.98, 10.61)
    box("steel", x - 0.94, 82.35, 10.14, x + 0.94, 82.40, 10.46)
    box("chrome", x - 1.08, 82.27, 9.91, x + 1.08, 82.52, 10.08)
    for i in (-1, 1):
        rod("enamel", (x + i * 0.77, 82.35, 10.31), (x + i * 0.77, 82.29, 10.31), 0.103, 12)
    for i in (-0.91, 0.026):
        sweep(
            "glass",
            [
                [
                    (x + i, y, z),
                    (x + i + 0.884, y, z),
                    (x + i + 0.884, y + 0.04, z),
                    (x + i, y + 0.04, z),
                ]
                for y, z in ((82.33, 10.72), (82.78, 11.75))
            ],
        )
    for y, w in ((83.42, 1.45), (85.21, 0.65), (86.2, 3.13)):
        box("iron", x + 1.23, y, 10.78, x + 1.28, y + w, 11.63)
        box("shade", x + 1.26, y + 0.052, 10.83, x + 1.303, y + w - 0.052, 11.58)
    box("steel", x + 1.21, 86.17, 11.59, x + 1.92, 89.38, 11.66)
    box("light", x + 1.61, 86.22, 11.56, x + 1.83, 89.31, 11.61)
    for y in (84.51, 87.92):
        box("flashing", x - 0.48, y, 11.96, x + 0.48, y + 0.84, 12.22)
    box("wood", x + 1.24, 84.57, DECK, x + 1.86, 89.78, 10.57)
    box("tile", x + 1.18, 84.51, 10.56, x + 2, 89.84, 10.63)
    # Second, squarer kitchen truck behind the bar.
    box("chrome", -183.43, 85.51, 9.55, -175.82, 88.11, 11.93)
    box("van", -183.47, 85.46, 11.88, -175.78, 88.17, 11.98)
    for i in range(9):
        x = -183.2 + i * 0.83
        box("flashing", x, 85.48, 9.68, x + 0.028, 85.51, 11.80)
    for x in (-182.32, -178.36):
        rod("steel", (x, 86.82, 11.97), (x, 86.82, 12.53), 0.24, 12)
        rod("flashing", (x, 86.82, 12.48), (x, 86.82, 12.61), 0.36, 12)


def furnishings():
    group("Linger_Terrace")

    # The raised east booths and the long common table occupy separate deck bays.
    def table(x, y, z, length):
        for d in (-0.29, 0.29):
            rod("iron", (x, y + d * length, z), (x, y + d * length, z + 0.76), 0.05)
        box("paper", x - 0.39, y - length / 2, z + 0.74, x + 0.39, y + length / 2, z + 0.80)
        for sign in (-1, 1):
            for i in range(round(length / 0.71)):
                u = x + sign * 0.72
                v = y + 0.34 - length / 2 + 0.71 * i
                rod("steel", (u, v, z), (u, v, z + 0.44), 0.035)
                box("butter", u - 0.22, v - 0.21, z + 0.40, u + 0.22, v + 0.21, z + 0.466)
                box(
                    "butter", u + sign * 0.194, v - 0.21, z + 0.45, u + sign * 0.239, v + 0.21, z + 0.803
                )

    for y in (73.02, 77.23, 81.46, 85.69):
        table(-169, y, DECK + 0.016, 1.43)
    for y in (92.28, 97.56):
        table(-168.54, y, 9.64, 4.26)
    for x in (-171.89, -165.18):
        for y in (89.64, 94.74, 99.84):
            box("cedar", x - 0.43, y - 0.55, 9.64, x + 0.43, y + 1.66, 10.11)
            box("wood", x - 0.45, y - 0.56, 10.11, x + 0.45, y + 1.67, 10.18)
    rail((-164.17, 88.62), (-164.17, 103.03), 9.64)
    rail((-164.17, 103.03), (-172.83, 103.03), 9.64)
    rail((-172.83, 103.03), (-172.83, 90.49), 9.64)
    for x in (-171.94, -165.97):
        box("steel", x, 89.27, 13.49, x + 0.16, 101.1, 13.71)
        for y in (89.41, 95.29, 100.83):
            box("iron", x, y, 9.64, x + 0.16, y + 0.16, 13.64)
            for dy in (-0.95, 0.95):
                rod("steel", (x + 0.08, y + 0.08, 12.62), (x + 0.08, y + dy, 13.51), 0.052)
    for i in range(11):
        y = 89.44 + i * 1.14
        box("steel", -172.39, y, 13.36, -165.41, y + 0.1, 13.5)
        for j in range(8):
            x = -171.66 + j * 0.79
            if i % 2 == 0:
                rod("light", (x, y + 0.05, 13.22), (x, y + 0.05, 13.37), 0.054, 8)
    for i in range(4):
        y = 89.47 + i * 2.82
        sweep(
            "teal",
            [
                [(-171.82, v, z), (-171.82, v, z + 0.042), (-166.02, v, z + 0.042), (-166.02, v, z)]
                for v, z in ((y, 13.75), (y + 1.34, 13.52), (y + 2.61, 13.75))
            ],
        )
    for j in range(3):
        x = -171.1 + j * 1.74
        previous = None
        for i in range(13):
            y = 71.53 + i * 1.302
            z = 12.01 - 0.36 * sin(i * pi / 6)
            if previous is not None:
                rod("iron", previous, (x, y, z), 0.013, 4)
            if i in (0, 6, 12):
                rod("steel", (x, y, DECK), (x, y, z), 0.032)
            rod("light", (x, y, z - 0.155), (x, y, z), 0.052, 8, 0.029)
            previous = (x, y, z)
    for y in (74.81, 79.16, 83.36):
        rod("wood", (-167.63, y, DECK), (-167.63, y, 10.14), 0.22, 8, 0.3)
        for i in range(14):
            a = i * 2 * pi / 14
            rod(
                "plant" if i % 2 else "leaf",
                (-167.63, y, 10.02),
                (-167.63 + 0.39 * cos(a), y + 0.36 * sin(a), 10.38 + 0.08 * (i % 4)),
                0.087,
                5,
                0.012,
            )
