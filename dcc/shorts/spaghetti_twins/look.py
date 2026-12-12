"""Natural window light and a cropped fade over a deforming portrait."""

import bpy
import numpy as np
from mathutils import Vector
import groom
import portrait
import studio as s
from performer import smooth, unit
from cast import cast, SKIN, SUIT, EYE_CENTER
import complexion
from timing import camera
from cues import END, FPS


def skin(root):
    mat = s.surface(
        "Umber • complexion",
        "965732",
        0.44,
        **{
            "Subsurface Weight": 0.42,
            "Subsurface Radius": (1, 0.43, 0.24),
            "Subsurface Scale": 0.00128,
            "Specular IOR Level": 0.29,
        },
    )
    t = mat.node_tree
    original = s.texture(mat, root / SKIN)
    uv = s.node(t, "TexCoord").outputs["UV"]
    red, height, tone, oil = portrait.relief(mat)
    freckles = s.grain(mat, uv, 141, 4, 0.1)
    shade = s.palette(
        t, freckles, [(0.23, (0.73, 0.52, 0.42)), (0.58, (1.15, 0.98, 0.84)), (0.81, (1.29, 1.16, 1.1))]
    )
    pigment = s.shade(t, original, shade)
    pigment = s.shade(t, pigment, (1.06, 0.68, 0.59, 1), red)
    s.link(t, complexion.detail(mat, s.shade(t, pigment, tone)), s.bsdf(mat).inputs["Base Color"])
    pores = s.grain(mat, uv, 2090, 3, 0.23)
    scatter = s.palette(t, pores, [(0.21, (0.69,) * 3), (0.69, (1.25,) * 3)])
    s.link(t, s.shade(t, oil, scatter, 0.71), s.bsdf(mat).inputs["Roughness"])
    base = s.bump(mat, height, 1.22, 0.63, s.bump(mat, original, 0.60, 0.52))
    s.bump(mat, pores, 0.145, 0.54, base)
    return mat


def cotton(root, comic):
    mat = s.surface(
        "Washed cotton",
        "9bb6df" if comic else "853431",
        0.84,
        **{"Sheen Weight": 0.12, "Sheen Tint": (0.39, 0.23, 0.21, 1), "Specular IOR Level": 0.11},
    )
    t = mat.node_tree
    uv = s.node(t, "TexCoord").outputs["UV"]
    nap = s.grain(mat, uv, 956, 3)
    dye = s.grain(mat, uv, 193, 4, 0.67)
    tones = ["536992", "6f90be", "809dc7"] if comic else ["512329", "58272c", "632c31"]
    base = s.palette(t, dye, list(zip([0.26, 0.5, 0.78], tones, strict=True)))
    ao = s.texture(mat, root / f"clothes/{SUIT}/{SUIT}_ao.png", True)
    s.link(t, s.shade(t, base, ao, 0.46), s.bsdf(mat).inputs["Base Color"])
    normals = s.node(
        t, "NormalMap", Strength=0.9, Color=s.texture(mat, root / f"clothes/{SUIT}/{SUIT}_normal.png", True)
    )
    s.bump(mat, nap, 0.19, 0.53, normals.outputs[0])
    return mat


