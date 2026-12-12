"""Performance and camera share one clock. Translation in mm, angles in degrees."""

from dataclasses import dataclass
from math import exp, sin

import numpy as np

from performer import rotate, smooth, unit

FPS = 24
LAST = 168
PLATE = np.array([-10, -125, 0.0])
X, Y, Z = np.eye(3)
LIP = np.array([0, -153.4, 727.4])


def ease(frame, *points):
    """Monotone cubic interpolation with zero velocity at direction changes."""
    if frame <= points[0][0]:
        return points[0][1]
    if frame >= points[-1][0]:
        return points[-1][1]

    def slope(i):
        if i == 0 or i == len(points) - 1:
            return 0.0
        t, v = points[i]
        a = (v - points[i - 1][1]) / (t - points[i - 1][0])
        b = (points[i + 1][1] - v) / (points[i + 1][0] - t)
        return 2 * a * b / (a + b) if a * b > 0 else 0.0

    i = next(j - 1 for j, (t, _) in enumerate(points) if t > frame)
    t0, a = points[i]
    t1, b = points[i + 1]
    dt = t1 - t0
    u = (frame - t0) / dt
    return a + (b - a) * smooth(u) + (slope(i) * (1 - u) - slope(i + 1) * u) * dt * u * (1 - u)


def pulse(f, centre, width):
    return exp(-(((f - centre) / width) ** 2))


@dataclass
class Action:
    frame: float
    torso: np.ndarray
    origin: np.ndarray
    head: np.ndarray
    pivot: np.ndarray
    face: dict[str, float]
    gaze: tuple[float, float]
    tip: np.ndarray
    utensil: np.ndarray

    def world(self, point):
        return self.pivot + (np.asarray(point) - LIP) @ self.head.T

    def fork(self, point):
        return self.tip + np.asarray(point) @ self.utensil.T


