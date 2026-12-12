"""Surface, eye optics, and the baked acting track."""

import bpy
import numpy as np

from motion import LIP, X, Z, hand_frame
from performer import Portrait, rotate, smooth
from studio import (
    bsdf,
    bump,
    geom,
    grain,
    group,
    item,
    lathe,
    link,
    morph,
    node,
    palette,
    shade,
    surface,
    texture,
    transform,
    tube,
    links,
)


def relief(mat):
    """Build a bind-space height and pigment field which follows expressions."""
    width, height = 1408, 1792
    x = np.linspace(-88, 88, width, dtype=np.float32)[None, :]
    z = np.linspace(665, 889, height, dtype=np.float32)[:, None]
    u = abs(x)
    rng = np.random.default_rng(4402)
    creases = np.zeros((height, width), np.float32)

    def bell(v):
        return np.exp(-np.square(v))

    for i, level in enumerate((819.6, 826.3, 834.4, 843.1)):
        offset = level + 0.45 * np.sin(x * 0.38 + i) + 1.33 * np.sin(x * 0.131 + 0.46 * i) + 0.001 * x**2
        creases += bell((z - offset) / (0.31 + i * 0.044)) * bell(x / (32 + i * 4)) * 0.129
    for i, level in enumerate((787.9, 784.9)):
        offset = level + 0.025 * (u - 31) ** 2 + 0.16 * np.cos(x * 0.89)
        creases += 0.24 * bell((z - offset) / (0.48 + i * 0.25)) * bell((u - 30) / 13.7)
    for slope in (0.14, -0.14, -0.46):
        offset = 795 + (u - 43) * slope + 0.3 * np.cos(x * 0.78)
        creases += 0.27 * bell((z - offset) / 0.37) * bell((u - 53) / 6.1)
    fold = 17 + (753 - z) * 0.49 - 0.0051 * (753 - z) ** 2
    creases += 0.47 * bell((u - fold) / 0.94) * bell((z - 740) / 13.6)
    creases += 0.32 * bell((u - 4.2 - (z - 810) * 0.29) / 0.69) * bell((z - 811) / 6.4)
    cheek = bell((u - 40) / 18) * bell((z - 767) / 19)
    eye = bell((u - 31) / 18.7) * bell((z - 797) / 10.9)
    nose = bell(u / 15) * bell((z - 757) / 16)
    lip = bell((u / 21) ** 2) * bell((z - 726.4) / 8)
    oil = 0.81 * nose + 0.42 * cheek + 0.71 * lip + 0.22 * bell(x / 35) * bell((z - 824) / 33)
    irregular = rng.random(creases.shape, dtype=np.float32)
    creases *= 0.62 + 0.65 * irregular
    melanin = np.zeros_like(creases)
    for _ in range(500):
        xx, zz, rad = rng.uniform(0.12, 0.88), rng.uniform(0.24, 0.82), rng.uniform(0.9, 4.25)
        i, j = int(zz * height), int(xx * width)
        r = int(3 * rad)
        distance = np.hypot(*np.ogrid[-r : r + 1, -r : r + 1])
        melanin[i - r : i + r + 1, j - r : j + r + 1] += rng.uniform(0.075, 0.51) * bell(distance / rad)
    values = np.stack(
        [
            0.42 * eye + 0.32 * cheek + 0.31 * nose + 0.49 * lip,
            0.53 - creases - 0.052 * irregular,
            1 - 0.39 * creases - 0.16 * eye - melanin,
            0.48 - 0.17 * oil,
        ],
        axis=2,
    )
    image = bpy.data.images.new("Complexion • relief / blush / spots / oil", width, height, alpha=True)
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(values, 0, 1).astype(np.float32).ravel())
    image.pack()
    tree = mat.node_tree
    coords = node(tree, "Attribute")
    coords.attribute_name = "Complexion"
    image_node = node(tree, "TexImage", Vector=coords.outputs["Vector"])
    image_node.image = image
    image_node.extension = "EXTEND"
    split = node(tree, "SeparateColor", Color=image_node.outputs["Color"])
    return (*split.outputs, image_node.outputs["Alpha"])