def barber(actor, head, takes, comic):
    col = s.group("01b  |  Fade and beard")
    rng = np.random.default_rng(42)
    root, normals, ids, weights = groom.sample_roots(actor, rng)
    tree = groom.face_cage(col, actor, takes)
    x, y, z = root.T
    u = abs(x)
    side = np.sign(x)
    hair = groom.hair_color("Espresso", [(0, "060403"), (0.5, "0c0908"), (0.95, "211912"), (1, "483329")])
    pepper = groom.hair_color(
        "Salt and pepper",
        [
            (0, "060505"),
            (0.65, "191615"),
            (0.90, "2a241f"),
            (0.93, "433d38"),
            (0.97, "9a9384"),
            (1, "ded8c6"),
        ],
    )

    def brush(name, density, flow, length, lift, radius, material=hair, spiral=0.25, bind=True):
        keep = rng.random(len(x)) < density
        p = root[keep]
        n = normals[keep]
        count = len(p)
        f = np.stack([np.broadcast_to(v, x.shape)[keep] for v in flow], axis=1)
        v = unit(f - n * (f * n).sum(axis=1, keepdims=True) + rng.normal(0, 0.21, p.shape))
        w = unit(np.cross(n, v))

        def sample(value):
            return np.broadcast_to(value, x.shape)[keep, None] * rng.uniform(0.73, 1.2, (count, 1))

        phase = rng.uniform(0, 2 * np.pi, (count, 1))
        t = np.linspace(0, 1, 8)[None]
        spin = phase + 8.4 * t
        path = p[:, None] + (sample(length) * t)[:, :, None] * v[:, None]
        path += (-0.5 * (1 - t) ** 3 + sample(lift) * np.sin(2.24 * t) + spiral * np.sin(spin) * t)[
            :, :, None
        ] * n[:, None]
        path += (spiral * np.cos(spin) * t)[:, :, None] * w[:, None]
        links = (tree, ids[keep], weights[keep]) if bind else None
        groom.fibres(col, head, name, path, sample(radius).ravel(), material, links)

    line = 865 + 0.0021 * u**2 + 0.68 * np.sin(x * 0.38) + comic * 7
    temple = np.interp(
        y,
        [-155, -120, -113, -108, -95, -83, -75, -65, -58, -40, -20, 0, 29],
        [895, 872, 846, 823, 821, 794, 789, 801, 827, 829, 804, 775, 734],
    )
    edge = np.minimum(line, temple)
    crown = (
        smooth((z - edge + 2.9) / 5.8)
        * (u < 77)
        * (z > 727)
        * (((root - [0, -47, 796]) * normals).sum(1) > 0)
    )
    top = smooth((z - 804) / 58)
    brush(
        "Fade",
        (0.24 + 0.29 * top) * crown,
        (side * 0.2, 0.68, -1),
        1.7 + top,
        1.35 + top,
        0.125,
        hair,
        0.44,
        False,
    )
    brush(
        "Tight coils",
        (0.07 + 0.62 * top) * crown,
        (side * 0.5, 1, -1 + top),
        2 + top * 2.7,
        1.0 + top * (1.6 + comic * 6),
        0.088,
        hair,
        0.96,
        False,
    )
    # Low density jaw stubble, a silver chin and a denser pencil moustache.
    face = (y < -64) & (z > 664) & (u < 71) & ((normals[:, 1] < -0.31) | (normals[:, 0] * side > 0.22))
    outline = np.interp(
        u,
        [0, 6, 13, 18, 23, 27, 32, 38, 48, 60, 71],
        [715, 712, 704, 709, 722, 727, 727, 721, 729, 746, 771],
    )
    beard = face * smooth((outline - z + 3) / 6) * smooth((z - 664) / 18)
    goatee = smooth((38 - u) / 12) * smooth((-y - 94) / 25)
    brush(
        "Chin",
        beard * (0.032 + 0.12 * goatee),
        (side * 0.19, 0.21, -1),
        1.7 + goatee * 2.6,
        1.22 + goatee * 1.6,
        0.064,
        pepper,
        0.66,
    )
    brush(
        "Stubble",
        face * 0.17 * smooth((outline + 6 - z) / 8),
        (side * 0.2, 0.27, -1),
        2.25,
        1.3,
        0.067,
        hair,
        0.27,
    )
    low = np.interp(u, [0, 6, 16, 23, 30], [737, 737, 734, 730, 725])
    high = np.interp(u, [0, 6, 14, 20, 30], [742, 745, 741, 737, 730])
    moustache = (
        (y < -135)
        * (u < 30)
        * (normals[:, 1] < -0.24)
        * smooth((z - low + 1.9) / 3)
        * smooth((high - z + 1.7) / 3)
    )
    brush("Moustache", 0.35 * moustache, (side * 0.61, -0.39, -1 - 0.02 * u), 4.2, 1.62, 0.066, hair, 0.42)
    mid = 813 + 0.15 * (u - 15) - 0.016 * (u - 28) ** 2 + side * 0.76
    half = np.interp(u, [9, 16, 26, 36, 46, 54], [0, 4.3, 4.2, 3.5, 2.2, 0])
    brows = (
        (y < -119) * smooth((half - abs(z - mid) + 1.7) / 3) * smooth((u - 10) / 6) * smooth((53 - u) / 5)
    )
    brush(
        "Arch",
        brows * 0.245,
        (side, 0, 0.48 - 0.029 * (u - 12) - 0.095 * (z - mid)),
        6.35,
        1.18,
        0.063,
        hair,
        0.21,
    )
    lid = (y < -133) & (u > 18) & (u < 43) & (abs(z - 801.3 + 0.024 * (u - 30) ** 2) < 0.88)
    brush("Upper lashes", lid * 0.76, (side * 0.4, -1, -0.26), 1.9, 2.5, 0.044, hair, 0.09)


