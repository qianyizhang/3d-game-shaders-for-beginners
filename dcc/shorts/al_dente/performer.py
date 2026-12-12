"""Fictional diner sculpt and deformation, in millimetres, with -Y facing the lens."""

import json
from io import BytesIO
from pathlib import Path

import numpy as np


def obj(path, group=None):
    vertices, textures, cells, loops = [], [], [], []
    active = None
    for line in path.read_text().splitlines():
        parts = line.split()
        if not parts:
            continue
        tag, *data = parts
        if tag == "v":
            vertices.append(data[:3])
        elif tag == "vt":
            textures.append(data[:2])
        elif tag == "g":
            active = data[0]
        elif tag == "f" and (group is None or active == group):
            corners = [p.split("/") for p in data]
            cells.append(tuple(int(p[0]) - 1 for p in corners))
            loops.extend(int(p[1]) - 1 for p in corners)
    return axes(np.array(vertices, float)), cells, np.array(textures, float)[loops]


def axes(v):
    return v[:, (0, 2, 1)] * (100, -100, 100)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def rotate(axis, angle):
    x, y, z = unit(np.array(axis))
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    a = np.radians(angle)
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * (k @ k)


def sculpt():
    for group, factor in [("caucasian", 0.68), ("asian", 0.18), ("african", 0.14)]:
        for age, amount in [("young", 0.72), ("old", 0.28)]:
            yield f"macrodetails/{group}-male-{age}", factor * amount
    yield "macrodetails/universal-male-young-maxmuscle-averageweight", 0.38
    yield "macrodetails/universal-male-young-averagemuscle-maxweight", 0.16
    yield "head/head-rectangular", 0.14
    yield "head/head-age-incr", 0.17
    yield "chin/chin-width-incr", 0.22
    yield "chin/chin-prominent-incr", 0.26
    yield "nose/nose-curve-convex", 0.26
    yield "nose/nose-hump-incr", 0.21
    yield "nose/nose-point-down", 0.12
    yield "mouth/mouth-scale-horiz-incr", 0.25
    yield "mouth/mouth-lowerlip-height-incr", 0.12
    yield "mouth/mouth-laugh-lines-in", 0.16
    yield "eyebrows/eyebrows-trans-down", 0.1
    for side in "lr":
        yield f"eyes/{side}-eye-bag-incr", 0.18
        yield f"cheek/{side}-cheek-bones-incr", 0.21


class Diner:
    def __init__(self, folder, targets=None):
        self.source = Path(folder)
        self.rest, self.faces, self.uv = obj(self.source / "3dobjs/base.obj", "body")
        self.neutral = self.rest.copy()
        for name, amount in sculpt() if targets is None else targets:
            self.neutral += amount * self.target(name)
        rig = json.loads((self.source / "rigs/default.mhskel").read_text())
        self.bones = {
            name: np.array([self.neutral[rig["joints"][b[key]]].mean(axis=0) for key in ("head", "tail")])
            for name, b in rig["bones"].items()
        }
        weights = json.loads((self.source / "rigs/default_weights.mhw").read_text())["weights"]
        self.weights = {}
        for name, values in weights.items():
            w = np.zeros(len(self.rest))
            if values:
                ids, vals = np.array(values).T
                w[ids.astype(int)] = vals
            self.weights[name] = w

    def target(self, name):
        data = (self.source / "targets" / (name + ".target")).read_bytes()
        v = np.loadtxt(BytesIO(data))
        delta = np.zeros_like(self.rest)
        delta[v[:, 0].astype(int)] = axes(v[:, 1:])
        return delta


class Fitted:
    """Interpolate the CC0 accessory's bind points on the morph helpers."""

    def __init__(self, actor, name):
        path = actor.source / name
        _, self.faces, self.uv = obj(path.with_suffix(".obj"))
        lines = path.with_suffix(".mhclo").read_text().split("verts 0")[1].split("delete_verts")
        entries = [row.split() for row in lines[0].strip().splitlines() if row.strip()]
        ids, w, offset = [], [], []
        for row in entries:
            if len(row) == 1:
                row = row * 3 + [1, 0, 0, 0, 0, 0]
            ids.append(row[:3])
            w.append(row[3:6])
            offset.append(row[6:9])
        self.ids = np.array(ids, int)
        self.coef = np.array(w, float)
        self.coef /= self.coef.sum(axis=1, keepdims=True)
        self.base = self.sample(actor.neutral) + axes(np.array(offset, float))
        self.covered = set()
        if len(lines) > 1:
            tokens = lines[1].split()
            for i, token in enumerate(tokens):
                if token == "-":
                    self.covered.update(range(int(tokens[i - 1]), int(tokens[i + 1]) + 1))
                else:
                    self.covered.add(int(token))

    def sample(self, points):
        return np.einsum("ij,ij...->i...", self.coef, points[self.ids])


def aim(src, dst):
    a, b = unit(src), unit(dst)
    cross = np.cross(a, b)
    return rotate(cross, np.degrees(np.arctan2(np.linalg.norm(cross), a @ b)))


def index_faces(faces, uv, keep):
    """Discard unseen parts of the base before baking positions into the scene."""
    selected = np.array([keep[np.asarray(f)].all() for f in faces])
    verts = np.flatnonzero(keep)
    lookup = np.full(len(keep), -1)
    lookup[verts] = np.arange(len(verts))
    return (
        verts,
        [tuple(lookup[list(f)]) for f, show in zip(faces, selected, strict=True) if show],
        uv[np.repeat(selected, list(map(len, faces)))],
    )


