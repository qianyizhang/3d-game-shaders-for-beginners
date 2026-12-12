"""Character poses, face and acting. The fork and mouth share stage coordinates."""

from math import cos, hypot, radians, sin, tau

from ink import FUR, INK, ease, keys, linear, pulse, radial

WHITE = "fff2d7"
SHADE = "ecb58c"


class Pose:
    def __init__(self, t):
        self.t = t
        self.slurp = ease(t, 2.75, 3.02) - ease(t, 4.38, 4.52)
        self.chew = (
            pulse(t, 4.48, 4.72, 4.94) + 0.72 * pulse(t, 4.94, 5.11, 5.3) + 0.48 * pulse(t, 5.3, 5.45, 5.65)
        )
        self.bob = 4 * cos(tau * t / 2)
        self.x = keys(
            t,
            (0, 658),
            (0.7, 641),
            (1.84, 686),
            (2.21, 696),
            (2.81, 630),
            (3.83, 683),
            (4.4, 702),
            (4.65, 665),
            (5.8, 662),
            (6.35, 679),
            (7.08, 656),
            (8, 658),
        )
        self.y = (
            13
            + self.bob
            + keys(
                t,
                (0, 286),
                (0.7, 304),
                (1.83, 258),
                (2.29, 256),
                (2.83, 292),
                (3.6, 269),
                (4.4, 248),
                (4.66, 292),
                (5.1, 278),
                (5.7, 269),
                (6.15, 287),
                (6.44, 253),
                (7, 266),
                (7.8, 286),
            )
            - 10 * self.chew
        )
        self.angle = keys(
            t,
            (0, -3),
            (0.62, -8),
            (1.68, 6),
            (2.24, 8),
            (2.87, -8),
            (3.7, 3),
            (4.39, -5),
            (4.68, 5),
            (5.44, 0),
            (6.09, -5),
            (6.56, 7),
            (7.2, 5),
            (7.87, -3),
        )
        self.puff = 27 * self.chew + 8 * pulse(t, 2.72, 2.91, 3.34)
        self.face = keys(
            t,
            (0, -17),
            (0.8, -23),
            (1.73, -31),
            (2.65, -19),
            (3.62, -6),
            (4.48, 0),
            (5.8, 0),
            (6.74, 8),
            (7.88, -17),
        )
        self.open = keys(
            t,
            (0, 0),
            (1.27, 0),
            (1.76, 12),
            (1.97, 8),
            (2.38, 43),
            (2.67, 38),
            (2.91, 7),
            (3.3, 13),
            (4.42, 11),
            (4.53, 0),
            (6.07, 0),
            (6.28, 15),
            (6.56, 0),
        )
        self.lick = pulse(t, 6.13, 6.34, 6.59)
        self.blink = max(
            pulse(t, 0.56, 0.65, 0.76),
            pulse(t, 1.9, 1.985, 2.09),
            ease(t, 2.67, 2.81) - ease(t, 3.2, 3.42),
            ease(t, 4.18, 4.39) - ease(t, 5.41, 5.67),
            ease(t, 6.12, 6.26) - ease(t, 7.03, 7.32),
        )
        self.mouth = self.point(self.face, 88 + self.open * 0.48 * (1 - self.slurp))
        # Meet the lips for the bite, then retract the empty fork.
        reach = ease(t, 2.13, 2.61) - ease(t, 2.66, 3.33)
        self.fx = keys(
            t,
            (0, 542),
            (0.44, 568),
            (0.82, 536),
            (1.74, 443),
            (2.15, 461),
            (3.58, 447),
            (4.47, 460),
            (5.43, 462),
            (6.2, 445),
            (7, 464),
            (7.87, 542),
        )
        self.fy = keys(
            t,
            (0, 505),
            (0.65, 521),
            (1.72, 311),
            (2.15, 339),
            (3.49, 387),
            (4.4, 365),
            (4.7, 403),
            (6, 409),
            (6.48, 379),
            (7, 392),
            (7.92, 505),
        )
        self.fx += (self.mouth[0] - self.fx) * reach
        self.fy += (self.mouth[1] - self.fy) * reach
        self.rot = keys(
            t,
            (0, 16),
            (0.7, 23),
            (1.75, -24),
            (2.2, -17),
            (2.72, -3),
            (3.55, -22),
            (4.4, -27),
            (4.7, -15),
            (6.15, -9),
            (6.6, -22),
            (7.88, 16),
        )
        self.twirl = (
            2 * ease(t, 0.01, 1.14)
            + 0.5 * pulse(t, 1.14, 1.78, 2.33)
            + 0.25 * pulse(t, 2.39, 2.74, 3.37)
            + 0.53 * pulse(t, 3.37, 4.33, 6.9)
        )
        self.paw = self.fork_point(-196, 0)

    def point(self, x, y):
        a = radians(self.angle)
        return self.x + x * cos(a) - y * sin(a), self.y + x * sin(a) + y * cos(a)

    def fork_point(self, x, y):
        a = radians(self.rot)
        return self.fx + x * cos(a) - y * sin(a), self.fy + x * sin(a) + y * cos(a)