def action(f):
    chew = sum(
        h * pulse(f, c, 3.45) for c, h in [(111, 1.0), (124, 0.89), (137.5, 0.73), (152, 0.50), (166, 0.21)]
    )
    lean = ease(
        f,
        (1, 8),
        (22, 9),
        (39, 8.1),
        (50, 10.5),
        (72, 17.5),
        (80, 17.6),
        (100, 15.5),
        (124, 9.2),
        (149, 8.0),
        (168, 8.4),
    )
    pitch = (
        ease(
            f,
            (1, 23),
            (27, 25.5),
            (40, 23),
            (56, 18),
            (70, 16.5),
            (79, 18.4),
            (93, 23.5),
            (106, 23),
            (126, 10),
            (143, 7),
            (154, 10),
            (165, 7.8),
            (172, 8.6),
        )
        + 0.47 * chew
    )
    yaw = ease(f, (1, -8), (38, -6), (54, -12), (73, -16), (93, -12), (127, 0.6), (145, 4.4), (170, 1.3))
    bank = ease(f, (1, -2), (40, -1), (69, 4.4), (93, 3), (119, -1), (149, -3.6), (168, -2))
    torso = rotate(X, lean)
    origin = np.array((31 + 5 * sin(f * 0.051), 359, -353 + 1.6 * sin(f * 0.062)))
    head = rotate(Z, yaw) @ rotate(Y, bank) @ rotate(X, pitch)
    joint = np.array([0.0, -34, 733])
    pivot = origin + torso @ joint + head @ (LIP - joint)
    pivot += [ease(f, (10, 4), (44, 7), (72, -5), (112, 0), (146, 5)), 0, 0]

    opening = ease(
        f,
        (1, 0),
        (43, 0.01),
        (52, 0.07),
        (59, 0.47),
        (67, 0.79),
        (71, 0.77),
        (76, 0.66),
        (82, 0.19),
        (86, 0.105),
        (93, 0.065),
        (101, 0.049),
        (106, 0),
    )
    pursing = ease(
        f,
        (1, 0),
        (48, 0.04),
        (64, 0.08),
        (75, 0.17),
        (87, 0.63),
        (100, 0.49),
        (106, 0.23),
        (115, 0.03),
        (140, 0),
    )
    smile = ease(
        f,
        (1, 0.07),
        (39, 0.105),
        (57, 0),
        (103, 0),
        (117, 0.17),
        (131, 0.15),
        (149, 0.46),
        (159, 0.62),
        (168, 0.54),
    )
    blink = ease(
        f,
        (1, 0),
        (48, 0),
        (50.5, 1),
        (55, 0),
        (65, 0),
        (71, 0.75),
        (75, 0.9),
        (84, 0.13),
        (93, 0.04),
        (107, 0),
        (114, 0.99),
        (122, 1),
        (130, 0),
        (146, 0),
        (149, 0.97),
        (154, 0),
    )
    focus = ease(
        f,
        (1, 0.08),
        (47, 0.16),
        (55, 0.24),
        (68, 0),
        (96, 0.09),
        (114, -0.1),
        (127, 0.01),
        (135, 0.31),
        (148, 0.08),
        (164, 0.02),
    )
    down = ease(
        f,
        (1, 25),
        (47, 23),
        (56, 25),
        (65, 29),
        (84, 21),
        (104, 24),
        (121, 15),
        (127, 7),
        (131, -7.4),
        (143, -6.7),
        (151, -8.8),
        (161, -7.9),
        (168, -7.3),
    )
    look = ease(
        f,
        (1, -4),
        (39, -11),
        (46, -9),
        (52, -5),
        (58, -2),
        (64, 0),
        (85, -4),
        (90, -9),
        (100, -8),
        (113, -3),
        (127, -1),
        (131, 20.4),
        (141, 18.7),
        (145, 19.3),
        (151, 19),
        (162, 20.1),
        (168, 21.2),
    )
    jaw_cycle = 0.141 * chew
    face = {
        "jawOpen": opening + jaw_cycle,
        "jawRight": 0.24 * chew + 0.11 * pulse(f, 99, 11),
        "jawForward": 0.23 * opening + 0.16 * pursing,
        "mouthClose": jaw_cycle * 1.04 + pulse(f, 107, 3) * 0.019,
        "mouthFunnel": 0.19 * opening + 0.085 * pursing,
        "mouthPucker": pursing,
        "cheekPuff": ease(
            f, (1, 0), (71, 0), (87, 0.16), (106, 0.35), (129, 0.19), (155, 0.07), (168, 0.03)
        )
        + chew * 0.06,
        "browInnerUp": max(0, focus) * 0.63,
    }
    for side, weight in [("Right", 1.12), ("Left", 0.88)]:
        face.update(
            {
                "eyeBlink" + side: blink,
                "eyeLookDown" + side: (1 - blink) * max(0, down) * 0.025,
                "eyeWide" + side: (1 - blink) * max(0, -down) * 0.034,
                "eyeSquint" + side: (0.07 + 0.25 * smile) * (1 - blink),
                "cheekSquint" + side: 0.22 * smile + pulse(f, 93, 10) * 0.06,
                "mouthSmile" + side: smile * weight,
                "mouthDimple" + side: smile * weight * 0.23,
                "mouthUpperUp" + side: 0.23 * opening,
                "mouthLowerDown" + side: 0.17 * opening,
                "browOuterUp" + side: max(0, focus) * weight,
                "browDown" + side: max(0, -focus) + 0.045 * blink,
                "noseSneer" + side: 0.06 * opening,
            }
        )

    # The tines move in world space on the lift and lock to the lips for the bite.
    x = ease(
        f,
        (1, -25),
        (14, -18),
        (22, -22),
        (34, -49),
        (43, -62),
        (56, -38),
        (69, -10),
        (87, -65),
        (99, -103),
        (118, -81),
        (143, -40),
        (167, -28),
    )
    y = ease(
        f,
        (1, -119),
        (17, -108),
        (26, -112),
        (39, -112),
        (49, -64),
        (65, 2),
        (81, -57),
        (96, -98),
        (127, -102),
        (163, -125),
    )
    z = ease(
        f,
        (1, 48),
        (10, 44),
        (18, 52),
        (25, 70),
        (33, 115),
        (45, 208),
        (55, 261),
        (69, 282),
        (84, 261),
        (95, 211),
        (108, 123),
        (123, 55),
        (136, 50),
        (154, 45),
        (166, 49),
    )
    entry = ease(
        f,
        (45, -113),
        (53, -79),
        (61, -36),
        (67, -5),
        (72, 19),
        (75, 22),
        (80, 8),
        (88, -42),
        (95, -87),
        (101, -116),
    )
    h = ease(
        f,
        (46, -47),
        (57, -27),
        (64, -12),
        (71, -9.15),
        (75, -8),
        (82, -2.9),
        (87, -6),
        (96, -52),
        (101, -84),
    )
    pos = np.array([x, y, z])
    tied = smooth((f - 48) / 12) * smooth((98 - f) / 11)
    aim = pivot + head @ np.array([0.42 * entry - 1.4, entry, h])
    tip = pos + (aim - pos) * tied
    phi = ease(
        f,
        (1, 43),
        (20, 56),
        (36, 59),
        (50, 50),
        (69, 39),
        (79, 40),
        (95, 51),
        (119, 62),
        (147, 50),
        (170, 58),
    )
    theta = ease(
        f,
        (1, -63),
        (16, -60),
        (27, -38),
        (42, -8),
        (56, 8),
        (68, 14.5),
        (77, 14),
        (88, 11),
        (101, 0),
        (119, -33),
        (132, -51),
        (170, -57),
    )
    roll = ease(
        f,
        (1, -84),
        (10, -43),
        (23, -9),
        (37, 3),
        (64, 1.3),
        (75, 3),
        (86, -4),
        (110, -17),
        (128, -69),
        (160, 4),
        (172, 17),
    )
    utensil = rotate(Z, 90 - phi) @ rotate(Y, -theta) @ rotate(X, roll)
    return Action(f, torso, origin, head, pivot, face, (look, down), tip, utensil)


def hand_frame():
    # Handle crosses the thumb web and rests on the side of the middle finger.
    d = unit(np.array([0.81, -0.35, -0.49]))
    y = unit(np.cross(Y, d))
    return np.stack([d, y, np.cross(d, y)], axis=0)
