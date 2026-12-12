"""Strand grooms. Facial roots interpolate a moving quad on the original mesh."""

import bpy
import numpy as np

from motion import LIP
from performer import smooth, unit
from studio import MM, bsdf, group, item, link, node, palette, surface


def hair_color(name, shades):
    mat = surface(name, "2b170f", 0.48, **{"Specular IOR Level": 0.265, "Sheen Weight": 0.065})
    t = mat.node_tree
    mix = palette(t, node(t, "HairInfo").outputs["Random"], shades)
    link(t, mix, bsdf(mat).inputs["Base Color"])
    return mat


def face_cage(col, actor, takes):
    # Shape keys carry displacements in head space. The guide has no faces,
    # so it cannot cast a shadow or appear in the finished frame.
    guide = bpy.data.meshes.new("Follicles")
    guide.from_pydata(np.zeros_like(actor.model.neutral[:13380]).tolist(), [], [])
    ob = item(col, "Follicle motion", guide)
    ob.hide_render = True
    ob.hide_set(True)
    ob.shape_key_add(name="Bind")
    for name, channel in actor.channels.items():
        key = ob.shape_key_add(name=name, from_mix=False)
        key.data.foreach_set("co", (channel[:13380] * MM).astype(np.float32).ravel())
        for a in takes:
            key.value = a.face[name]
            key.keyframe_insert(data_path="value", frame=a.frame)
    tree = bpy.data.node_groups.new("Attach roots to expression", "GeometryNodeTree")
    tree.interface.new_socket(name="Fibres", in_out="INPUT", socket_type="NodeSocketGeometry")
    tree.interface.new_socket(name="Out", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def add(kind, x, y):
        n = tree.nodes.new(kind)
        n.location = (x, y)
        return n

    offset = None
    src = add("GeometryNodeObjectInfo", -1040, 0)
    src.inputs["Object"].default_value = ob
    position = add("GeometryNodeInputPosition", -960, 280)
    for i in range(4):
        y = 750 - i * 480
        vi = add("GeometryNodeInputNamedAttribute", -730, y + 180)
        vi.data_type = "INT"
        vi.inputs["Name"].default_value = "corner" + str(i)
        weight = add("GeometryNodeInputNamedAttribute", -730, y - 40)
        weight.data_type = "FLOAT"
        weight.inputs["Name"].default_value = "weight" + str(i)
        sample = add("GeometryNodeSampleIndex", -480, y + 180)
        sample.data_type = "FLOAT_VECTOR"
        link(tree, src.outputs["Geometry"], sample.inputs["Geometry"])
        link(tree, position.outputs[0], sample.inputs["Value"])
        link(tree, vi.outputs["Attribute"], sample.inputs["Index"])
        delta = add("ShaderNodeVectorMath", -250, y + 100)
        delta.operation = "SCALE"
        link(tree, sample.outputs["Value"], delta.inputs[0])
        link(tree, weight.outputs["Attribute"], delta.inputs["Scale"])
        if offset is None:
            offset = delta.outputs[0]
        else:
            total = add("ShaderNodeVectorMath", 165 * i, y + 100)
            total.operation = "ADD"
            link(tree, offset, total.inputs[0])
            link(tree, delta.outputs[0], total.inputs[1])
            offset = total.outputs[0]
    adjust = add("GeometryNodeSetPosition", 740, 240)
    link(tree, add("NodeGroupInput", 490, 290).outputs[0], adjust.inputs[0])
    link(tree, offset, adjust.inputs["Offset"])
    link(tree, adjust.outputs[0], add("NodeGroupOutput", 940, 240).inputs[0])
    return tree


def fibres(col, head, name, paths, width, mat, bind=None):
    count, length, _ = paths.shape
    data = bpy.data.hair_curves.new(name)
    data.add_curves([length] * count)
    data.position_data.foreach_set("vector", ((paths - LIP) * MM).astype(np.float32).ravel())
    radii = width[:, None] * np.maximum(0.04, 1 - np.linspace(0, 1, length) ** 2.4)
    data.attributes.new("radius", "FLOAT", "POINT").data.foreach_set(
        "value", (radii * MM).astype(np.float32).ravel()
    )
    data.materials.append(mat)
    ob = item(col, name, data, head)
    if bind:
        tree, ids, w = bind
        for i in range(4):
            attr = data.attributes.new(f"corner{i}", "INT", "CURVE")
            attr.data.foreach_set("value", ids[:, i].astype(np.int32))
            attr = data.attributes.new(f"weight{i}", "FLOAT", "CURVE")
            attr.data.foreach_set("value", w[:, i].astype(np.float32))
        ob.modifiers.new("Follow expression", "NODES").node_group = tree
    return ob


def sample_roots(actor, rng):
    base = actor.model.neutral
    ids = np.asarray(actor.model.faces)
    ids = ids[np.min(base[ids, 2], axis=1) > 646]
    p = base[ids]
    normal = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1]) * 0.5
    area = np.linalg.norm(normal, axis=1)
    n = np.zeros_like(base)
    for i in range(4):
        np.add.at(n, ids[:, i], normal)
    n = unit(n)
    # Approximate the subdivision surface at the corners to avoid grid-shaped
    # bare patches at the temples and the point of the chin.
    q = np.zeros_like(base)
    weight = np.zeros(len(base))
    for i in range(4):
        np.add.at(q, ids[:, i], 2 * p[:, (i + 1) % 4] + 2 * p[:, i - 1] + p[:, (i + 2) % 4])
        np.add.at(weight, ids[:, i], 1)
    weight = weight[:, None]
    limit = (q + base * weight**2) / np.maximum(weight**2 + 5 * weight, 1)
    counts = np.ceil(area * 3.7).astype(int)
    ix = np.repeat(ids, counts, axis=0)
    u, v = rng.random((2, len(ix)))
    w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], axis=1)
    verts = np.einsum("ij,ijk->ik", w, limit[ix])
    norm = unit(np.einsum("ij,ijk->ik", w, n[ix]))
    return verts, norm, ix, w