def body(d, p):
    x = p.x * 0.34 + 437
    with d.at(x, p.y * 0.23 + 361):
        d.shape(
            linear((-160, 0), (190, 0), "463248", "241b30", "14192e"),
            (-214, 131),
            (-181, -74, -139, -67, 0, -93),
            (199, -90, 209, 5, 226, 142),
            w=7,
        )
        d.shape(WHITE, (-118, -37), (-87, 24, -113, 115, -31, 130), (34, 181, 132, 114, 119, -44))
        # A knotted neckerchief.
        with d.at(135, 20 + 3 * p.bob, p.angle * 0.73):
            d.shape("ec4635", (0, 5), (55, -36, 109, -26, 138, 4), (112, 1, 92, 32, 39, 29), (5, 27), w=6)
            d.shape("f94836", (0, 6), (68, 13, 67, 70, 99, 79), (49, 90, -4, 56, 0, 6), w=6)
            d.shape("ab1631", (0, 9), (42, 3, 62, 9, 78, 10), (41, 11, 20, 31, 0, 9))
            for u, v in [(51, -6), (89, 12), (31, 33), (60, 64)]:
                d.oval("ffda93", u, v, 5)
        band = d.shape(
            linear((0, -14), (0, 76), "9d1831", "e32a32", "ff5840"),
            (-165, -59),
            (-173, -21, -161, 5, -149, 18),
            (-133, 42, -63, 76, -19, 76),
            (13, 76, 141, 56, 166, 13),
            (180, -14, 164, -53, 157, -63),
            w=6,
        )
        with d.clip(band):
            for j in range(2):
                for i in range(-4, 5):
                    u = i * 43 + 18 * j
                    d.oval("ffdf9f", u, 55 - j * 28 - 0.0017 * u * u, 5)
            d.line("92122e", 7, (-159, -3), (-91, 36, 47, 51, 129, 9))
        d.oval("fa503a", 150, 24, 26, 23, w=5)
        d.line("ffac69", 4, (136, 21), (139, 10, 151, 10))


def ear(d, p, side):
    flick = 14 * pulse(p.t, 0.68, 0.82, 1.07) + 18 * pulse(p.t, 4.44, 4.57, 4.92)
    if side > 0:
        flick = 16 * pulse(p.t, 1.68, 1.84, 2.06) + 16 * pulse(p.t, 5.68, 5.83, 6.03)
    with d.at(side * 149, -78, side * (flick + 2 * sin(tau * p.t / 2)), side, 0.81):
        d.shape(
            linear((0, -194), (0, 42), "504462", "27263e", "211e35"),
            (-116, -54),
            (-78, -93, 27, -182, 48, -174),
            (75, -164, 100, -15, 81, 67),
            w=7,
        )
        d.shape(
            "ffaf77" if side < 0 else "78bbca",
            (-111, -54),
            (-47, -111, 35, -179, 48, -171),
            (60, -167, 79, -87, 80, -61),
            (67, -101, 53, -155, 41, -155),
            (24, -156, -73, -81, -111, -54),
        )
        d.shape(
            linear((0, -138), (0, 12), "ff976c", "bd4c55", "6e3042"),
            (-52, -55),
            (-29, -76, 25, -142, 37, -135),
            (46, -132, 69, -35, 61, 1),
            w=5,
        )
        d.shape("ef6b61", (12, -68), (23, -74, 35, -95, 37, -107), (42, -82, 41, -58, 35, -46))
        d.shape(FUR, (-38, -18), (11, -77), (7, -44), (42, -74), (34, -32), (70, -40), (40, 14))