def actor(takes, root, comic):
    person = cast(root, takes[0].face, comic)
    person, head = portrait.build(
        takes,
        root,
        actor=person,
        label="The guest",
        complexion=skin,
        wardrobe=lambda folder: cotton(folder, comic),
        eye_center=EYE_CENTER,
        iris_tint=(0.46, 0.34, 0.29),
    )
    complexion.bind(bpy.data.objects["The guest"].data, person, comic)
    for ob in bpy.data.objects:
        if ob.name.startswith("Cornea "):
            iris = ob.data.color_attributes["Iris"]
            colors = np.empty((len(iris.data), 4), np.float32)
            iris.data.foreach_get("color", colors.ravel())
            colors[colors[:, 0] > 0.17, :3] *= np.array([0.73, 0.67, 0.60])
            iris.data.foreach_set("color", colors.ravel())
    barber(person, head, takes, comic)


def set_up(takes, comic):
    sc = s.setup()
    sc.frame_end = END
    sc.render.fps = FPS
    sc.render.resolution_x = sc.render.resolution_y = 1080
    sc.render.motion_blur_shutter = 0.62 if comic else 0.55
    col = s.group("00   |   Portrait lens")
    data = bpy.data.cameras.new("Table for one")
    data.lens = 84.5 if not comic else 69
    data.dof.use_dof = True
    data.dof.aperture_blades = 9
    data.dof.aperture_fstop = 10.5
    data.clip_start = 0.018
    cam = s.item(col, "Camera", data)
    sc.camera = cam
    for a in takes:
        pos, target = camera(a.frame, comic)
        view = unit(target - pos)
        s.transform(cam, pos, Vector(view).to_track_quat("-Z", "Y").to_matrix(), a.frame)
        data.dof.focus_distance = float((a.world([0, -149, 772]) - pos) @ view) * 0.001
        data.keyframe_insert(data_path="dof.focus_distance", frame=a.frame)
    col = s.group("05   |   Lunch")
    s.area(col, "Window", [470, -390, 525], [12, 0, 188], 352, 523, 20.8, (1.0, 0.855, 0.68))
    s.area(col, "Bounce", [-476, -230, 323], [0, 0, 205], 540, 615, 1.55, (1.0, 0.78, 0.59))
    s.area(col, "Pane", [53, -575, 412], [0, -10, 270], 102, 149, 1.36, (1, 0.94, 0.86))
    s.area(col, "Eye • softbox", [118, -510, 291], [0, -54, 228], 68, 77, 0.33, (1.0, 0.98, 0.96))
    s.area(col, "Silver glint", [440, -224, 245], [-25, -70, 190], 34, 240, 1.67, (0.95, 0.98, 1))
    s.area(col, "Crown", [151, 401, 730], [3, 0, 250], 383, 313, 7.1, (1, 0.73, 0.50))
    s.area(col, "Plaster", [-480, 550, 602], [0, 960, 290], 540, 540, 3.1, (1, 0.84, 0.69))
    world = bpy.data.worlds.new("Warm afternoon")
    world.use_nodes = True
    b = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs["Color"].default_value = (0.51, 0.48, 0.41, 1)
    b.inputs["Strength"].default_value = 0.091
    sc.world = world
    wall = s.surface("Warm clay", "776957", 0.88)
    s.box(col, "Wall", [0, 1060, 250], [4800, 32, 2200], wall)
    s.box(col, "Table", [0, 0, -22], [2300, 740, 44], s.surface("Walnut", "56270e"))
    return sc
