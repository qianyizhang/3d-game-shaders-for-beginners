"""Shape and rig for the two takes, in MakeHuman millimetres."""

import numpy as np
from performer import Diner, Portrait, smooth, unit, aim, rotate
from motion import hand_frame
from cues import tick, soft

EYE_CENTER = 33.5
SUIT = "male_casualsuit06"
SKIN = "skins/middleage_african_male/middleage_darkskinned_male_diffuse.png"


def features():
    for family, amount in [("african", 0.80), ("caucasian", 0.16), ("asian", 0.04)]:
        for age, mix in [("young", 0.66), ("old", 0.34)]:
            yield f"macrodetails/{family}-male-{age}", amount * mix
    yield "macrodetails/universal-male-young-maxmuscle-averageweight", 0.48
    yield "macrodetails/universal-male-young-averagemuscle-maxweight", 0.14
    yield "head/head-rectangular", 0.28
    yield "head/head-age-incr", 0.18
    yield "chin/chin-width-incr", 0.15
    yield "chin/chin-prominent-incr", 0.30
    yield "chin/chin-height-incr", 0.10
    yield "nose/nose-scale-depth-incr", 0.22
    yield "nose/nose-point-width-incr", 0.16
    yield "nose/nose-width1-decr", 0.16
    yield "nose/nose-flaring-incr", 0.12
    yield "mouth/mouth-scale-horiz-incr", 0.36
    yield "mouth/mouth-upperlip-height-decr", 0.12
    yield "mouth/mouth-laugh-lines-in", 0.31
    yield "mouth/mouth-dimples-in", 0.24
    for side in "lr":
        yield f"eyes/{side}-eye-bag-incr", 0.35
        yield f"cheek/{side}-cheek-bones-incr", 0.34
        yield f"cheek/{side}-cheek-volume-decr", 0.17
        yield f"ears/{side}-ear-scale-incr", 0.24
        yield f"ears/{side}-ear-wing-incr", 0.48
        yield f"ears/{side}-ear-rot-forward", 0.31
        yield f"ears/{side}-ear-shape-round", 0.56