def eye(d, p, side):
    x = side * 93
    y = -18
    opened = 1 - p.blink
    # Pupil tracking is computed before the head tilt.
    ex, ey = p.point(x + p.face, y)
    dx, dy = p.fx - ex, p.fy - ey
    a = radians(-p.angle)
    tx, ty = dx * cos(a) - dy * sin(a), dy * cos(a) + dx * sin(a)
    focus = ease(p.t, 2.61, 3.25) - ease(p.t, 7.15, 7.7)
    tx = tx * (1 - focus) - side * 78 * focus
    ty = ty * (1 - focus) + focus * keys(p.t, (3, 141), (4.8, 95), (5.78, 32), (6.6, 27), (7, 60))
    n = max(90, hypot(tx, ty))
    surprise = pulse(p.t, 1, 1.67, 2.5) + pulse(p.t, 5.42, 5.8, 6.22)
    with d.at(x, y, side * 3):
        brow = -92 - 12 * surprise + 7 * p.blink
        with d.at(0, brow, side * (8 - 15 * surprise), side):
            d.shape(
                "907285" if side < 0 else "75677e",
                (-34, 4),
                (-22, -15, 24, -16, 33, 2),
                (25, -1, 1, -3, -14, 4),
                (-26, 9, -35, 9, -34, 4),
            )
        if opened < 0.14:
            d.line("100e21", 13, (-53, 7), (-9, -33, 34, -16, 54, 6))
            d.line("73607b", 3, (-35, 16), (0, 0, 33, 15))
            return
        with d.at(0, 0, 0, 1, 1 + 0.045 * surprise):
            iris = d.oval(
                linear((0, -75), (0, 69), "d9692c", "ffbd37", "ffe585", "fff1aa"),
                0,
                0,
                55 + 13 * opened,
                76 * opened,
            )
            with d.clip(iris):
                d.shape("bb522b9c", (-74, -84), (80, -84), (76, -10), (31, -45, -32, -40, -72, -5))
                for k in range(12):
                    with d.at(angle=k * 30):
                        d.line("ffee997e", 2, (0, 58), (0, 68))
                px, py = 28 * tx / n, 28 * ty / n
                size = 1 + 0.095 * surprise - 0.27 * pulse(p.t, 5.54, 5.85, 6.23)
                with d.at(px, py, 0, size, size):
                    d.oval(linear((0, -49), (0, 46), "21152d", "120e20", "34203a"), 0, 0, 43, 57)
                    d.oval("fffdf3", -15, -28, 13, 15)
                    d.oval("fffef2", 5, -12, 5)
                    d.oval("ffc365", 24, 32, 4, 3)
            d.oval(None, 0, 0, 55 + 13 * opened, 76 * opened, edge="161228", w=7)
            if opened > 0.94:
                d.line("141126", 7, (-64, -34), (-48, -82, 24, -103, 58, -43))


