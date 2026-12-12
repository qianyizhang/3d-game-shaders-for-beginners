"""The pasta, fork and sauce. Visible lengths are measured from the fork tip or lip."""

from math import cos, pi, sin, tau
from random import Random

from ink import INK, curve, ease, linear, phase, pulse, radial
from trattoria import leaf


def strand(d, path, w, base="ffb535", sauce=False):
    d.path(path, None, "912429" if sauce else "8a361b", w + 3)
    d.path(path, None, base, w)
    with d.at(0, -w * 0.2):
        d.path(path, None, "ff9860" if sauce else "fff097", w * 0.31)


def meatball(d, x, y, r):
    with d.at(x, y, 0, r / 34, r / 34):
        d.oval("7b182da6", 4, 19, 40, 16)
        ball = d.oval(radial(-13, -19, 56, "e37431", "aa3620", "5f1723"), 0, 0, 34, 32, edge="621627", w=4)
        rng = Random(x)
        with d.clip(ball):
            for _ in range(51):
                tx, ty = rng.uniform(-32, 32), rng.uniform(-32, 32)
                d.oval(
                    rng.choice(["67143188", "58122a99", "ff7d394a"]),
                    tx,
                    ty,
                    rng.uniform(1, 5),
                    rng.uniform(1, 3),
                )
            d.shape(
                "d72318",
                (-34, -5),
                (-16, -18, -9, -5, 2, -5),
                (17, -4, 15, -20, 36, -12),
                (26, -42, 12, -38, -17, -38),
            )
            d.line("ff7f2d", 5, (-25, -16), (-16, -26, 4, -25))
            d.oval("ffc05a", -17, -22, 6, 2.5)


def dinner(d):
    rng = Random(39)
    d.oval("54112d66", 652, 621, 367, 84)
    d.oval("3c172f92", 645, 623, 325, 71)
    with d.at(642, 584):
        d.oval("723444", 0, 40, 271, 63, w=5)
        d.shape(
            linear((0, 0), (0, 110), "ffd184", "efa268", "b65132"),
            (-336, 0),
            (-288, 154, 274, 154, 336, 0),
            w=6,
        )
        d.oval(linear((0, -87), (0, 83), "ffd194", "fff2cd", "fff9d7"), 0, 0, 336, 91, w=6)
        d.oval(None, 0, 0, 323, 83, edge="17656b", w=5)
        d.oval(None, 0, 0, 313, 77, edge="2f8280", w=2)
        d.oval(linear((0, -60), (0, 61), "d17145", "ffcd89", "ffc074"), 0, 0, 278, 65, edge="e8a463", w=3)
        d.oval("ae2b1f", 0, -6, 251, 63)
        d.oval("ec4a1d", 0, -4, 246, 59)
        for _ in range(16):
            theta = rng.random() * tau
            d.oval("cf311b", 253 * cos(theta), 56 * sin(theta), rng.uniform(2, 8), rng.uniform(2, 4))
    d.oval("d3601e", 641, 553, 229, 76)
    # A succession of sloping folds gives each layer a different silhouette.
    for layer in range(7):
        y = 588 - layer * 14
        rx = 213 - layer * 14
        for j in range(7):
            a = (j - 3) * rx / 3.65
            x = 637 + a + rng.uniform(-11, 11)
            cy = y - 26 * (a / rx) ** 2 + rng.uniform(-4, 4)
            with d.at(x, cy, rng.uniform(-22, 22), rng.choice([-1, 1])):
                w = rng.uniform(34, 62)
                path = curve(
                    (-w, -2),
                    (-w - 2, -35, 14, -31, w, -11),
                    (w + 32, 9, 4, 29, -18, 17),
                    (-39, 6, -4, -2, 18, 4),
                )
                strand(d, path, 10, rng.choice(["ffae2e", "ffcb45", "f89724", "ffb528"]))
    sauce = d.shape(
        linear((0, 471), (0, 570), "ff5a1b", "e92b14", "be1321"),
        (500, 522),
        (512, 502, 542, 505, 549, 486),
        (565, 464, 590, 474, 618, 461),
        (668, 441, 699, 477, 711, 477),
        (744, 478, 746, 503, 774, 499),
        (814, 504, 829, 542, 797, 538),
        (763, 530, 779, 579, 755, 572),
        (735, 569, 759, 538, 735, 541),
        (722, 539, 728, 557, 710, 556),
        (677, 554, 686, 528, 665, 535),
        (647, 541, 666, 579, 644, 581),
        (619, 580, 645, 536, 607, 542),
        (579, 542, 591, 527, 564, 536),
        (544, 547, 545, 562, 531, 553),
        (521, 544, 531, 527, 500, 535),
        (494, 536, 496, 527, 500, 522),
        edge="8c1a19",
        w=4,
    )
    with d.clip(sauce):
        for _ in range(85):
            d.oval(
                rng.choice(["ff762e", "b00e18", "ffac3984"]),
                rng.uniform(502, 803),
                rng.uniform(460, 550),
                rng.uniform(2, 10),
                rng.uniform(1, 5),
            )
    d.line("ff9f34", 6, (571, 492), (584, 484, 608, 486))
    d.line("ff7e2f", 4, (665, 513), (681, 506, 691, 518))
    d.line("ff7746", 4, (645, 568), (648, 560))
    for x, y, r in [(779, 506, 31), (489, 555, 36), (584, 537, 27), (736, 584, 36), (844, 565, 29)]:
        meatball(d, x, y, r)
    for x, y, a in [(439, 566, 16), (547, 590, -18), (657, 589, 19), (788, 570, -8)]:
        with d.at(x, y, a):
            strand(d, curve((-37, -4), (-27, 27, 64, 25, 61, -5), (61, -20, 43, -16, 46, -4)), 11)
    for _ in range(97):
        theta = rng.random() * tau
        ratio = rng.random() ** 0.56
        x, y = 637 + 211 * ratio * cos(theta), 541 + 78 * ratio * sin(theta)
        with d.at(x, y, rng.uniform(-66, 66)):
            d.box(rng.choice(["fff4b5", "ffdd85", "53742b", "fff6ba"]), 0, 0, rng.uniform(3, 11), 3.4, 1.6)
    leaf(d, 656, 477, -136, 1.02)
    leaf(d, 659, 478, -18, 1.05)
    leaf(d, 657, 478, -76, 0.8)
    leaf(d, 656, 476, 172, 0.69)
    leaf(d, 831, 584, 35, 0.68)
    leaf(d, 831, 584, -13, 0.7)