def cast(root, channels, comic):
    model = Diner(root, features())
    pts = model.neutral
    x, y, z = pts.T
    # Register the lip line and lids with the shared fork and ocular rig.
    original = Diner(root).neutral
    delta = (original[[468, 493]] - pts[[468, 493]]).mean(0)
    # The macro targets also change total stature. Move the skeleton with it.
    pts[:, 2] += delta[2]
    for joint in model.bones.values():
        joint[:, 2] += delta[2]
    delta[2] = 0
    mouth = (
        smooth((-y - 70) / 50)
        * smooth((z - 649) / 38)
        * smooth((784 - z) / 36)
        * smooth((68 - abs(x)) / 30)
    )
    pts[:] += delta * mouth[:, None]
    socket = smooth((27 - np.hypot(abs(x) - 30, z - 796)) / 14) * smooth((-y - 91) / 20)
    pts[:] += (original - pts) * socket[:, None]
    # The ears break the silhouette, the temples are close-cropped and the
    # cheek narrows under each zygoma. Keep shifts off of the lips and lids.
    ear = (
        smooth((abs(x) - 66) / 12)
        * smooth((z - 719) / 28)
        * smooth((841 - z) / 20)
        * smooth((y + 100) / 21)
    )
    x += np.sign(x) * ear * (7.4 if comic else 6.2)
    # Bring the rim and lobe around toward camera, leaving the concha set back.
    x += np.sign(x) * ear * (2.7 - 0.005 * (z - 781) ** 2)
    y -= 4.1 * ear
    y -= ear * 9.3
    jaw = smooth((abs(x) - 21) / 22) * smooth((-y - 60) / 25) * np.exp(-(((z - 711) / 25) ** 2))
    x -= np.sign(x) * jaw * 1.0
    face = smooth((-y - 75) / 32) * smooth((z - 658) / 30)
    # Widen the malar plane and taper toward the chin. Translate each
    # eyeball and its surrounding lids as a unit to retain blink closure.
    cheek = smooth((abs(x) - 28) / 21) * np.exp(-(((z - 758) / 49) ** 2))
    x += np.sign(x) * cheek * 6.2 * face
    socket = smooth((40 - np.hypot(abs(x) - 30, z - 796)) / 22) * smooth((abs(x) - 4) / 12)
    x += np.sign(x) * socket * (EYE_CENTER - 30.1) * face
    wings = np.exp(-(((z - 754) / 12) ** 2) - ((abs(x) - 15) / 10) ** 2) * face
    x += np.sign(x) * wings * 2.45
    y -= 2.65 * wings
    y += 2.2 * np.exp(-(((z - 781) / 19) ** 2) - (x / 7) ** 2) * face
    x += np.sign(x) * 1.9 * face * np.exp(-(((abs(x) - 23) / 12) ** 2) - ((z - 727) / 15) ** 2)
    y -= 2.1 * cheek * face
    # Round the ears and shorten the nasal tip.
    z += ear * (5.6 - 0.085 * (z - 795))
    y += 2.95 * face * np.exp(-(((z - 756) / 8) ** 2) - (x / 9) ** 2)
    x += np.sign(x) * 1.85 * face * np.exp(-(((abs(x) - 29) / 14) ** 2) - ((z - 726) / 20) ** 2)
    # Soften the chin and lift the lower orbital shelf.
    z += 2.7 * face * smooth((714 - z) / 28)
    y -= 1.5 * face * np.exp(-(((z - 779) / 10) ** 2) - ((abs(x) - 33) / 18) ** 2)
    if comic:
        cranium = smooth((z - 805) / 53)
        z += 15 * cranium
        x *= 1 + 0.10 * cranium
        y -= cranium * 12
    person = Guest(root, channels, hand_frame(), model=model, suit=SUIT)
    if comic:
        person.grip = np.diag([1.0, -1.0, -1.0])
        person.right_hand = person.hold(
            [
                [(65, 45, -15), (88, 49, -32), (110, 36, -45)],
                [(140, 28, -16), (158, 26, -35), (154, 21, -60)],
                [(143, 3, -11), (161, 1, -33), (159, 0, -60)],
                [(135, -18, -10), (151, -17, -31), (148, -15, -58)],
                [(117, -35, -12), (132, -33, -28), (130, -30, -48)],
            ]
        )
        # Push the same expression rig into an intentionally rubbery reaction.
        bulge = np.exp(-(((abs(x) - 41) / 19) ** 2) - ((z - 750) / 27) ** 2) * face
        person.channels["cheekPuff"][:, 0] += np.sign(x) * 20 * bulge
        person.channels["cheekPuff"][:, 1] -= 12 * bulge
        for channel in ("browOuterUpRight", "browOuterUpLeft", "browInnerUp"):
            person.channels[channel] *= 1.63
    # Uncurl the two supporting fingers as the utensil settles. Keep the
    # thumb and gripping fingers in contact with the handle or handful.
    person.release = np.zeros_like(person.right_hand)
    wrist = model.bones["wrist.R"][0]
    for finger, angle in [(4, 12), (5, 18)]:
        group = f"finger{finger}-"
        knuckle = (model.bones[group + "1.R"][0] - wrist) @ person.palm.T
        weight = sum(w for k, w in model.weights.items() if k.startswith(group) and k.endswith(".R"))
        relaxed = (person.right_hand - knuckle) @ rotate([0, 1, 0], -angle).T + knuckle
        person.release += (relaxed - person.right_hand) * weight[:, None]
    person.comic = comic
    return person


