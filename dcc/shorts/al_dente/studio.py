"""Blender primitives for the short. Geometry enters in mm, renders in metres."""

from math import cos, pi, sin

import bpy
import numpy as np
from mathutils import Matrix, Vector

from motion import FPS, LAST, ease
from performer import unit

MM = 0.001


def color(rgb):
    if isinstance(rgb, str):
        rgb = tuple((int(rgb[i : i + 2], 16) / 255) ** 2.2 for i in [0, 2, 4])
    return (*rgb, 1.0)


def link(tree, source, socket):
    if isinstance(source, bpy.types.NodeSocket):
        tree.links.new(source, socket)
    else:
        socket.default_value = source


def node(tree, kind, **values):
    n = tree.nodes.new("ShaderNode" + kind)
    for key, val in values.items():
        link(tree, val, n.inputs[key])
    n.location = (-280 * (1 + len(tree.nodes) // 4), 280 * (len(tree.nodes) % 4 - 2))
    return n


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def surface(label, tint, rough=0.4, metal=0, **values):
    mat = bpy.data.materials.new(label)
    mat.use_nodes = True
    params = {"Base Color": color(tint), "Roughness": rough, "Metallic": metal, **values}
    for key, v in params.items():
        link(mat.node_tree, v, bsdf(mat).inputs[key])
    mat.diffuse_color = color(tint)
    return mat


def texture(mat, file, data=False):
    im = bpy.data.images.load(str(file), check_existing=True)
    if data:
        im.colorspace_settings.name = "Non-Color"
    n = node(mat.node_tree, "TexImage")
    n.image = im
    return n.outputs["Color"]


def palette(tree, value, stops):
    n = node(tree, "ValToRGB", Fac=value)
    ramp = n.color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (pos, col) in enumerate(stops):
        entry = ramp.elements.new(pos) if i else ramp.elements[0]
        entry.position = pos
        entry.color = color(col)
    return n.outputs["Color"]


def shade(tree, base, tint, amount=1, mode="MULTIPLY"):
    n = node(tree, "MixRGB", Fac=amount)
    n.blend_type = mode
    link(tree, base, n.inputs[1])
    link(tree, tint, n.inputs[2])
    return n.outputs[0]


def grain(mat, coords, scale, detail=3, distortion=0.0, rough=0.6):
    return node(
        mat.node_tree,
        "TexNoise",
        Vector=coords,
        Scale=scale,
        Detail=detail,
        Roughness=rough,
        Distortion=distortion,
    ).outputs["Fac"]


def bump(mat, val, depth, strength=0.4, prior=None):
    t = mat.node_tree
    n = node(t, "Bump", Height=val, Distance=depth * MM, Strength=strength)
    if prior is not None:
        link(t, prior, n.inputs["Normal"])
    link(t, n.outputs[0], bsdf(mat).inputs["Normal"])
    return n.outputs[0]


def group(name):
    result = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(result)
    return result


def item(col, name, data=None, parent=None):
    ob = bpy.data.objects.new(name, data)
    col.objects.link(ob)
    ob.parent = parent
    return ob


def transform(ob, location, rotation=None, frame=None):
    ob.location = np.asarray(location) * MM
    if rotation is not None:
        ob.rotation_mode = "QUATERNION"
        q = Matrix(rotation).to_quaternion()
        if q.dot(ob.rotation_quaternion) < 0:
            q.negate()
        ob.rotation_quaternion = q
    if frame is not None:
        ob.keyframe_insert(data_path="location", frame=frame)
        if rotation is not None:
            ob.keyframe_insert(data_path="rotation_quaternion", frame=frame)
    return ob


def geom(col, name, verts, faces, mat, uv=None, sub=0, parent=None, smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata((np.asarray(verts) * MM).tolist(), [], faces)
    data.update()
    ob = item(col, name, data, parent)
    if mat:
        data.materials.append(mat)
    if smooth:
        data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), dtype=bool))
    if uv is not None:
        layer = data.uv_layers.new(name="UV")
        layer.uv.foreach_set("vector", np.array(uv, dtype=np.float32).ravel())
    if sub:
        mod = ob.modifiers.new("Surface", "SUBSURF")
        mod.levels = 1
        mod.render_levels = sub
    return ob


def morph(ob, frame, coords):
    if ob.data.shape_keys is None:
        key = ob.shape_key_add(name=f"Frame {frame:03d}")
        ob.data.shape_keys.use_relative = False
    else:
        key = ob.shape_key_add(name=f"Frame {frame:03d}", from_mix=False)
    key.interpolation = "KEY_LINEAR"
    key.data.foreach_set("co", (np.asarray(coords) * MM).astype(np.float32).ravel())
    keys = ob.data.shape_keys
    keys.eval_time = key.frame
    keys.keyframe_insert(data_path="eval_time", frame=frame)


