"""Two synchronized performances. World distances are in mm and angles in degrees."""

from math import sin, cos
import numpy as np
from motion import Action, X, Y, Z, LIP, ease, pulse, action
from performer import rotate, smooth

END = 144
HERO = 60
HANDFUL = np.array([-130.0, 25.0, 6.0])
CHANNELS = tuple(action(1).face)


def camera(f, comic):
    travel = ease(f, (1, 0), (38, 0.46), (81, 1), (120, 0.81), (144, 0.68))
    orbit = ease(f, (1, -19), (90, 9), (144, 14))
    shake = float(comic) * (pulse(f, 43, 10) + pulse(f, 78, 11) + pulse(f, 111, 13))
    pos = np.array(
        [
            orbit + 5 * shake * sin(f * 0.87),
            -861 + 35 * travel,
            267 - 19 * travel + 6 * shake * cos(0.64 * f),
        ]
    )
    target = np.array([3 + 0.65 * cos(f * 0.105), -60, 174 + 6 * travel + 1.0 * sin(f * 0.092)])
    if comic:
        target += [10, 0, 48]
        pos += [17, 112, 12]
    return pos, target


def take(f, comic=False):
    def at(*p):
        return ease(f, *p)

    def beat(c, w):
        return pulse(f, c, w)

    def cycle(centres, w):
        return sum(beat(c, w) for c in centres)

    def ramp(a, b):
        return smooth((f - a) / (b - a))

    grab = cycle([40, 73, 105], 6) if comic else 0
    chew = sum(h * beat(c, 3.65) for c, h in [(101, 1.0), (114, 0.86), (127, 0.72), (139, 0.39)])
    bank = at((1, -4), (21, 1), (40, 5), (62, 7.4), (80, 3), (96, -1), (125, -4), (145, -2.7))
    yaw = at((1, -10), (26, -6), (39, -2.6), (58, 1.8), (78, 1.4), (98, -2), (116, 3.1), (145, 1))
    pitch = at((1, 15), (24, 12), (39, 11), (61, 8), (76, 12), (89, 15), (112, 7), (133, 4), (143, 5))
    pitch += 0.6 * chew
    lean = at((1, 23), (33, 30), (67, 29), (93, 30), (117, 24), (144, 23))
    x = at((1, 15), (23, 10), (38, -1), (61, 10), (95, 2), (115, 10), (144, 9))
    y = at((1, 2), (20, -20), (39, -77), (66, -63), (92, -70), (115, -29), (144, -16))
    z = at(
        (1, 213), (23, 203), (40, 182), (60, 188), (87, 180), (104, 198), (122, 209), (137, 205), (145, 207)
    )
    if comic:
        pitch = 10 + 9 * grab + 2 * sin(f * 0.25)
        yaw = 22 + 13 * grab + 5 * sin(f * 0.16) - 13 * ramp(116, 134)
        bank = -4 + 9 * sin(f * 0.16) + 6 * grab
        x = 18 + 36 * grab + 12 * sin(f * 0.21)
        y = -75 - 78 * grab
        z = 199 - 34 * grab + 8 * cos(f * 0.19)
    pivot = np.array([x, y, z])
    torso = rotate(X, lean)
    head = rotate(Z, yaw) @ rotate(Y, bank) @ rotate(X, pitch)
    joint = np.array([0.0, -34, 733])
    origin = pivot + head @ (joint - LIP) - torso @ joint + [0, -36, 43]
    # Aim at the actual entrance pupil of the lens after the look up.
    lens, _ = camera(f, comic)
    view = head.T @ (lens - pivot) - ([0, -128, 797] - LIP)
    look = np.degrees(np.arctan2(view[0], -view[1]))
    down = -np.degrees(np.arctan2(view[2], np.hypot(*view[:2])))
    attention = at(
        (1, 0), (19, 0), (23, 0.1), (26, 1), (71, 1), (74, 0.91), (82, 0.32), (95, 0.29), (102, 1)
    )
    if comic:
        attention = (0.28 + 0.24 * sin(f * 0.33)) * (1 - ramp(118, 128)) + ramp(118, 128)
    look = look * attention + 1.25 + (-12 + sin(f * 0.08) * 3) * (1 - attention) + 0.6 * sin(f * 0.26)
    down = down * attention + 1.64 + (17.1 - 9 * grab) * (1 - attention) + 0.55 * cos(f * 0.23)
    blink = at(
        (1, 0),
        (17, 0),
        (20, 1),
        (24, 0),
        (37, 0),
        (40, 1.0),
        (44, 0),
        (77, 0),
        (81, 0.97),
        (87, 0.05),
        (96, 0),
        (99, 1),
        (104, 0),
        (144, 0),
    )
    focus = at(
        (1, 0),
        (21, 0),
        (29, 0.42),
        (39, 0.14),
        (58, 0.84),
        (73, 0.32),
        (97, 0),
        (110, 0.10),
        (125, 0.38),
        (139, 0.13),
    )
    opening = at(
        (1, 0),
        (20, 0.03),
        (27, 0.25),
        (35, 0.73),
        (39, 0.71),
        (43, 0.38),
        (49, 0.13),
        (57, 0.103),
        (78, 0.105),
        (90, 0.055),
        (95, 0),
    )
    purse = at((1, 0), (28, 0.025), (40, 0.14), (52, 0.58), (64, 0.54), (82, 0.66), (92, 0.44), (101, 0))
    smile = at(
        (1, 0.23),
        (19, 0.15),
        (31, 0.09),
        (59, 0.19),
        (86, 0.04),
        (104, 0.08),
        (118, 0.27),
        (134, 0.76),
        (145, 0.53),
    )
    if comic:
        opening = 0.055 + 0.84 * grab + 0.12 * (0.5 + 0.5 * sin(f * 0.81))
        purse = 0.29 * (1 - grab)
        smile = 0.25 + 0.38 * beat(132, 8)
        focus = 0.53 + 0.27 * sin(f * 0.27) + 0.27 * grab
        blink = cycle([21, 48, 80, 112, 133], 1.8)
        chew = (1 - grab) * (0.5 + 0.49 * sin(f * 0.74))
    if comic:
        look += grab * 21 + 5 * sin(0.47 * f)
        down -= 8 * grab
    jaw = 0.135 * chew
    face = dict.fromkeys(CHANNELS, 0.0)
    face.update(
        jawOpen=opening + jaw,
        jawRight=0.23 * chew,
        jawForward=0.19 * opening + 0.11 * purse,
        mouthClose=jaw * 1.07,
        mouthFunnel=0.14 * opening + 0.08 * purse,
        mouthPucker=purse,
        cheekPuff=0.35 * ramp(40, 78) * (1 - ramp(95, 143)) + 0.06 * chew,
        browInnerUp=focus * 0.91,
    )
    for side, asym in [("Right", 1.15), ("Left", 0.80)]:
        for name, value in {
            "eyeBlink": blink,
            "eyeLookDown": max(0, down) * 0.018 * (1 - blink),
            "eyeWide": (1 - blink) * (0.046 * max(0, -down) + 0.40 * comic + 0.22 * focus + 0.065),
            "eyeSquint": (0.04 + 0.22 * smile) * (1 - blink),
            "cheekSquint": 0.16 * smile + 0.13 * purse,
            "mouthSmile": smile * asym,
            "mouthDimple": smile * 0.34 * asym,
            "mouthUpperUp": 0.18 * opening,
            "mouthLowerDown": 0.14 * opening,
            "browOuterUp": focus * asym,
            "browDown": 0.04 * blink,
            "noseSneer": 0.055 * opening,
        }.items():
            face[name + side] = value
    # Fork enters at a shallower angle than in the old profile shot.
    phi = at((1, 36), (21, 38), (36, 53), (43, 53), (59, 24), (82, 30), (110, 41), (144, 52))
    theta = at((1, -26), (26, 0), (39, 9), (57, -7), (84, -16), (114, -48), (140, -32))
    roll = at((1, -59), (19, -11), (38, 1), (54, 9), (76, 29), (103, 15), (143, -34))
    free = np.array(
        [
            at((1, -44), (22, -25), (58, 14), (78, -39), (105, -52), (143, -32)),
            at((1, -129), (22, -128), (58, -133), (77, -148), (111, -126), (144, -119)),
            at(
                (1, 85),
                (15, 135),
                (28, 167),
                (42, 173),
                (60, 146),
                (76, 117),
                (112, 53),
                (124, 49),
                (144, 60),
            ),
        ]
    )
    entry = at((19, -65), (30, -22), (36, 2), (39, 14), (41, 14), (46, 4), (52, -34), (60, -65), (70, -94))
    local = np.array(
        [0.73 * entry + 1, entry, at((19, -33), (29, -19), (39, -8), (46, -7), (60, -46), (72, -71))]
    )
    lock = ramp(17, 32) * (1 - ramp(46, 59))
    tip = free * (1 - lock) + (pivot + head @ local) * lock
    if comic:
        phi = 14 + 8 * sin(f * 0.18)
        theta = 4 + 9 * grab + 5 * sin(f * 0.26)
        roll = -17 + 8 * sin(f * 0.23)
        face["cheekPuff"] = 0.06 + 0.75 * cycle([49, 82, 114], 7) + 0.19 * chew
    utensil = rotate(Z, phi) @ rotate(Y, -theta) @ rotate(X, roll)
    if comic:
        drop = 1 - ramp(1, 28) + 0.91 * ramp(116, 137)
        pile = pivot + [
            2 + 16 * sin(f * 0.17) + 16 * grab,
            -82 + 43 * grab - 7 * cos(f * 0.26),
            -56 + 34 * grab - 56 * drop + 6 * sin(f * 0.26),
        ]
        tip = pile - utensil @ HANDFUL
    return Action(f, torso, origin, head, pivot, face, (look, down), tip, utensil)