class Guest(Portrait):
    """Plant the free hand on the rim while the torso moves forward."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        a = self.model
        # Shallow tension folds running from each shoulder down the jersey.
        x, y, z = self.shirt.base.T
        field = smooth((-y - 43) / 38) * smooth((z - 320) / 100) * smooth((610 - z) / 42)
        seam = abs(x) - 0.41 * (z - 444)
        y += field * (
            2.45 * np.sin(0.14 * seam + 0.00042 * (z - 475) ** 2)
            + 1.74 * np.sin(0.09 * x - 0.082 * z)
            + 1.15 * np.sin(0.22 * seam + 0.04 * z)
            - 4.5
        )
        self.left = a.bones["wrist.L"][0]
        u = unit(a.bones["finger3-1.L"][0] - self.left)
        w = unit(np.cross(u, a.bones["finger2-1.L"][0] - a.bones["finger5-1.L"][0]))
        self.relaxed = np.stack([u, np.cross(w, u), w])
        weights = []
        for part in ["upperarm", "lowerarm", ("wrist", "finger", "metacarpal")]:
            weights.append(sum(v for k, v in a.weights.items() if k.startswith(part) and k.endswith(".L")))
        weights = np.stack(weights, axis=1) / np.maximum(sum(a.weights.values())[:, None], 0.01)
        self.rest_arm = []
        for coords, indices, values in [
            (a.neutral, self.skin[0], weights),
            (self.shirt.base, self.fabric[0], self.shirt.sample(weights)),
        ]:
            keep = values[indices].sum(axis=1) > 0.0001
            ids = indices[keep]
            w = values[ids].clip(0, 1)
            self.rest_arm.append((keep, coords[ids], w / np.maximum(w.sum(1, keepdims=True), 1)))

    def pose(self, take):
        posed = super().pose(take)
        a = self.model
        f = tick(take.frame)
        if self.comic:
            give = soft(
                f,
                (1, 0.45),
                (28, 0.14),
                (38, 0.02),
                (53, 0.36),
                (68, 0.03),
                (85, 0.44),
                (107, 0),
                (129, 0.65),
                (147, 0.54),
            )
        else:
            give = soft(
                f,
                (1, 0.12),
                (18, 0.32),
                (34, 0.06),
                (43, 0.02),
                (63, 0.37),
                (85, 0.46),
                (107, 0.16),
                (124, 0.73),
                (146, 0.58),
            )
        idx = self.skin[0]
        delta = self.release[idx] * give
        posed[0][:] += delta @ (take.utensil @ self.grip).T
        wrist = np.array(
            [
                243 + soft(f, (1, 1.2), (33, -0.45), (81, 0.28), (112, -0.5), (144, 0.2)),
                -33,
                76.7 + 0.26 * np.cos(0.066 * f),
            ]
        )
        u = unit(np.array([-0.591, -0.81, -0.006]))
        w = unit(np.cross(u, [-0.81, 0.59, 0.05]))
        hand = np.stack([u, np.cross(w, u), w], axis=1) @ self.relaxed
        root = a.bones["upperarm01.L"][0]
        shoulder = take.origin + take.torso @ root
        hinge = a.bones["lowerarm01.L"][0]
        axis = unit(wrist - shoulder)
        reach = np.linalg.norm(wrist - shoulder)
        bicep = np.linalg.norm(hinge - root)
        fore = np.linalg.norm(self.left - hinge)
        along = (reach**2 + bicep**2 - fore**2) / (2 * reach)
        pole = np.array([1.0, 0.1, -0.19])
        elbow = (
            shoulder
            + along * axis
            + unit(pole - axis * (pole @ axis)) * np.sqrt(max(0.0, bicep**2 - along**2))
        )
        upper = aim(hinge - root, elbow - shoulder)
        lower = aim(self.left - hinge, wrist - elbow)
        for dst, (keep, points, weights) in zip(posed[:2], self.rest_arm, strict=True):
            forearm = points - self.left
            arm = (points - root) @ upper.T + shoulder
            rest = forearm @ hand.T + wrist
            dst[keep] = (
                dst[keep] * (1 - weights.sum(1, keepdims=True))
                + arm * weights[:, 0:1]
                + (forearm @ lower.T + wrist) * weights[:, 1:2]
                + rest * weights[:, 2:3]
            )
        return posed