def lathe(col, name, rings, mat, count=80, parent=None, sub=0, reverse=False):
    verts = [
        (r * cos(j * 2 * pi / count), r * sin(j * 2 * pi / count), h)
        for r, h in rings
        for j in range(count)
    ]
    faces = []
    for i in range(1, len(rings)):
        for j in range(count):
            a, b = (i - 1) * count + j, (i - 1) * count + (j + 1) % count
            f = [a, b, b + count, a + count]
            faces.append(f[::-1] if reverse else f)
    return geom(col, name, verts, faces, mat, sub=sub, parent=parent)


def oval(col, name, p, radii, mat, parent=None, segments=36):
    rows = np.linspace(-0.5 * pi + 0.0001, 0.5 * pi - 0.0001, segments // 2 + 1)
    ob = lathe(col, name, [(cos(k), sin(k)) for k in rows], mat, segments, parent)
    ob.scale = radii
    return transform(ob, p)


def box(col, name, p, sizes, mat, bevel=0, parent=None):
    v = np.array([(x, y, z) for z in [-1, 1] for y in [-1, 1] for x in [-1, 1]]) * sizes / 2
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (3, 2, 6, 7), (2, 0, 4, 6), (1, 3, 7, 5)]
    ob = geom(col, name, v, f, mat, parent=parent, smooth=False)
    if bevel:
        mod = ob.modifiers.new("Soft edges", "BEVEL")
        mod.width = bevel * MM
        mod.segments = 4
        mod.harden_normals = True
    return transform(ob, p)


def area(col, name, pos, target, width, height, power, tint, diffuse=1):
    info = bpy.data.lights.new(name, "AREA")
    info.energy = power
    info.shape = "RECTANGLE"
    info.size = width * MM
    info.size_y = height * MM
    info.color = tint
    info.diffuse_factor = diffuse
    ob = item(col, name, info)
    ob.rotation_euler = Vector(np.subtract(target, pos)).to_track_quat("-Z", "Y").to_euler()
    return transform(ob, pos)


def camera(col, takes):
    sc = bpy.context.scene
    lens = bpy.data.cameras.new("From the plate")
    lens.dof.use_dof = True
    lens.dof.aperture_blades = 9
    lens.clip_start = 0.025
    lens.clip_end = 30
    lens.sensor_width = 36
    cam = item(col, "Camera • continuous move", lens)
    sc.camera = cam
    for label, frame in [
        ("Twirl", 1),
        ("Lift", 22),
        ("Bite", 71),
        ("Release", 82),
        ("Taste", 108),
        ("Look up", 129),
    ]:
        sc.timeline_markers.new(label, frame=frame)
    for a in takes:
        f = a.frame
        rise = ease(f, (17, 0), (29, 0.13), (41, 0.58), (56, 1))
        t = (f - 39) / (LAST - 39)
        step = ease(f, (39, 0), (74, 1), (103, 0.88), (139, 0.39), (169, 0.46))
        yaw = np.radians(31 - 10 * t)
        aim = np.array(
            [
                ease(
                    f,
                    (1, -16),
                    (24, -31),
                    (35, -51),
                    (44, -34),
                    (55, -13),
                    (74, -5),
                    (101, 6),
                    (141, 65),
                    (168, 64),
                ),
                ease(
                    f,
                    (1, -117),
                    (26, -117),
                    (34, -95),
                    (47, 23),
                    (54, 51),
                    (74, 9),
                    (103, 16),
                    (139, 46),
                    (169, 42),
                ),
                ease(
                    f,
                    (1, 47),
                    (18, 49),
                    (26, 70),
                    (35, 139),
                    (43, 228),
                    (52, 296),
                    (67, 314),
                    (87, 316),
                    (110, 339),
                    (141, 399),
                    (168, 399),
                ),
            ]
        )
        close = np.array([181 - 1.1 * f, -590, ease(f, (1, 215.0), (20, 223.0), (35, 251.0))])
        portrait = aim + (810 - 66 * step) * np.array([sin(yaw), -cos(yaw), 0.046 + 0.025 * t])
        pos = (1 - rise) * close + rise * portrait
        lens.lens = ease(f, (1, 76), (19, 74), (43, 59), (62, 63), (83, 68), (136, 66), (168, 68))
        lens.dof.aperture_fstop = ease(f, (1, 6.3), (28, 6.55), (47, 4.5), (66, 3.4), (106, 2.95))
        eyes = a.world([21, -143, 798])
        face = a.pivot + (eyes - a.pivot) * ease(f, (39, 0.1), (66, 0.06), (93, 0.1), (123, 1))
        rack = ease(f, (36, 0), (45, 0.09), (51, 0.72), (58, 1))
        focus = face * rack + a.fork([-14, 0, 0]) * (1 - rack)
        pos += np.array([1.6 * sin(0.087 * f), 1.3 * sin(0.064 * f + 1.6), 0.79 * cos(0.155 * f)])
        aim = aim + np.array([0.74 * sin(0.14 * f + 1), 0, 0.68 * sin(0.11 * f)])
        look = unit(aim - pos)
        rotation = Vector(look).to_track_quat("-Z", "Y").to_matrix()
        transform(cam, pos, rotation, f)
        lens.dof.focus_distance = float((focus - pos) @ look) * MM
        lens.keyframe_insert(data_path="lens", frame=f)
        lens.keyframe_insert(data_path="dof.focus_distance", frame=f)
        lens.keyframe_insert(data_path="dof.aperture_fstop", frame=f)