def skin(root):
    mat = surface(
        "Complexion  |  warm olive",
        "95583d",
        0.44,
        **{
            "Subsurface Weight": 0.41,
            "Subsurface Radius": (1, 0.47, 0.26),
            "Subsurface Scale": 0.00145,
            "Specular IOR Level": 0.31,
        },
    )
    t = mat.node_tree
    uv = node(t, "TexCoord").outputs["UV"]
    original = texture(mat, root / "skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png")
    red, relief_map, pigment_mask, rough = relief(mat)
    pores = grain(mat, uv, 1950, 2, 0.13)
    mottling = grain(mat, uv, 105, 4, 0.17)
    mask = palette(t, mottling, [(0.25, "b3785c"), (0.62, "e0c5aa"), (0.86, "f7ceac")])
    pigment = shade(t, original, mask, 0.65)
    pigment = shade(t, pigment, (1.075, 0.51, 0.42, 1), red)
    link(t, shade(t, pigment, pigment_mask), bsdf(mat).inputs["Base Color"])
    variation = palette(t, pores, [(0.28, (0.70,) * 3), (0.68, (1.22,) * 3)])
    link(t, shade(t, rough, variation, 0.78), bsdf(mat).inputs["Roughness"])
    base = bump(mat, relief_map, 1.05, 0.53, bump(mat, original, 0.48, 0.65))
    bump(mat, pores, 0.155, 0.55, base)
    return mat


def shirting(root):
    base = root / "clothes/male_casualsuit01"
    shirt = surface(
        "Indigo washed linen",
        "153742",
        0.78,
        **{"Specular IOR Level": 0.095, "Sheen Weight": 0.11, "Sheen Tint": (0.12, 0.19, 0.21, 1)},
    )
    t = shirt.node_tree
    tex = texture(shirt, base / "male_casualsuit01_diffuse.png")
    dye = shade(t, tex, (0.18, 0.49, 0.51, 1), 0.95)
    normal = node(
        t, "NormalMap", Strength=0.84, Color=texture(shirt, base / "male_casualsuit01_normal.png", True)
    )
    nap = grain(shirt, node(t, "TexCoord").outputs["UV"], 955, 2)
    thread = palette(t, nap, [(0.18, "45515a"), (0.56, "cdcecb"), (0.79, "ffffff")])
    link(t, shade(t, dye, thread, 0.81), bsdf(shirt).inputs["Base Color"])
    bump(shirt, nap, 0.46, 0.72, normal.outputs[0])
    return shirt


def oral(root, enamel):
    if enamel:
        file, name = "teeth/teeth_base/teeth.png", "Ivory"
    else:
        file, name = "tongue/tongue01/tongue01_diffuse.png", "Tongue"
    mat = surface(
        name, "b2503b", 0.28, **{"Coat Weight": 0.19, "Subsurface Weight": 0.23, "Subsurface Scale": 0.0006}
    )
    link(mat.node_tree, texture(mat, root / file), bsdf(mat).inputs["Base Color"])
    return mat


def eye(col, head, side, takes, center=30.1, iris_tint=(1.0, 1.0, 1.0)):
    # Pigmented iris behind a single wet highlight. Iris geometry follows the
    # corneal cap so gaze changes and glints move independently.
    name = "Left" if side == 1 else "Right"
    mount = item(col, name + " • eye", parent=head)
    eye_mat = surface(
        "Hazel • " + name,
        "675139",
        0.34,
        **{"Coat Weight": 0.92, "Coat Roughness": 0.058, "Coat IOR": 1.38, "Specular IOR Level": 0.16},
    )
    t = eye_mat.node_tree
    # The upper lid shades the rotating eyeball. Socket-space attenuation
    # keeps the red corners and the tear line fixed when the pupils move.
    relative = node(t, "TexCoord")
    relative.object = head
    offset = node(t, "VectorMath")
    offset.operation = "SUBTRACT"
    link(t, relative.outputs["Object"], offset.inputs[0])
    offset.inputs[1].default_value = ([center * side, -141.4, 795.45] - LIP) * 0.001
    norm = node(t, "VectorMath")
    norm.operation = "MULTIPLY"
    link(t, offset.outputs[0], norm.inputs[0])
    norm.inputs[1].default_value = (63, 43, 149)
    distance = node(t, "VectorMath")
    distance.operation = "LENGTH"
    link(t, norm.outputs[0], distance.inputs[0])
    socket = palette(
        t, distance.outputs["Value"], [(0.25, "ffffff"), (0.68, "ede1d7"), (0.88, "be9e8d"), (1, "704439")]
    )
    iris_color = node(t, "VertexColor").outputs["Color"]
    link(t, shade(t, iris_color, socket), bsdf(eye_mat).inputs["Base Color"])
    radii = [
        0.002,
        1.9,
        2.57,
        2.68,
        2.8,
        3,
        3.3,
        3.7,
        4,
        4.3,
        4.8,
        5.1,
        5.35,
        5.52,
        5.72,
        5.96,
        6.2,
        6.6,
        7,
        7.5,
        8,
        9,
        10,
        11,
        12,
        12.7,
        13.2,
    ]
    rings = [(0.001, -12.5), (8, -9.9), (12, -5.2), (13.4, -2), (13.46, 0)]
    for r in radii[::-1]:
        z = np.sqrt(13.46**2 - r**2) + max(0, 1 - (r / 6.2) ** 2) ** 2 * 0.60
        rings.append((r, z))
    count = 160
    ball = lathe(col, "Cornea " + name, rings, eye_mat, count, mount)
    ball.rotation_euler[0] = np.pi / 2
    data = ball.data
    iris = data.color_attributes.new(name="Iris", type="FLOAT_COLOR", domain="POINT")
    rng = np.random.default_rng(318 + side)
    fiber = rng.random(count)
    cols = []
    for r, z in rings:
        for j in range(count):
            f = fiber[j] * 0.63 + rng.random() * 0.37
            if z < 0 or r > 5.96:
                rgb = np.array([0.44, 0.38, 0.36]) * (0.94 - 0.41 * min(1.0, abs(r - 6.9) / 5))
            elif r > 5.35:
                rgb = np.array([0.052, 0.044, 0.029]) * (0.45 + 0.8 * f)
            elif r > 2.57:
                rgb = np.array([0.056, 0.033, 0.013]) * (0.3 + f**2 * 3.2)
                rgb *= iris_tint
                if r < 3.8:
                    rgb *= (1.25, 0.99, 0.6)
            else:
                rgb = [0.002, 0.0011, 0.0008]
            cols.append([*rgb, 1.0])
    iris.data.foreach_set("color", np.array(cols, np.float32).ravel())
    for a in takes:
        yaw, down = a.gaze
        R = rotate(Z, yaw - 1.6 * side) @ rotate(X, down)
        transform(mount, [center * side, -128.05, 797.1] - LIP, R, a.frame)


