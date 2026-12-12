"""Eye targets, lid follow, jaw travel and the reaction after the bite."""

import numpy as np
from motion import LIP, action
from cues import BITES, CHEWS, EXTRA, accent, blink, soft, reach, arc

CHANNELS = (*action(1).face, *EXTRA)


def eyes(t, head, pivot, lens, comic):
    # Express the gaze target in the moving skull. A saccade finishes before
    # the brows and head catch up. During fixation the eyes compensate for yaw.
    direction = head.T @ (lens - pivot) - ([0, -128, 797] - LIP)
    yaw = np.degrees(np.arctan2(direction[0], -direction[1]))
    pitch = -np.degrees(np.arctan2(direction[2], np.hypot(*direction[:2])))
    if comic:
        contact = soft(
            t,
            (1, 0.12),
            (10, 0.15),
            (18, 0.74),
            (23, 0.73),
            (32, 0.14),
            (43, 0.14),
            (52, 0.80),
            (55, 0.80),
            (64, 0.16),
            (72, 0.14),
            (82, 0.70),
            (88, 0.74),
            (98, 0.13),
            (111, 0.13),
            (121, 0.92),
            (126, 0.97),
            (144, 1),
        )
        across = soft(t, (1, -8), (18, -6), (37, -3), (57, -7), (72, 1), (89, -7), (107, -3), (144, -9))
        down = soft(t, (1, 19), (27, 13), (39, 4), (53, 13), (68, 5), (88, 16), (107, 3), (122, 15))
    else:
        contact = soft(
            t, (1, 0), (39, 0), (43, 0.06), (48, 1), (77, 1), (85, 0.24), (94, 0.18), (101, 1), (145, 1)
        )
        across = soft(
            t, (1, -11), (13, -8.5), (23, -9), (33, -5), (41, -6), (66, -4), (88, -7.5), (111, -6)
        )
        down = soft(t, (1, 18), (11, 16), (22, 13), (32, 9), (41, 7), (72, 15), (88, 17), (109, 10))
    # Small refixations in the held look, never a continuous wandering pupil.
    glance = soft(
        t,
        (1, 0),
        (49, 0),
        (53, 1.18),
        (64, 1.05),
        (67, -0.25),
        (89, 0),
        (106, 0.1),
        (110, -0.96),
        (123, -0.85),
        (127, 0.35),
        (144, 0.48),
    )
    return (across + (yaw + 0.65 + glance - across) * contact, down + (pitch + 1.16 - down) * contact)


def chewing(t, comic):
    # Open, translate laterally, then return under pressure. Phase and force
    # change from bite to bite, with the cheek lagging the jaw.
    beats = (
        [(49, 0.64), (58, 0.35), (79, 0.72), (91, 0.55), (119, 0.69), (134, 0.35)]
        if comic
        else list(zip(CHEWS, [0.96, 0.76, 0.56, 0.29], strict=True))
    )
    gap = side = press = fullness = 0.0
    for i, (hit, amount) in enumerate(beats):
        gap += amount * accent(t, hit, 3.6 + 0.28 * i, 2.8 + 0.18 * i)
        side += amount * (1 if i % 2 == 0 else -0.63) * accent(t, hit + 1.8, 3.9, 4.6)
        press += amount * accent(t, hit + 3.4, 1.95, 3.3)
        fullness += amount * accent(t, hit + 2.5, 4.4, 5.3)
    return gap, side, press, fullness