def muzzle(d, p):
    puff = p.puff
    # Lower jaw opens independently of the two upper whisker pads.
    d.oval(SHADE, 0, 107 + p.open * 0.38, 81, 39 + p.open * 0.26)
    d.oval(WHITE, 0, 102 + p.open * 0.38, 75, 36 + p.open * 0.22)
    d.oval(WHITE, 0, 44, 30, 40)
    d.oval(WHITE, 0, 83, 57, 34)
    for side in (-1, 1):
        with d.at(0, 0, 0, side):
            d.shape(
                WHITE,
                (0, 2),
                (21, 10, 34, 48, 75 + puff, 51),
                (114 + puff, 53, 135 + puff, 86, 105 + puff, 111),
                (85 + puff, 132, 43, 124, 22, 107),
                (0, 67),
            )
            d.oval(WHITE, 54 + puff * 0.5, 73 - 0.3 * p.open, 55 + puff * 0.6, 25 + puff * 0.3)
            d.oval("ffbc94", 128 + puff, 68, 28, 12)
            for x, y in [(67, 70), (85, 80), (65, 88)]:
                d.oval("9a6054", x + puff * 0.73, y, 3.5)
            for i in range(3):
                y = 74 + 17 * i
                tip = 288 - 18 * i
                end = 18 + 64 * i + sin(tau * p.t / 2 + i) * 6
                d.shape(
                    "ffedc6",
                    (101 + puff, y),
                    (164, y - 17 + 13 * i, 234, end - 8, tip, end),
                    (217, end - 1, 155, y - 10 + 13 * i, 101 + puff, y + 5),
                )
    if p.open > 0.1 and p.slurp < 0.63:
        gap = p.open * 0.95
        with d.at(0, 83 + gap * 0.67, 0, min(1, gap / 14), gap / 40):
            smile = d.shape(
                "461329",
                (-59, -22),
                (-35, -7, -10, -19, 0, -25),
                (12, -16, 39, -7, 59, -22),
                (41, 50, -36, 52, -59, -22),
                w=5,
            )
            with d.clip(smile):
                d.oval("ef626b", 0, 32, 41, 21)
                for side in (-1, 1):
                    with d.at(35 * side, -16, 0, side):
                        d.shape("fff8df", (-10, -9), (-4, 10, 1, 19, 5, 16), (13, 7, 13, -9))
    d.line(INK, 5, (0, 49), (0, 82 if p.open or p.slurp else 77))
    if p.slurp > 0.45:
        d.oval("3e1427", 0, 89, 14 + 2 * sin(tau * p.t * 5), 13, w=4)
    elif p.open < 15:
        for side in (-1, 1):
            with d.at(0, 77, 0, side):
                h = 14 - p.open * 0.57
                d.shape(INK, (-3, 0), (8, h + 12, 37, h + 18, 53, 4), (44, h + 6, 19, h + 7, 3, -3))
    d.shape(
        "da5660",
        (-24, 38),
        (-22, 27, 23, 25, 25, 38),
        (24, 47, 8, 60, 0, 60),
        (-9, 60, -25, 45, -24, 38),
        w=5,
    )
    d.oval("ffb497", -9, 37, 7, 3.4)
    if 4.47 <= p.t < 6.35:
        with d.at(16, 30, 0, 1 + 0.35 * pulse(p.t, 4.47, 4.54, 4.67)):
            d.shape(
                "e82f0b",
                (-13, 4),
                (-28, -13, -10, -19, -6, -15),
                (6, -22, 11, -19, 12, -11),
                (24, -6, 18, 5, 11, 7),
                (10, 11, 17, 21, 6, 21),
                (-2, 22, 6, 10, -13, 4),
                edge="8f1c23",
                w=2.5,
            )
            d.oval("ffac49", -6, -10, 6, 3)
            d.oval("ee3812", 19, -18, 4)
            d.oval("f53b17", -23, -17, 3)
    if p.lick:
        height = 67 * p.lick
        d.shape(
            "f65e72",
            (-19, 87),
            (-23, 69, 15, 90 - height - 24, 32, 90 - height),
            (44, 103 - height, 22, 91, 15, 95),
            (-4, 102, -17, 96, -19, 87),
            w=4,
        )
        d.line("ad354d", 3, (0, 90), (1, 86 - height * 0.3, 12, 89 - height * 0.64))