def steam(d, t):
    for i, x in enumerate([496, 568, 720, 778]):
        u = (t / 2 + i * 0.29) % 1
        y = 515 - 110 * u
        k = 19 * sin(u * tau)
        opacity = int(93 * sin(u * pi) ** 2)
        d.line(
            linear((0, y), (0, y - 78), "fff9dc00", "fff8de" + f"{opacity:02x}", "fff9dc00"),
            5 + 4 * u,
            (x, y),
            (x + k + 34, y - 26, x - 37 + k, y - 39, x + k, y - 78),
        )


def fork(d, p):
    # Project the four tines as the shaft rolls about its long axis.
    turn = p.twirl * tau
    q = cos(turn)
    with d.at(p.fx, p.fy, p.rot):
        metal = linear((0, -12), (0, 12), "7a86a4", "f0f9ef", "8bb8c4", "425275")
        d.shape(
            metal,
            (-266, -16),
            (-221, -16, -152, -4, -102, -6),
            (-69, -9),
            (-66, 9),
            (-102, 6),
            (-144, 5, -222, 16, -266, 16),
            (-292, 17, -292, -15, -266, -16),
            w=5,
        )
        d.line("fff6d5", 3, (-264, -10), (-201, -9, -152, -1, -116, -3))
        d.oval("405479", -267, 0, 8, 6)
        d.oval("ffc470", -267, -1, 5, 4)
        h = 6 + abs(q) * 15
        d.shape(
            metal,
            (-95, -6),
            (-75, -6, -75, -h, -54, -h),
            (-45, -h),
            (-45, h),
            (-54, h),
            (-75, h, -75, 6, -95, 6),
            w=4,
        )
        d.line("a1c2cc", 8, (-96, 0), (-47, 0))
        for k in [-1, -0.33, 0.33, 1]:
            y = k * q * 17
            d.line(INK, 10, (-46, y), (-12, y, 11, y + 4 * sin(turn)))
        for k in [-1, -0.33, 0.33, 1]:
            y = k * q * 17
            d.line("d4e6dc", 5, (-46, y), (-12, y, 11, y + 4 * sin(turn)))
        d.line("fffcee", 2, (-61, -h + 5), (-44, -h + 5), (-7, -h + 6))


def bundle(d, p):
    size = ease(p.t, 0.08, 0.92) - ease(p.t, 2.53, 2.95)
    if size <= 0.015:
        return
    caught = ease(p.t, 2.51, 2.65)
    x = p.fx + (p.mouth[0] - p.fx) * caught
    y = p.fy + (p.mouth[1] - p.fy) * caught
    with d.at(x, y, p.rot, size, size):
        d.oval("ab3d19", -18, 1, 54, 38, edge="70231e", w=3)
        for i in range(9):
            x = -67 + 12 * i
            r = 30 + 8 * cos(i * 0.68 - 2.7) + 3 * sin(i * 5 + p.twirl * tau)
            a = sin(p.twirl * tau + i * 0.58) * 13
            strand(
                d,
                curve(
                    (x + 8, -r),
                    (x - 2 + a, -r - 8, x - 15 + a, r + 1, x - 1, r),
                    (x + 7, r + 1, x + 14, r - 4, x + 13, r - 10),
                ),
                11,
                "f53d14" if i in (2, 6) else "ffb630",
                i in (2, 6),
            )
        z = sin(p.twirl * tau)
        strand(d, curve((-54, -13 * z), (-36, 17 * z, -2, 34 * z, 25, 3 * z)), 8)
        d.oval("e53515", 9, -15, 11, 7)
        d.oval("ff8f25", 7, -17, 6, 2)
        leaf(d, -39, -30, -39, 0.41)


