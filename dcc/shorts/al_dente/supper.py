"""The hero prop, plated food, and continuous fork-to-lip handoff."""

from math import pi, sin, cos

import numpy as np

from motion import PLATE
from pasta import strands, RADIUS
from performer import smooth, rotate
from studio import (
    geom,
    group,
    item,
    surface,
    transform,
    morph,
    bsdf,
    node,
    palette,
    link,
    grain,
    bump,
    tube,
    links,
    lathe,
    oval,
)


def fluted(col, parent, name, stations, mat):
    # Polished stamped metal, with a rounded rectangular section.
    q = np.arange(16) * pi / 8
    ys = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** 0.53
    zs = np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.53
    v = [(x, y + r * a, z + h * b) for x, y, z, r, h in stations for a, b in zip(ys, zs, strict=True)]
    faces = [
        (i + j, i + (j + 1) % 16, i + (j + 1) % 16 + 16, i + j + 16)
        for i in range(0, len(v) - 16, 16)
        for j in range(16)
    ]
    faces += [tuple(reversed(range(16))), tuple(range(len(v) - 16, len(v)))]
    return geom(col, name, v, faces, mat, sub=2, parent=parent)


def silverware(col, takes):
    ob = item(col, "Supper fork")
    metal = surface("18/10 • hand polished steel", "ebebed", 0.19, 1.0, **{"Anisotropic": 0.34})
    fluted(
        col,
        ob,
        "Fiddle handle",
        [
            (-192, 0, 7, 0.8, 0.4),
            (-191, 0, 7, 5.0, 1.2),
            (-189, 0, 7, 8.2, 1.7),
            (-181, 0, 7.5, 9.6, 1.8),
            (-164, 0, 8, 8.2, 1.7),
            (-140, 0, 8, 6.1, 1.55),
            (-105, 0, 8.7, 4.6, 1.51),
            (-80, 0, 9.4, 3.05, 1.36),
            (-64, 0, 8.1, 2.35, 1.25),
            (-54, 0, 4.1, 2.8, 1.16),
            (-47, 0, 0.3, 5.1, 0.88),
            (-43, 0, -1.55, 9.2, 0.8),
            (-38, 0, -3.3, 10.0, 0.76),
            (-33, 0, -4.2, 9.8, 0.74),
            (-32, 0, -4.28, 9.72, 0.68),
            (-31.6, 0, -4.4, 9.5, 0.41),
        ],
        metal,
    )
    for i, y in enumerate((-7.9, -2.62, 2.62, 7.9)):
        fluted(
            col,
            ob,
            f"Tine {i + 1}",
            [
                (-35, y * 0.91, -3.92, 2.18, 0.60),
                (-32.6, y * 0.91, -4.21, 2.42, 0.71),
                (-31, y * 0.92, -4.42, 1.58, 0.74),
                (-27, y * 0.93, -4.57, 1.36, 0.74),
                (-18, y * 0.958, -4.18, 1.17, 0.7),
                (-9, y * 0.98, -2.5, 0.94, 0.55),
                (-3, y, -1.04, 0.75, 0.38),
                (-0.5, y, -0.17, 0.47, 0.22),
                (0, y, 0, 0.27, 0.16),
            ],
            metal,
        )
    for a in takes:
        transform(ob, a.tip, a.utensil, a.frame)
    return ob


def wheat():
    mat = surface(
        "Bronze cut • tomato and butter",
        "dd7426",
        0.29,
        **{
            "Subsurface Weight": 0.47,
            "Subsurface Scale": 0.00048,
            "Coat Weight": 0.31,
            "Coat Roughness": 0.215,
        },
    )
    t = mat.node_tree
    pos = node(t, "TexCoord").outputs["Generated"]
    flakes = grain(mat, pos, 14, 6, 0.42)
    tint = palette(t, flakes, [(0.29, "972103"), (0.39, "d3370c"), (0.56, "f39932"), (0.78, "ffca67")])
    link(t, tint, bsdf(mat).inputs["Base Color"])
    bump(mat, grain(mat, pos, 146, 3), 0.052, 0.45)
    return mat


