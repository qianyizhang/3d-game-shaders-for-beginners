"""Blocking in millimetres. The eyes lead and the body follows through."""

import numpy as np
from motion import Action, X, Y, Z
from performer import rotate
from cues import BITES, accent, arc, soft, tick, reach
from expression import eyes, expression

HANDFUL = np.array([-130.0, 25.0, 6.0])


def camera(frame, comic):
    t = tick(frame)
    dolly = arc(t, (-8, -0.04), (3, 0), (35, 0.38), (65, 0.91), (85, 1), (119, 0.75), (151, 0.69))
    orbit = arc(t, (-8, -19), (20, -16), (73, 5), (113, 12), (152, 14))
    pos = np.array([orbit, -861 + 34 * dolly, 267 - 18 * dolly])
    aim = np.array([3.0, -60, 174 + 6 * dolly])
    if comic:
        # A single gentle follow, avoiding per-bite camera shake.
        aim += [11 + 2.8 * reach(t - 4), 0, 48 - 2.4 * reach(t - 6)]
        pos += [17, 112, 12]
    return pos, aim


def block(t, comic):
    def move(*p):
        return arc(t, *p)

    if comic:
        # The three reaches have different attack, distance and recovery.
        yaw = move(
            (-4, 16),
            (19, 18),
            (31, 23),
            (41, 31),
            (56, 16),
            (70, 27),
            (83, 20),
            (96, 14),
            (110, 33),
            (125, 16),
            (138, 6),
            (151, 7),
        )
        bank = move(
            (-2, -6),
            (17, 2),
            (31, -2),
            (44, 5),
            (56, 1),
            (71, -6),
            (81, -2),
            (92, 5),
            (105, 2),
            (115, -2),
            (132, -6),
            (149, -4),
        )
        pitch = move(
            (-4, 13),
            (17, 9),
            (28, 12),
            (41, 21),
            (55, 9),
            (70, 16),
            (86, 6),
            (98, 10),
            (111, 21),
            (122, 12),
            (139, 5),
            (152, 7),
        )
        x = move(
            (-2, 12),
            (14, 21),
            (25, 17),
            (39, 51),
            (55, 23),
            (69, 39),
            (83, 17),
            (93, 12),
            (109, 53),
            (123, 22),
            (138, 10),
            (151, 12),
        )
        y = -72 - 66 * reach(t) + 7 * accent(t, 89, 7, 9)
        z = move(
            (-6, 204),
            (13, 197),
            (22, 202),
            (40, 167),
            (54, 199),
            (70, 178),
            (88, 206),
            (96, 201),
            (109, 165),
            (125, 198),
            (142, 205),
            (154, 201),
        )
        lean = 24 + 4.1 * reach(t + 2)
        shoulder = np.array([-20 + 12 * reach(t - 2), 348 - 23 * reach(t - 1), -374 - 8 * reach(t - 2)])
    else:
        # A small hesitation, then he moves toward the approaching fork.
        bank = move(
            (-8, -2),
            (8, -3.6),
            (27, 1.7),
            (42, 3.7),
            (55, 5.1),
            (65, 7.2),
            (84, 2.5),
            (101, -0.2),
            (119, -3.2),
            (136, -2),
            (151, -1.5),
        )
        yaw = move(
            (-6, -8),
            (14, -10.3),
            (29, -5.3),
            (41, -3.5),
            (53, -1.7),
            (65, 2.4),
            (79, 1.9),
            (94, -1.2),
            (112, 2.4),
            (125, 2),
            (139, -0.9),
            (154, -0.6),
        )
        pitch = move(
            (-6, 13),
            (12, 16),
            (24, 15),
            (36, 11.5),
            (44, 12),
            (60, 7.7),
            (71, 8.8),
            (88, 14.4),
            (97, 13.2),
            (113, 6),
            (124, 5.3),
            (134, 6.4),
            (149, 5.6),
        )
        pitch += 0.32 * accent(t, 100, 4, 5) + 0.23 * accent(t, 112, 4, 6) + 0.18 * accent(t, 126, 4, 6)
        lean = move(
            (-6, 23),
            (10, 23.9),
            (28, 28.2),
            (39, 29.7),
            (60, 28.6),
            (81, 29.2),
            (93, 28.5),
            (117, 24),
            (134, 23.1),
            (151, 23.6),
        )
        x = move(
            (-4, 14),
            (11, 16),
            (26, 7),
            (39, -1),
            (48, 0.3),
            (64, 10.4),
            (83, 5.8),
            (99, 2.1),
            (117, 8.7),
            (132, 11),
            (151, 9),
        )
        y = move(
            (-7, 3),
            (9, -1),
            (23, -24),
            (40, -76),
            (51, -74),
            (67, -61),
            (83, -69),
            (92, -68),
            (111, -32),
            (129, -17),
            (145, -20),
        )
        z = move(
            (-2, 211),
            (13, 212),
            (23, 205),
            (40, 182),
            (48, 183),
            (61, 188),
            (72, 187),
            (90, 181),
            (102, 190),
            (120, 207),
            (133, 205),
            (146, 208),
        )
        shoulder = np.array(
            [
                move((-7, 30), (12, 26), (38, 9), (70, 8), (103, 6), (141, 9), (154, 8)),
                move((-2, 402), (24, 416), (45, 397), (77, 403), (98, 396), (130, 390), (147, 391)),
                move((-2, -369), (20, -361), (47, -372), (89, -366), (118, -383), (140, -390), (155, -389)),
            ]
        )
    # Shoulder roll and breathing pivot around the chest, not around the floor.
    breath = arc(
        t,
        (-5, 0.1),
        (17, 1),
        (38, 0.18),
        (54, 0),
        (82, 0.45),
        (99, 0.01),
        (119, 0.83),
        (141, 0.17),
        (154, 0.25),
    )
    twist = arc(
        t, (-8, -1), (13, -0.7), (34, 1.4), (54, 1.2), (86, 0.15), (112, -1.4), (138, -0.9), (150, -1)
    )
    base = rotate(X, lean)
    torso = rotate(Z, twist) @ rotate(Y, twist * 0.8) @ base
    origin = shoulder + (base - torso) @ np.array([0.0, -25, 555]) + [0, -1.6 * breath, 2.25 * breath]
    head = rotate(Z, yaw) @ rotate(Y, bank) @ rotate(X, pitch)
    return np.array([x, y, z]), head, torso, origin