def expression(t, gaze, comic):
    def at(*points):
        return soft(t, *points)

    gap, sweep, press, fullness = chewing(t, comic)
    if comic:
        # Each bite has its own size and recovery. The last one is a stretch.
        opening = 0.034 + sum(
            h * accent(t, c - 2.8, 6.7, 5.6) for c, h in zip(BITES, [0.76, 0.62, 0.83], strict=True)
        )
        purse = 0.13 + 0.29 * sum(accent(t, c + 6, 3.8, 6) for c in BITES) + 0.19 * accent(t, 131, 7, 10)
        smile = arc(
            t,
            (1, 0.08),
            (16, 0.28),
            (35, 0.04),
            (54, 0.29),
            (67, 0.075),
            (80, 0.15),
            (92, 0.34),
            (106, 0.105),
            (112, 0.064),
            (119, 0.153),
            (136, 0.57),
            (145, 0.43),
        )
        lift = at(
            (1, 0.16),
            (19, 0.64),
            (30, 0.36),
            (43, 0.45),
            (53, 0.18),
            (61, 0.59),
            (73, 0.17),
            (87, 0.69),
            (106, 0.35),
            (119, 0.23),
            (130, 0.62),
            (144, 0.30),
        )
        puff = 0.07 + 0.59 * sum(accent(t, c + 9, 5.2, 8) for c in BITES)
        squint = 0.15 * reach(t)
        blinks = [(28, 1.94, 0.30, 3.55), (75, 2.14, 0.66, 4.21), (112, 2.35, 1.45, 4.95)]
    else:
        opening = at(
            (1, 0.014),
            (17, 0.008),
            (23, 0.052),
            (29, 0.34),
            (36, 0.737),
            (39, 0.71),
            (43, 0.44),
            (49, 0.14),
            (56, 0.104),
            (64, 0.118),
            (71, 0.099),
            (77, 0.115),
            (83, 0.089),
            (89, 0.061),
            (94, 0.008),
            (97, 0),
        )
        purse = at(
            (1, 0.018),
            (20, 0.036),
            (34, 0.05),
            (41, 0.12),
            (51, 0.46),
            (58, 0.56),
            (66, 0.51),
            (75, 0.65),
            (81, 0.54),
            (88, 0.68),
            (94, 0.31),
            (100, 0.05),
            (110, 0),
        )
        smile = arc(
            t,
            (1, 0.12),
            (15, 0.16),
            (29, 0.025),
            (43, 0.04),
            (54, 0.11),
            (64, 0.16),
            (81, 0.04),
            (97, 0.02),
            (106, 0.08),
            (115, 0.19),
            (121, 0.24),
            (132, 0.62),
            (140, 0.58),
            (146, 0.50),
        )
        # The moment of recognition occurs during the slurp.
        lift = at(
            (1, 0.12),
            (16, 0.06),
            (24, 0.09),
            (34, 0.18),
            (43, 0.08),
            (49, 0.23),
            (56, 0.66),
            (61, 0.68),
            (72, 0.36),
            (81, 0.19),
            (94, 0.02),
            (104, 0.15),
            (111, 0.13),
            (124, 0.27),
            (139, 0.12),
            (146, 0.13),
        )
        puff = at(
            (1, 0),
            (39, 0),
            (55, 0.065),
            (67, 0.113),
            (77, 0.09),
            (94, 0.31),
            (108, 0.26),
            (130, 0.084),
            (146, 0.03),
        )
        squint = 0.13 * accent(t, 39, 5, 7) + 0.19 * accent(t, 90, 6, 7)
        blinks = [(36.6, 2.25, 0.65, 4.25), (93.4, 2.4, 1.8, 5.2)]
    jaw = 0.132 * gap
    pull = 0.11 * sweep + 0.047 * accent(t, 125, 7, 13)
    result = dict.fromkeys(CHANNELS, 0.0)
    result.update(
        jawOpen=opening + jaw,
        jawRight=0.28 * max(sweep, 0),
        jawLeft=0.26 * max(-sweep, 0),
        jawForward=0.20 * opening + 0.115 * purse + 0.038 * fullness,
        mouthClose=jaw * 1.01,
        mouthFunnel=0.13 * opening + 0.095 * purse,
        mouthPucker=purse,
        mouthLeft=max(-pull, 0),
        mouthRight=max(pull, 0),
        mouthRollLower=0.058 * press,
        mouthRollUpper=0.036 * press,
        cheekPuff=puff + 0.057 * fullness,
        browInnerUp=0.64 * lift,
    )
    for side, sign in [("Right", 1), ("Left", -1)]:
        closed = min(1.0, sum(blink(t + sign * 0.09, *beat) for beat in blinks))
        # The smile starts on one side and reaches the eyes a little later.
        lead = accent(t, 126, 8, 10) * 0.117 + accent(t, 57, 6, 9) * 0.047
        corner = smile * (1 + 0.049 * sign) + sign * lead * smile / (abs(smile) + 0.087)
        lower_lid = 0.056 + squint + 0.075 * smile + 0.21 * accent(t, 136, 10, 14)
        raised = (1 + 0.19 * sign) * lift + 0.086 * sign * accent(t, 53, 4, 8)
        for name, value in {
            "eyeBlink": closed,
            "eyeLookDown": 0.019 * max(0, gaze[1]) * (1 - closed),
            "eyeLookUp": 0.014 * max(0, -gaze[1]) * (1 - closed),
            "eyeWide": (0.034 * max(0, -gaze[1]) + 0.28 * lift + 0.129 * comic) * (1 - closed),
            "eyeSquint": lower_lid * (1 - closed) * (1 + 0.08 * sign),
            "cheekSquint": 0.19 * smile
            + 0.09 * purse
            + 0.087 * fullness * (1 + 0.35 * sign)
            + 0.112 * accent(t, 135, 8, 14),
            "mouthSmile": corner,
            "mouthDimple": 0.38 * corner + 0.063 * press,
            "mouthPress": 0.058 * press * (1 + sign * 0.28),
            "mouthUpperUp": 0.168 * opening,
            "mouthLowerDown": 0.145 * opening,
            "browOuterUp": raised,
            "browDown": 0.041 * closed + 0.082 * squint,
            "noseSneer": 0.047 * opening + 0.061 * fullness,
        }.items():
            result[name + side] = min(1.0, max(0.0, value))
    return result