def serving(col, takes, mat):
    seen = {a.frame for a in takes}
    bundle = tail = None
    rng = np.random.default_rng(632)
    crumbs = []
    for frame, wrap, ends, lengths in strands(max(seen)):
        if frame not in seen:
            continue
        if frame <= 90:
            coords = tube(wrap, RADIUS, 10)
            if not bundle:
                bundle = geom(col, "Twirled forkful", coords, links(wrap, 10), mat, sub=1)
            morph(bundle, frame, coords)
            if not crumbs:
                for name, tint, count, size in [
                    ("Pulp", "ac2105", 59, [1.67, 1.41, 1.23]),
                    ("Pecorino flakes", "ffe5aa", 41, [1.18, 0.45, 0.39]),
                    ("Basil flecks", "446517", 17, [1.26, 0.69, 0.34]),
                ]:
                    shade = surface(name, tint, 0.32)
                    chosen = rng.integers(0, len(ends) * wrap.shape[1] * 10, count)
                    origins = np.zeros((count, 3))
                    bits = flecks(
                        col, name, origins, size * rng.uniform(0.67, 1.04, (count, 1)), shade, rng
                    )
                    offsets = np.empty(len(bits.data.vertices) * 3, dtype=np.float32)
                    bits.data.vertices.foreach_get("co", offsets)
                    crumbs.append((bits, chosen, offsets.reshape(count, -1, 3) * 1000))
            for fleck, ix, dv in crumbs:
                centers = coords[ix] * 0.68 + wrap.reshape(-1, 3)[ix // 10] * 0.32
                morph(fleck, frame, (dv + centers[:, None, :]).reshape(-1, 3))
        sizes = RADIUS * smooth(lengths / 3.6)[:, None]
        coords = tube(ends, sizes, 10)
        if not tail:
            tail = geom(col, "Hanging ends", coords, links(ends, 10), mat, sub=2)
        morph(tail, frame, coords)
    exit_frames = [(bundle, 91), (tail, 106)]
    exit_frames.extend((piece, 91) for piece, _, _ in crumbs)
    for ob, frame in exit_frames:
        if ob:
            for f, hidden in [(frame - 1, False), (frame, True)]:
                ob.hide_render = hidden
                ob.keyframe_insert(data_path="hide_render", frame=f)
                ob.hide_viewport = hidden
                ob.keyframe_insert(data_path="hide_viewport", frame=f)


def build(takes, source):
    col = group("02   |   Spaghettoni")
    silverware(col, takes)
    mat = wheat()
    serving(col, takes, mat)
    plate(col, source, mat)


def condiment(name, colors, size, rough, depth, sss=0.0):
    mat = surface(
        name,
        colors[1],
        rough,
        **{
            "Coat Weight": 0.25,
            "Coat Roughness": rough * 0.71,
            "Subsurface Weight": sss,
            "Subsurface Scale": 0.00052,
        },
    )
    t = mat.node_tree
    coord = node(t, "TexCoord").outputs["Object"]
    val = grain(mat, coord, size, 4, 0.43)
    shade = palette(t, val, list(zip([0.3, 0.46, 0.73], colors, strict=True)))
    link(t, shade, bsdf(mat).inputs["Base Color"])
    bump(mat, grain(mat, coord, size * 3, 2, 0.39), depth)
    return mat


def flecks(col, name, centers, size, mat, rng):
    """Batch irregular little ellipsoids into a single mesh."""
    count = len(centers)
    t, a = np.mgrid[0.02 : pi - 0.02 : 6j, 0 : pi * 2 : 10j]
    local = np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)], axis=-1)
    v = local[None] * rng.uniform(0.76, 1.16, (count, 6, 10, 1)) * size[:, None, None]
    angles = rng.uniform(0, 2 * pi, (count, 1, 1))
    co, si = np.cos(angles), np.sin(angles)
    x, y, z = np.moveaxis(v, -1, 0)
    pts = np.stack([co * x - si * y, si * x + co * y, z], axis=-1)
    pts += np.asarray(centers)[:, None, None]
    idx = np.arange(60 * count).reshape(-1, 6, 10)
    cells = np.stack([idx[:, 1:, :-1], idx[:, 1:, 1:], idx[:, :-1, 1:], idx[:, :-1, :-1]], axis=-1)
    return geom(col, name, pts.reshape(-1, 3), cells.reshape(-1, 4).tolist(), mat)