def noodles(d, p):
    t = p.t
    if 0.04 < t < 0.84:
        u = phase(t, 0.04, 0.84)
        for i in [-1, 1]:
            x, y = p.fork_point(-29, 12 * i * cos(p.twirl * tau))
            length = 81 * sin(pi * u)
            strand(
                d,
                curve(
                    (x, y),
                    (
                        x + length * 0.26,
                        y + length * 0.34 * i,
                        x + length * i,
                        y + length * 0.22,
                        x + length * i,
                        y + length * 0.38,
                    ),
                ),
                8 * sin(pi * u),
            )
    if t < 0.55 or t >= 4.47:
        return
    # The loose ends wind up first. One strand stays attached to the lip.
    x, y = p.fork_point(-23, 6)
    handoff = ease(t, 2.52, 2.67)
    x += (p.mouth[0] - x) * handoff
    y += (p.mouth[1] + 1 - y) * handoff
    if t < 2.83:
        for i in [-1, 1]:
            drop = pulse(t, 0.58, 1.64, 2.83) * (128 + 32 * i)
            sw = 24 * sin(tau * t * 1.39 + i)
            if drop > 10:
                strand(
                    d,
                    curve(
                        (x + 30 * i, y),
                        (
                            x + 33 * i - sw,
                            y + drop * 0.38,
                            x + 14 * i + sw,
                            y + drop * 0.74,
                            x + 30 * i + sw,
                            y + drop,
                        ),
                        (x + 35 * i + sw, y + drop + 7, x + 43 * i + sw, y + drop),
                    ),
                    8,
                )
    taut = ease(t, 2.8, 4.02)
    snap = ease(t, 4.06, 4.46)
    end = 559 + 37 * taut
    ex = end + (x - end) * snap + 82 * sin(pi * snap)
    ey = 520 + (y - 520) * snap
    a = sin(2.5 * tau * t) * 13 * (1 - taut) + sin(tau * t * 4) * 8
    bow = (1 - taut) * 37
    if ey - y > 1:
        # A travelling kink races up the strand as the last slack is taken up.
        def point(u):
            bend = sin(pi * u)
            jiggle = sin(tau * (u * 1.55 + t * 2.4)) * (8 + 11 * sin(pi * snap))
            offset = (jiggle + a + bow * cos(pi * u)) * bend * (1 - snap)
            return (x + (ex - x) * u + offset, y + (ey - y) * u)

        path = curve((x, y), *(point(i / 40) for i in range(1, 41)))
        strand(d, path, 9 * (1 - snap * 0.42))
        if t < 4.06:
            d.oval("ee4618", ex, ey + 3, 12, 5)
        elif snap < 0.89:
            d.oval("ef3216", ex, ey, 5, 7)


def accents(d, p):
    t = p.t
    if 4.10 < t < 4.47:
        u = phase(t, 4.10, 4.47)
        x, y = p.point(p.face + 16, 30)
        d.oval(
            "ed2d13",
            604 + (x - 604) * u,
            513 + (y - 513) * u - 147 * sin(pi * u),
            11,
            12,
            edge="8d1820",
            w=2,
        )
    for i in range(3):
        f = pulse(t, 1.29 + i * 0.08, 1.79, 2.21 - i * 0.05)
        if f > 0:
            d.glint(p.fx + [-116, -77, -150][i], p.fy + [-62, -98, -15][i], f * (24 - 4 * i), 12 + 15 * f)
    for i in range(2):
        u = phase(t, 6.3 + i * 0.31, 7.48 + i * 0.29)
        if 0 < u < 1:
            scale = sin(pi * u) ** 0.64 * (1 - i * 0.4)
            with d.at(935 + 57 * u + 39 * i, 220 - 125 * u + 35 * i, 18 - 15 * u, scale, scale):
                d.shape(
                    "ff433d",
                    (0, 33),
                    (-11, 21, -54, -5, -31, -26),
                    (-22, -35, -5, -30, 0, -18),
                    (9, -34, 30, -33, 34, -15),
                    (40, 4, 14, 20, 0, 33),
                    edge=INK,
                    w=5,
                )
                d.oval("ffdfb0", -20, -16, 6, 4)