def fork(t, pivot, head):
    def move(*p):
        return arc(t, *p)

    # Approach and withdrawal are separate arcs. Keep the utensil still
    # relative to the lower lip only during the actual transfer.
    phi = move(
        (-7, 36), (9, 34), (23, 41), (38, 52), (44, 51), (59, 27), (68, 24), (86, 32), (113, 43), (147, 49)
    )
    theta = move(
        (-5, -28),
        (10, -19),
        (23, -3),
        (38, 8),
        (45, 6),
        (60, -6),
        (79, -15),
        (101, -40),
        (112, -46),
        (124, -43),
        (146, -34),
    )
    roll = move(
        (-6, -62),
        (7, -47),
        (21, -13),
        (34, -1),
        (45, 2.5),
        (65, 17),
        (80, 24),
        (101, 12),
        (124, -17),
        (143, -26),
        (153, -24),
    )
    utensil = rotate(Z, phi) @ rotate(Y, -theta) @ rotate(X, roll)
    free = np.array(
        [
            move(
                (-6, -45),
                (7, -41),
                (19, -30),
                (29, -15),
                (41, 10),
                (50, -2),
                (60, 8),
                (65, 7),
                (80, -30),
                (99, -49),
                (115, -48),
                (130, -37),
                (149, -33),
            ),
            move(
                (-3, -128),
                (13, -134),
                (24, -108),
                (34, -77),
                (41, -62),
                (50, -106),
                (61, -136),
                (82, -148),
                (105, -131),
                (120, -125),
                (150, -124),
            ),
            move(
                (-5, 76),
                (4, 93),
                (15, 131),
                (26, 160),
                (36, 174),
                (44, 176),
                (53, 161),
                (66, 137),
                (82, 111),
                (104, 58),
                (113, 51),
                (125, 53),
                (145, 58),
            ),
        ]
    )
    entry = soft(
        t, (11, -108), (22, -59), (31, -15), (36, 6), (40, 14.5), (43, 12.6), (48, -8), (55, -50), (65, -85)
    )
    sideways = move((13, -47), (22, -40), (31, -15), (38, 8), (42, 10), (49, -5), (55, -2), (64, 0))
    height = move((12, -64), (24, -26), (34, -12), (39, -8), (45, -7), (51, -11), (62, -29))
    lock = soft(t, (18, 0), (33, 1), (46, 1), (61, 0))
    return free * (1 - lock) + (pivot + head @ [sideways, entry, height]) * lock, utensil


def cupped(t, pivot):
    # Bring the hand up ahead of the head and allow the elbow to settle later.
    # All three catches are constrained, with independent anticipation arcs.
    def move(*p):
        return arc(t, *p)

    phi = move((-7, 7), (23, 20), (40, 13), (56, 9), (68, 17), (88, 12), (110, 20), (127, 8), (151, 6))
    theta = move(
        (-6, 0),
        (20, 5),
        (35, 12),
        (51, 6),
        (64, 11),
        (79, 3),
        (94, 4),
        (105, 14),
        (120, 3),
        (142, 1),
        (155, 2),
    )
    roll = move(
        (-4, -16), (19, -12), (36, -19), (52, -25), (71, -13), (86, -19), (102, -12), (126, -21), (149, -15)
    )
    orientation = rotate(Z, phi) @ rotate(Y, -theta) @ rotate(X, roll)
    ball = np.array(
        [
            move(
                (-4, -7),
                (13, 5),
                (27, 19),
                (37, 60),
                (53, 26),
                (67, 43),
                (81, 22),
                (94, 19),
                (107, 61),
                (122, 25),
                (143, -4),
                (152, -3),
            ),
            move(
                (-8, -160),
                (20, -154),
                (37, -177),
                (54, -157),
                (69, -170),
                (88, -149),
                (109, -178),
                (126, -156),
                (151, -151),
            ),
            move(
                (-6, 74),
                (7, 89),
                (23, 131),
                (35, 153),
                (41, 146),
                (55, 132),
                (66, 158),
                (78, 132),
                (91, 130),
                (104, 151),
                (112, 139),
                (121, 127),
                (141, 78),
                (154, 77),
            ),
        ]
    )
    for i, c in enumerate(BITES):
        weight = 0.92 * accent(t, c, 6.4, 6.6)
        ball += weight * (pivot + [14 - 3 * i, -43, -22] - ball)
    return ball - orientation @ HANDFUL, orientation


def take(frame, comic=False):
    t = tick(frame)
    pivot, head, torso, origin = block(t, comic)
    lens, _ = camera(frame, comic)
    gaze = eyes(t, head, pivot, lens, comic)
    face = expression(t, gaze, comic)
    tip, utensil = cupped(t, pivot) if comic else fork(t, pivot, head)
    return Action(frame, torso, origin, head, pivot, face, gaze, tip, utensil)