def leaf(col, start, length, turn, rise, mat, rib, bend):
    transverse, along = np.meshgrid(np.linspace(-1, 1, 13), np.linspace(0, 1, 25))
    wave = np.sin(pi * along)
    radius = (0.007 + wave**0.73) * length * (0.31 + 0.065 * np.cos(pi * along))
    x = along * length
    y = transverse * radius + length * 0.055 * np.sin(4 * along)
    ridge = 0.33 * np.cos(along * 11 * pi - 3.4 * np.abs(transverse)) * wave
    z = (
        along * rise
        + (0.131 * length - 2 * np.abs(transverse)) * wave
        + transverse * bend * wave
        + ridge
        + 0.72 * np.cos(7 * transverse) * wave
    )
    rotation = rotate((0, 0, 1), turn)
    v = np.stack([x, y, z], axis=-1).reshape(-1, 3) @ rotation.T + start
    faces = [(k, k + 13, k + 14, k + 1) for k in range(len(v) - 13) if k % 13 != 12]
    ob = geom(col, "Sweet basil", v, faces, mat, sub=1)
    mod = ob.modifiers.new("Cut edge", "SOLIDIFY")
    mod.thickness = 0.00013
    vein = v.reshape(25, 13, 3)[:, 6, :]
    geom(col, "Midrib", tube(vein, np.linspace(0.32, 0.038, 25)), links(vein), rib)