def lights():
    col = group("06   |   Lighting")
    area(col, "Window • late lunch", [-610, -145, 720], [0, -15, 310], 472, 816, 15.0, (1, 0.8, 0.61))
    area(col, "Sky • return", [530, -340, 448], [0, 25, 330], 610, 640, 1.95, (0.52, 0.77, 1))
    area(col, "Pendulum • rim", [205, 455, 695], [0, 20, 360], 292, 356, 12.7, (1, 0.49, 0.22))
    area(col, "Strip • silver", [-241, 115, 336], [-25, -126, 25], 178, 76, 0.89, (1, 0.88, 0.68))
    area(col, "Catchlight", [170, -584, 431], [0, 15, 350], 116, 187, 1.56, (1, 0.88, 0.79))
    area(col, "Window pane", [395, -345, 367], [0, 0, 356], 47, 111, 0.53, (0.75, 0.87, 1))
    area(col, "Bar • warm wash", [-470, 870, 560], [0, 1570, 400], 415, 92, 3.9, (1, 0.56, 0.28))
    world = bpy.data.worlds.new("Blue hour")
    world.use_nodes = True
    b = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs["Color"].default_value = (0.29, 0.37, 0.5, 1)
    b.inputs["Strength"].default_value = 0.04
    bpy.context.scene.world = world


def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.frame_start, sc.frame_end, sc.render.fps = 1, LAST, FPS
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_persistent_data = True
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.38
    sc.cycles.samples = 96
    sc.cycles.max_bounces = 6
    sc.cycles.glossy_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.transmission_bounces = 5
    sc.cycles.sample_clamp_indirect = 4
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.022
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    return sc


def tube(points, radius, sides=8):
    """Sweep a circular section along each path with transported normals."""
    pts = np.asarray(points)
    if pts.ndim == 2:
        pts = pts[None]
    tangent = unit(np.gradient(pts, axis=1))
    first = tangent[:, 0]
    x = unit(np.cross(first, np.eye(3)[np.argmin(np.abs(first), axis=1)]))
    frames = [x]
    for forward in tangent[:, 1:].transpose(1, 0, 2):
        x = unit(x - forward * np.sum(x * forward, axis=1, keepdims=True))
        frames.append(x)
    u = np.stack(frames, axis=1)
    v = np.cross(tangent, u)
    phi = 2 * pi * np.arange(sides) / sides
    offset = (
        np.cos(phi)[None, None, :, None] * u[:, :, None, :]
        + np.sin(phi)[None, None, :, None] * v[:, :, None, :]
    )
    r = np.broadcast_to(radius, pts.shape[:-1])
    return (pts[:, :, None, :] + offset * r[:, :, None, None]).reshape(-1, 3)


def links(paths, sides=8, caps=True):
    n, count, _ = np.atleast_3d(paths).shape if np.ndim(paths) == 3 else (1, len(paths), 3)
    f = []
    for i in range(n):
        start = i * count * sides
        if caps:
            f.append(tuple(range(start + sides - 1, start - 1, -1)))
        for k in range(count - 1):
            base = start + k * sides
            for j in range(sides):
                a, b = base + j, base + (j + 1) % sides
                f.append((a, b, b + sides, a + sides))
        if caps:
            f.append(tuple(range(start + (count - 1) * sides, start + count * sides)))
    return f