def head(d, p):
    with d.at(p.x, p.y, p.angle):
        for side in [-1, 1]:
            ear(d, p, side)
        outline = d.shape(
            radial(-68, -135, 342, "45405c", "27263f", "1b1930"),
            (0, -172),
            (139, -173, 209, -114, 228, -14),
            (233, 6, 246, 9, 255, 8),
            (250, 27, 243, 36, 235, 40),
            (247, 47, 254, 48, 263, 46),
            (237, 111, 143, 161, 0, 163),
            (-138, 164, -227, 116, -264, 51),
            (-245, 54, -237, 49, -229, 42),
            (-246, 36, -253, 22, -256, 12),
            (-243, 15, -235, 4, -230, -8),
            (-206, -117, -132, -169, 0, -172),
            w=7,
        )
        with d.clip(outline):
            d.glow(-205, -37, 198, "fc7738", 48)
            d.glow(208, -46, 169, "43abcd", 40)
            d.shape("1411236f", (-254, 48), (-136, 162, 165, 142, 252, 36), (259, 181), (-240, 183))
            d.shape(
                "ffad72",
                (-268, 17),
                (-237, 10, -198, -176, -6, -171),
                (-134, -162, -196, -103, -220, -6),
                (-226, 12, -249, 28, -268, 17),
            )
            d.shape(
                "6593b8",
                (4, -171),
                (188, -181, 226, -18, 256, 9),
                (232, 14, 224, -7, 216, -34),
                (176, -141, 78, -164, 4, -171),
            )
            for side in [-1, 1]:
                with d.at(0, 0, 0, side):
                    d.shape(
                        "76719566", (192, -32), (192, -9, 181, 3, 181, 3), (199, -2, 211, -19, 192, -32)
                    )
                    d.shape("79759e4a", (196, 18), (220, 8, 219, 17, 220, 17), (212, 29, 204, 30, 196, 18))
        d.shape(
            "39344f",
            (-58, -154),
            (-47, -179, -25, -190, 6, -190),
            (-9, -181, -11, -174),
            (18, -183, 45, -179, 55, -165),
            (30, -167, 17, -153),
            edge=INK,
            w=0,
        )
        d.line(INK, 5, (-50, -169), (-29, -190, 3, -190), (-10, -174), (28, -188, 55, -165))
        with d.at(p.face, 0):
            for side in [-1, 1]:
                eye(d, p, side)
            muzzle(d, p)


def arm(d, p):
    x, y = p.paw
    for shade, width in [(INK, 92), (FUR, 80), ("443248", 48)]:
        d.line(shade, width, (p.x - 136, 485), (x + 43, 550, x + 55, y + 59, x, y))


def paw(d, x, y, a, gripping):
    with d.at(x, y, a):
        if gripping:
            d.shape(
                linear((0, -48), (0, 51), "fff7cf", WHITE, "e6a47f"),
                (-52, -9),
                (-65, -41, -37, -57, -17, -48),
                (-2, -63, 22, -52, 25, -43),
                (49, -47, 61, -20, 49, 1),
                (60, 33, 14, 56, -18, 44),
                (-45, 38, -52, 24, -52, -9),
                w=6,
            )
            d.line(INK, 5, (-17, -47), (-26, -36, -23, -14))
            d.line(INK, 5, (25, -42), (12, -33, 16, -12))
            d.shape(
                WHITE,
                (39, 34),
                (11, 41, -2, 22, 8, 8),
                (13, -1, 28, -4, 50, 1),
                (63, 9, 59, 26, 39, 34),
                edge=INK,
                w=5,
            )
            d.line("ffbd8b", 4, (-36, 16), (-24, 33, -7, 31))
        else:
            d.oval("48142a80", 0, 28, 88, 18)
            d.shape(
                linear((0, -53), (0, 40), "fffbda", WHITE, "df9978"),
                (-76, 8),
                (-71, -61, 25, -77, 65, -22),
                (102, 25, 58, 46, 28, 32),
                (6, 47, -16, 42, -27, 31),
                (-44, 43, -80, 38, -76, 8),
                w=6,
            )
            d.line(INK, 5, (-27, 31), (-39, 16, -30, -2))
            d.line(INK, 5, (28, 32), (42, 12, 25, -5))


def tail(d, t):
    # The tip lags the bend as it swishes behind the chair.
    u = tau * t / 4
    bounce = pulse(t, 4.32, 4.66, 5.42)
    x = 1112 + 32 * sin(u) - 18 * bounce
    y = 354 + 24 * cos(u) - 46 * bounce
    tip_x = x - 53 + 39 * sin(u - 0.93)
    tip_y = y - 78 + 11 * sin(2 * u)
    curl = (x + 21, y - 66, tip_x + 41, tip_y - 41, tip_x, tip_y)
    for col, w in [(INK, 65), (FUR, 54)]:
        d.line(col, w, (774, 557), (978, 549, x - 30, y + 101, x, y), curl)
    d.line("565477", 5, (x + 4, y + 48), (x + 32, y + 2, x + 28, y - 48, x + 7, y - 63))
    d.line(WHITE, 53, (x, y), curl)
    d.line("fff9dd", 8, (tip_x - 8, tip_y - 8), (tip_x + 1, tip_y - 17, tip_x + 10, tip_y - 21))
