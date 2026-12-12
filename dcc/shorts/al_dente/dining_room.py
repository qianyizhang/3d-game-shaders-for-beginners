"""Late lunch in a corner booth. All set pieces are modelled in the scene."""

from math import pi

import numpy as np

from studio import (
    box,
    bsdf,
    bump,
    color,
    grain,
    group,
    lathe,
    link,
    node,
    oval,
    palette,
    surface,
    transform,
)


def practical(name, rgb, gain):
    mat = surface(name, rgb, 0.27, **{"Emission Color": color(rgb), "Emission Strength": gain})
    mat.cycles.emission_sampling = "NONE"
    return mat


def timber():
    mat = surface("Walnut", "4e2518", 0.42, **{"Coat Weight": 0.18})
    tree = mat.node_tree
    tex = node(tree, "TexCoord").outputs["Object"]
    stretch = node(tree, "VectorMath")
    stretch.operation = "MULTIPLY"
    link(tree, tex, stretch.inputs[0])
    stretch.inputs[1].default_value = (0.052, 1.45, 0.94)
    g = grain(mat, stretch.outputs[0], 28, 6, 2.9)
    pigment = palette(tree, g, [(0.29, "261511"), (0.43, "533222"), (0.72, "874225")])
    link(tree, pigment, bsdf(mat).inputs["Base Color"])
    bump(mat, g, 0.16)
    return mat


def build():
    col = group("04   |   Via della Rosa")
    wood = timber()
    velvet = surface(
        "Olive mohair", "142c26", 0.74, **{"Sheen Weight": 0.25, "Sheen Tint": color("735b31")}
    )
    plaster = surface("Patinated plaster", "494330", 0.95)
    metal = surface("Antique brass", "b28243", 0.27, 0.84)
    dark = surface("Bronze", "382622", 0.41, 0.64)
    box(col, "Walnut table", [0, -315, -30], [1400, 882, 60], wood, 12)
    box(col, "Back • plaster", [-400, 1780, 400], [6600, 70, 3400], plaster)
    box(col, "Walnut dado", [0, 1660, -290], [5500, 110, 800], wood, 9)
    box(col, "Wall right", [1730, 610, 340], [150, 3400, 2800], plaster)
    box(col, "Floor", [0, 0, -783], [5000, 5000, 80], wood)
    for i in range(-10, 10):
        box(col, "Booth • channel", [i * 146, 754, -24], [145, 116, 476], velvet, 39)
    box(col, "Booth • top rail", [-60, 758, 210], [3600, 68, 24], wood, 11)
    box(col, "Inlay", [-60, 723, 207], [3600, 9, 5], metal, 2)

    # A row of glazed bottles and globes is reflected in the cutlery.
    glass = [
        surface("Bottle " + str(i), colr, 0.145, 0.28, **{"Coat Weight": 0.74})
        for i, colr in enumerate(("17231e", "261515", "182512", "341e10"))
    ]
    label = surface("Paper stock", "ac9271", 0.69)
    golden = practical("Shelf lamps", "ff9b49", 1.54)
    bulb = practical("Globe filament", "ffbd71", 8.2)
    shade = practical("Milk glass", "ffac51", 2.4)
    rng = np.random.default_rng(109)
    for h in (148, 565, 982):
        box(col, "Display", [510, 1540, h], [2380, 332, 38], wood, 6)
        box(col, "Light tucked under shelf", [510, 1452, h - 26], [2290, 14, 10], golden, 2)
        for i in range(18):
            x = -621 + i * 111 + rng.uniform(-11, 11)
            pos = [x, 1500 + rng.uniform(-60, 80), h + 19]
            w = rng.uniform(0.83, 1.17)
            height = rng.uniform(0.69, 1.05)
            bottle = lathe(
                col,
                "Glass • Chianti",
                [
                    (1, 1),
                    (35, 1),
                    (38, 12),
                    (38, 165),
                    (35, 183),
                    (16, 218),
                    (14, 227),
                    (14, 287),
                    (17, 290),
                    (16, 300),
                    (1, 300),
                ],
                rng.choice(glass),
                20,
            )
            bottle.scale = (w, w, height)
            transform(bottle, pos)
            if rng.random() < 0.71:
                tag = lathe(col, "Paper", [(38.3, 40), (38.3, 130)], label, 20)
                tag.scale = bottle.scale
                transform(tag, pos)
                for line_z in (46, 62, 100, 110, 125):
                    stripe = lathe(
                        col,
                        "Etching",
                        [(38.6, line_z), (38.6, line_z + (10 if line_z == 100 else 3))],
                        dark if line_z in (62, 100) else metal,
                        20,
                    )
                    stripe.scale = bottle.scale
                    transform(stripe, pos)
            if rng.random() < 0.45:
                oval(
                    col,
                    "Back bar • specular",
                    [x + 8, pos[1] - 40, pos[2] + height * 179],
                    [3, 4, 7],
                    golden,
                    segments=12,
                )

    for x, y, z in [(-1162, 1280, 625), (-294, 1165, 803), (585, 985, 618), (-840, 1280, 418)]:
        box(col, "Flex", [x, y, z + 690], [5, 5, 1220], dark)
        shade_profile = [(119, 15), (122, 21), (110, 24), (43, 88), (27, 103), (26, 132), (1, 132)]
        lathe(col, "Pendant", shade_profile, metal, 56, sub=1).location = np.array([x, y, z]) * 0.001
        oval(col, "Amber opal", [x, y, z], [45, 45, 49], shade, segments=28)
        oval(col, "Bright spot", [x + 10, y - 39, z - 11], [14, 10, 15], bulb, segments=18)

    # The window is emissive behind actual leaves. It contributes highlights,
    # while the large area light supplies a clean soft source on the subject.
    sky = practical("Blue window", "89a8af", 0.64)
    sun = practical("Patch of sun", "ffdd95", 4.6)
    sunrise = practical("Pale sky", "e4e4bf", 1.12)
    box(col, "Street", [-1730, 1595, 663], [1960, 30, 1660], sky)
    for x in (-2080, -1440, -1060, -790):
        box(col, "Window stile", [x, 1140, 635], [55, 87, 1240], wood, 5)
    for z in (60, 658, 1260):
        box(col, "Window rail", [-1450, 1135, z], [1400, 100, 66], wood, 8)
    leaves = [
        surface(f"Olive {i}", tone, 0.61, **{"Emission Strength": strength, "Emission Color": color(tone)})
        for i, (tone, strength) in enumerate(
            [("13272c", 0.95), ("293f37", 1.15), ("133038", 0.82), ("485738", 1.08)]
        )
    ]
    for _ in range(960):
        x = rng.uniform(-1760, -712)
        z = rng.uniform(65, 895)
        pos = [x, rng.uniform(1255, 1520), z]
        if rng.random() < 0.055:
            s = rng.uniform(5, 20)
            oval(col, "Sun through trees", pos, [s, 7, s], rng.choice([sun, sunrise]), segments=10)
        else:
            leaf = oval(
                col,
                "Olive shadow",
                pos,
                [rng.uniform(17, 75), 12, rng.uniform(6, 35)],
                rng.choice(leaves),
                segments=10,
            )
            leaf.rotation_euler[1] = rng.uniform(-pi, pi)
    for i in range(26):
        x = -1410 + 108 * i
        z = 465 + 92 * np.cos(0.006 * (x + 1100))
        s = rng.uniform(4, 13)
        oval(col, "Sconce reflection", [x, 1030, z], [s, s, s], bulb if i % 5 else golden, segments=10)