def build(
    takes,
    root,
    *,
    actor=None,
    label="Luca",
    complexion=skin,
    wardrobe=shirting,
    eye_center=30.1,
    iris_tint=(1.0, 1.0, 1.0),
):
    col = group("01   |   " + label)
    if actor is None:
        actor = Portrait(root, takes[0].face, hand_frame())
    head = item(col, "Head pivot")
    nodes = []
    for take in takes:
        transform(head, take.pivot, take.head, take.frame)
        pts = actor.pose(take)
        if not nodes:
            shapes = [
                (label, actor.skin[1], actor.skin[2], complexion(root), 2),
                ("Shirt", actor.fabric[1], actor.fabric[2], wardrobe(root), 1),
                ("Teeth", actor.teeth.faces, actor.teeth.uv, oral(root, True), 1),
                ("Tongue", actor.tongue.faces, actor.tongue.uv, oral(root, False), 1),
            ]
            for vertices, (name, faces, uv, mat, sub) in zip(pts, shapes, strict=True):
                nodes.append(geom(col, name, vertices, faces, mat, uv, sub))
            x, y, z = actor.model.neutral[actor.skin[0]].T
            coords = np.stack([0.5 + x / 176, (z - 665) / 224, x * 0], axis=1)
            weight = (smooth((z - 655) / 27) * smooth((-y - 62) / 43))[:, None]
            coords *= weight
            attr = nodes[0].data.attributes.new("Complexion", "FLOAT_VECTOR", "POINT")
            attr.data.foreach_set("vector", coords.astype(np.float32).ravel())
        for ob, vertices in zip(nodes, pts, strict=True):
            morph(ob, take.frame, vertices)
    wet = surface("Tear meniscus", "ab7768", 0.092, **{"Coat Weight": 0.67, "Coat Roughness": 0.05})
    for side in (-1, 1):
        eye(col, head, side, takes, eye_center, iris_tint)
        rim = np.array([72, 53, 50, 47, 44, 41, 36, 33, 30, 27])
        if side > 0:
            mirror = actor.model.neutral[rim] * [-1, 1, 1]
            rim = np.array(
                [np.linalg.norm(actor.model.neutral[:13380] - p, axis=1).argmin() for p in mirror]
            )
        meniscus = None
        for a in takes:
            line = actor.model.neutral[rim] - LIP + [0, -0.03, 0.14]
            line += sum(actor.channels[k][rim] * v for k, v in a.face.items())
            coords = tube(line, np.array([0.04, 0.18, 0.19, 0.23, 0.23, 0.22, 0.21, 0.18, 0.12, 0.04]))
            if meniscus is None:
                meniscus = geom(col, "Meniscus", coords, links(line), wet, sub=2, parent=head)
            morph(meniscus, a.frame, coords)
    return actor, head