def build(actor, head, takes):
    col = group("01b  |   Groom")
    rng = np.random.default_rng(1291)
    root, normal, ids, weights = sample_roots(actor, rng)
    tree = face_cage(col, actor, takes)
    x, y, z = root.T
    side = np.sign(x)
    u = np.abs(x)
    hair = hair_color(
        "Chestnut", [(0, "100907"), (0.38, "21130f"), (0.77, "351f14"), (0.96, "553322"), (1, "956445")]
    )
    beard = hair_color(
        "Sable and pepper",
        [
            (0, "150e09"),
            (0.53, "311e15"),
            (0.92, "583321"),
            (0.97, "68432a"),
            (0.985, "a59481"),
            (1, "cdc2ab"),
        ],
    )
    edge = hair_color("Brows", [(0, "100905"), (0.8, "332115"), (1, "623d25")])

    def brush(name, density, mat, flow, size, lift, width, jitter, curl, steps=6, animate=True):
        keep = rng.random(len(x)) < density
        count = keep.sum()
        p = root[keep]
        n = normal[keep]
        f = np.stack([np.broadcast_to(s, x.shape)[keep] for s in flow], axis=1)
        f = unit(f - n * (f * n).sum(axis=1, keepdims=True) + rng.normal(0, jitter, p.shape))
        lateral = unit(np.cross(f, n))
        lengths = np.broadcast_to(size, x.shape)[keep] * rng.uniform(0.7, 1.19, count)
        height = np.broadcast_to(lift, x.shape)[keep] * rng.uniform(0.71, 1.2, count)
        rad = np.broadcast_to(width, x.shape)[keep] * rng.uniform(0.72, 1.15, count)
        phase = (p @ [0.23, 0.14, 0.29])[:, None] + rng.normal(0, 0.44, (count, 1))
        t = np.linspace(0, 1, steps)[None, :]
        wave = np.sin(phase + 5.0 * t)
        turn = curl * t * wave * lengths[:, None]
        arc = height[:, None] * (np.sin(2.33 * t) + 0.2 * t * wave) - 0.54 * (1 - t) ** 3
        path = (
            p[:, None]
            + (t * lengths[:, None])[:, :, None] * f[:, None]
            + arc[:, :, None] * n[:, None]
            + turn[:, :, None] * lateral[:, None]
        )
        if not animate:
            path[:, :, 2] -= 0.22 * lengths[:, None] * t**2
            path += rng.normal(0, 0.09, path.shape)
        bind = (tree, ids[keep], weights[keep]) if animate else None
        fibres(col, head, name, path, rad, mat, bind)

    # A soft hairline, sideburns, short sides and longer locks over the crown.
    front = 857 + 0.0098 * u**2 + 2.1 * np.sin(x * 0.165)
    side_line = np.interp(
        y,
        [-150, -120, -110, -100, -93, -85, -75, -67, -64, -52, -30, -12, 0, 13, 30],
        [888, 877, 832, 819, 815, 784, 763, 766, 807, 827, 827, 791, 758, 739, 721],
    )
    scalp_edge = np.minimum(front, side_line)
    fade = smooth((z - scalp_edge + 4 + 1.7 * np.sin(0.56 * x + y * 0.73)) / 8)
    top = smooth((z - 816) / 56) * smooth((-y + 54) / 110)
    lock = np.sin(x * 0.21 + y * 0.17 - z * 0.03)
    part = np.tanh((x + 36 - 0.05 * (y + 90)) / 6)
    scalp = fade * (z > 715) * (u < 77) * (np.sum(normal * (root - [0, -49, 798]), axis=1) > 0)
    brush("Undercoat", 0.43 * scalp, hair, (0.5 * part, 0.6, -0.7), 4.6, 2.2, 0.125, 0.29, 0.18, 4, False)
    brush(
        "Side part",
        0.88 * scalp,
        hair,
        (part * top * (0.93 + 0.14 * lock), 0.87 + 0.2 * lock, -0.91 + 1.84 * top + 0.13 * lock),
        10 + 32 * top + 2.4 * lock,
        3 + 13 * top + 1.2 * lock,
        0.068 + 0.01 * top,
        0.105,
        0.21,
        10,
        False,
    )
    brush(
        "Flyaways",
        0.016 * scalp,
        hair,
        (part * top, 0.92, -0.68 + 1.43 * top),
        11 + 35 * top,
        5 + 16 * top,
        0.042,
        0.21,
        0.16,
        11,
        False,
    )

    jaw_line = np.interp(
        u, [0, 6, 14, 21, 27, 34, 46, 54, 62, 68], [710, 709, 706, 713, 726, 732, 737, 746, 762, 781]
    )
    limit = np.interp(y, [-161, -137, -112, -87, -67, -61, -49], [735, 743, 754, 783, 781, 751, 691])
    upper = np.minimum(jaw_line, limit)
    outside = (normal[:, 0] * side > 0.09) | (normal[:, 1] < -0.29)
    face = (
        (y < -60)
        & (z > 663)
        & outside
        & (u < 71)
        & ((y < -124) | (u > 33) | (z < 707))
        & (z > 666 + 0.0028 * u**2)
    )
    density = smooth((upper - z + 5) / 12) * smooth((z - 669) / 13) * smooth((-y - 63) / 13) * face
    chin = smooth((-y - 93) / 46) * smooth((746 - z) / 42)
    brush(
        "Trimmed beard",
        density * 0.58,
        beard,
        (side * 0.22, 0.33, -1),
        6.5 + 6.3 * chin,
        2.9 + 3.2 * chin,
        0.061,
        0.23,
        0.19,
    )
    brush(
        "Stubble",
        0.36 * np.maximum(density, 0.31 * smooth((upper - z + 13) / 12) * face),
        hair,
        (side * 0.36, 0.15, -0.84),
        3.4,
        1.7,
        0.071,
        0.29,
        0.24,
        5,
    )
    moustache = (u < 30) & (y < -144) & (normal[:, 1] < -0.3)
    low = np.interp(u, [0, 5, 15, 23, 30], [735, 736, 733, 729, 725])
    high = np.interp(u, [0, 7, 15, 23, 30], [742, 745, 741, 736, 731])
    brush(
        "Moustache",
        0.92 * moustache * smooth((z - low + 1) / 2.6) * smooth((high + 1 - z) / 2.6),
        beard,
        (side * 0.76, -0.36, -0.95 - 0.035 * u),
        9.7,
        3.3,
        0.075,
        0.16,
        0.14,
    )
    brow_line = 812.3 + 0.20 * (u - 14) - 0.013 * (u - 28) ** 2 + side * 0.7
    thick = np.interp(u, [10, 16, 24, 38, 46, 52], [1, 5.0, 4.75, 3.6, 2.6, 0.5])
    eyebrows = (
        (y < -120)
        * smooth((u - 10) / 6)
        * smooth((52 - u) / 5)
        * smooth((thick - abs(z - brow_line) + 2) / 3.4)
    )
    brush(
        "Brows",
        eyebrows * 0.76,
        edge,
        (side, 0.06, 0.58 - 0.031 * (u - 12) - 0.105 * (z - brow_line)),
        7.7,
        1.4,
        0.071,
        0.19,
        0.07,
    )
    rim = np.abs(u - 30)
    lashes = (y < -134) & (rim < 14) & (z < 802.2 - 0.025 * rim**2) & (z > 800.3 - 0.025 * rim**2)
    mask = lashes & (u > 20) & (rng.random(len(x)) < 0.82)
    t = np.linspace(0, 1, 6)[None]
    length = rng.uniform(2.7, 4.8, (mask.sum(), 1))
    angle = side[mask, None] * rng.uniform(0.15, 0.54, (mask.sum(), 1))
    sweep = np.stack([t * length * angle, -t * length, length * (t**2 * 0.46 - 0.41 * t)], axis=-1)
    sweep[:, :, 1] += 0.32
    fibres(
        col,
        head,
        "Upper lashes",
        root[mask, None] + sweep,
        rng.uniform(0.036, 0.052, mask.sum()),
        edge,
        (tree, ids[mask], weights[mask]),
    )