def plate(col, source, mat):
    rng = np.random.default_rng(746)
    bone = condiment("Celadon • speckled ivory", ["c9c8b2", "eae8d8", "eeecdc"], 72, 0.26, 0.069)
    stripe = surface("Glaze • malachite", "174944", 0.19)
    dish = lathe(
        col,
        "Pasta bowl",
        [
            (0.01, 5.6),
            (45, 5.4),
            (48, 5.1),
            (49, 0.3),
            (51, 0.1),
            (54, 0.3),
            (55, 4.9),
            (68, 5.7),
            (77, 7.9),
            (86, 12.5),
            (96, 23),
            (105, 27),
            (123, 29.6),
            (124, 30.5),
            (124.3, 32.1),
            (123.9, 33.3),
            (122, 34),
            (115, 33),
            (106, 31.4),
            (98, 29.4),
            (93, 27),
            (83, 17.6),
            (76, 12.5),
            (66, 11.3),
            (52, 11.2),
            (0.01, 11.2),
        ],
        bone,
        160,
        sub=2,
    )
    transform(dish, PLATE)
    for r, h, w in [(120, 33.69, 1.13), (116.9, 33.26, 0.4)]:
        band = lathe(
            col,
            "Rim • hand dipped",
            [(r + w * cos(a), h + w * 0.25 * sin(a)) for a in np.linspace(0, 2 * pi, 12)],
            stripe,
            160,
        )
        transform(band, PLATE)
    nest = np.load(source / "nest.npy", allow_pickle=False)
    coords = tube(nest, RADIUS, 8)
    geom(col, "Nest • slow dried spaghetti", coords, links(nest, 8), mat, sub=1)
    sauce = condiment("Pomodoro", ["771305", "c42006", "f14c08"], 134, 0.295, 0.54, 0.31)
    oil = condiment("Chilli oil", ["892103", "c34c06", "f58918"], 360, 0.16, 0.08)
    oval(col, "Concentrated tomato", PLATE + [0, 0, 11.7], [78, 73, 2.83], sauce, segments=112)
    red = condiment("Confit tomato", ["450703", "a80f02", "e9320c"], 1800, 0.29, 0.47, 0.42)
    herb = condiment("Basil", ["153d07", "3b6c0a", "85b51e"], 102, 0.42, 0.16, 0.16)
    stem = surface("Leaf vein", "6d971f", 0.46)
    grated = surface("Pecorino", "fff0b9", 0.46, **{"Subsurface Weight": 0.48, "Subsurface Scale": 0.00058})
    pepper = surface("Cracked pepper", "37190c", 0.51)
    for x, y, z, scale in [
        (56, -29, 32, 11),
        (-52, -20, 36, 10),
        (4, 50, 42, 9),
        (18, -48, 35, 8.3),
        (-35, 39, 30, 11.1),
        (64, 18, 24, 7.5),
    ]:
        p = PLATE + [x, y, z]
        tomato = oval(col, "Slow roast", p, [scale, scale * 0.89, scale * 0.82], red, segments=40)
        tomato.rotation_euler = rng.uniform(-0.41, 0.41, 3)
        for vertex in tomato.data.vertices:
            vx, vy, vz = 1000 * vertex.co
            vertex.co *= 1 + 0.032 * sin(5 * vx + 9 * vy + 3 * vz) + 0.021 * sin(24 * (vx - vy))
        tomato.modifiers.new("Blistered skin", "SUBSURF").render_levels = 1
    for p, length, angle, up, bend in [
        ((22, 8, 52.8), 29, 6, 1.6, 1.5),
        ((21, 8, 53.7), 34, 47, 6, -3),
        ((21, 7, 52.4), 22.5, -64, 6.7, 2),
        ((-48, -14, 44), 21, -117, -8, 3),
        ((-45, -18, 42), 22, -52, -1, -1.6),
        ((36, -42, 36), 19, 177, 3, 2),
    ]:
        leaf(col, np.array(p) + PLATE, length, angle, up, herb, stem, bend)

    all_points = nest.reshape(-1, 3)
    ix = rng.choice(len(all_points), 1930, replace=False)
    p = all_points[ix]
    size = rng.uniform(0.38, 1.45, (len(p), 1)) * np.array([2.8, 1.95, 1.65])
    flecks(col, "Crushed tomato", p, size, sauce, rng)
    # Place flakes directly on actual strand samples close to the surface.
    pts = all_points[all_points[:, 2] > 22]
    labels = (
        np.floor((pts[:, 0] - PLATE[0]) * 0.38) * 100 + np.floor((pts[:, 1] - PLATE[1]) * 0.38)
    ).astype(int)
    order = np.argsort(-pts[:, 2])
    top = pts[order[np.unique(labels[order], return_index=True)[1]]]
    for mix, name, number, scale in [
        (grated, "Shavings", 356, [3.2, 0.46, 0.35]),
        (grated, "Grated", 424, [1.2, 0.79, 0.49]),
        (herb, "Chiffonade", 257, [2.8, 0.97, 0.54]),
        (pepper, "Seasoning", 214, [0.62, 0.49, 0.52]),
    ]:
        sample = top[rng.integers(0, len(top), number)]
        flecks(col, name, sample + [0, 0, 1.2], rng.uniform(0.48, 1.26, (len(sample), 1)) * scale, mix, rng)

    a = rng.uniform(0, 2 * pi, 100)
    r = rng.uniform(62, 82, 100)
    dots = PLATE + np.stack([np.cos(a) * r, np.sin(a) * r, 12.75 + np.maximum(0, r - 75) * 0.5], axis=-1)
    flecks(col, "Gold oil", dots, rng.uniform(0.4, 1.6, (len(r), 1)) * [3, 3, 0.7], oil, rng)