class Portrait:
    def __init__(self, folder, channels, grip, *, model=None, suit="male_casualsuit01"):
        self.model = a = model if model is not None else Diner(folder)
        self.channels = {key: a.target("faceunits/" + key) for key in channels}
        # Match the dental helpers to the longer downward arc of the lips.
        self.channels["jawOpen"][14992:15060, 2] -= 6.0
        self.shirt = shirt = Fitted(a, f"clothes/{suit}/{suit}")
        self.teeth = Fitted(a, "teeth/teeth_base/teeth_base")
        self.tongue = Fitted(a, "tongue/tongue01/tongue01")
        keep = (np.arange(len(a.neutral)) < 13380) & (a.neutral[:, 2] > 72)
        keep[list(shirt.covered)] = False
        self.skin = index_faces(a.faces, a.uv, keep)
        self.fabric = index_faces(shirt.faces, shirt.uv, shirt.base[:, 2] > 0)
        self.grip = grip
        self.right_hand = self.hold()

        def sum_weights(prefixes):
            return sum(w for k, w in a.weights.items() if k.startswith(prefixes) and k.endswith(".R"))

        total = np.maximum(sum(a.weights.values()), 0.01)
        limb = [
            sum_weights("upperarm"),
            sum_weights("lowerarm"),
            sum_weights(("wrist", "finger", "metacarpal")),
        ]
        self.arm = np.stack(limb, axis=1) / total[:, None]
        self.slv = shirt.sample(np.stack(limb, axis=1)) / np.maximum(shirt.sample(total)[:, None], 0.01)
        self.slv = np.clip(self.slv, 0.0, 1.0)
        self.slv /= np.maximum(self.slv.sum(axis=1, keepdims=True), 1)
        self.swing = 1 - smooth((a.neutral[:, 2] - 620) / 100)
        self.swing *= smooth((a.neutral[:, 1] + 115) / 26) + smooth((669 - a.neutral[:, 2]) / 25)
        self.swing = np.minimum(1, self.swing)

    def hold(self, guides=None):
        """Skin each phalanx about its joint in an orthonormal palm frame."""
        a = self.model
        base = a.bones["wrist.R"][0]
        u = unit(a.bones["finger3-1.R"][0] - base)
        w = unit(np.cross(u, a.bones["finger2-1.R"][0] - a.bones["finger5-1.R"][0]))
        palm = np.stack([u, np.cross(w, u), w])
        local = (a.neutral - base) @ palm.T
        bent = local.copy()
        # Guide joints from the base to the tip. Preserve the three bone lengths.
        if guides is None:
            guides = [
                [(61, 45, -17), (90, 48, -38), (114, 35, -43)],
                [(135, 29, -11), (152, 25, -26), (153, 18, -52)],
                [(133, 3, -24), (133, 13, -49), (107, 13, -61)],
                [(118, -20, -29), (104, -18, -53), (80, -15, -51)],
                [(107, -38, -24), (94, -37, -40), (72, -34, -41)],
            ]
        total = np.maximum(sum(a.weights.values()), 1e-6)
        for finger, goals in enumerate(guides, 1):
            for segment, goal in enumerate(goals, 1):
                name = f"finger{finger}-{segment}.R"
                p, q = (a.bones[name] - base) @ palm.T
                if segment == 1:
                    start = p
                turn = aim(q - p, goal - start)
                mask = a.weights[name] / total
                bent += (start + (local - p) @ turn.T - local) * mask[:, None]
                start = start + turn @ (q - p)
        self.palm = palm
        return bent

    def pose(self, take):
        a = self.model
        # The torso follows the lean. A smooth distribution through the neck
        # leaves the lips in the same space as the tip during contact.
        shift = sum(self.channels[k] * val for k, val in take.face.items() if val)
        head = take.world(a.neutral + shift)
        body = a.neutral @ take.torso.T + take.origin
        skin = head + (body - head) * self.swing[:, None]
        fabric = self.shirt.base @ take.torso.T + take.origin

        palm = take.utensil @ self.grip
        wrist = take.fork([-117.0, 0.0, 0.0]) - palm @ np.array([121.0, 22.0, -36.0])
        start = a.bones["upperarm01.R"][0]
        hinge = a.bones["lowerarm01.R"][0]
        end = a.bones["wrist.R"][0]
        shoulder = take.origin + take.torso @ start
        line = wrist - shoulder
        u = unit(line)
        reach = np.linalg.norm(line)
        # Bias the elbow out and down. The sleeve masks the extra shoulder
        # translation for the first overhead turn, outside the macro framing.
        l1, l2 = np.linalg.norm(start - hinge), np.linalg.norm(hinge - end)
        along = (reach**2 + l1**2 - l2**2) / (2 * reach)
        pole = np.array([-1.05, -0.5, -1.42])
        elbow = shoulder + along * u + unit(pole - u * (pole @ u)) * np.sqrt(max(25, l1**2 - along**2))
        r1 = aim(hinge - start, elbow - shoulder)
        r2 = aim(end - hinge, wrist - elbow)

        for base, current, weight in ((a.neutral, skin, self.arm), (self.shirt.base, fabric, self.slv)):
            moving = weight.sum(axis=1) > 0
            pts, w = base[moving], weight[moving]
            upper = (pts - start) @ r1.T + shoulder
            lower = (pts - end) @ r2.T + wrist
            hand = self.right_hand[moving] if current is skin else (pts - end) @ self.palm.T
            current[moving] = (
                current[moving] * (1 - w.sum(axis=1, keepdims=True))
                + upper * w[:, 0:1]
                + lower * w[:, 1:2]
                + (hand @ palm.T + wrist) * w[:, 2:3]
            )

        mouth = [take.world(m.base + m.sample(shift)) for m in (self.teeth, self.tongue)]
        return (skin[self.skin[0]], fabric[self.fabric[0]], *mouth)
