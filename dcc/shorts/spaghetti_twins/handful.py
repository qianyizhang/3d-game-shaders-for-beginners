"""Comic second take. A cupped handful unravels, then one curl stays caught."""

from math import pi, sin, cos
import numpy as np
import bpy
from motion import LIP, pulse
from performer import smooth, rotate
from timing import HANDFUL
from cues import BITES, reach, tick
from noodles import sample, swing_offsets
import studio as s


def garden():
    rng = np.random.default_rng(622)
    col = s.group("03   |   A hedge in bright sun")
    wall = bpy.data.objects["Wall"]
    wall.data.materials[0] = s.surface("Boxwood", "33421d")
    # A hedge of curved leaf pairs with small gaps of sky.
    for j, tint in enumerate(["28330e", "425810", "72872a", "b9ac58", "9a9b34", "dcd595"]):
        shades = s.surface(f"Garden {j}", tint, 0.69, **{"Sheen Weight": 0.18})
        if j == 5:
            s.bsdf(shades).inputs["Emission Color"].default_value = s.color("fbffdb")
            s.bsdf(shades).inputs["Emission Strength"].default_value = 1.7
        verts = []
        faces = []
        for _ in range(225 if j < 5 else 19):
            loc = rng.uniform([-550, 520, -126], [550, 984, 767])
            size = rng.uniform(12, 59)
            rotation = rotate([0, 1, 0], rng.uniform(0, 360)) @ rotate([1, 0, 0], rng.normal(0, 33))
            pts = np.array(
                [[-1, 0, 0], [0, -0.19, 0], [0, 0.045, 0.51], [0.84, 0.32, 0.06], [0, 0.05, -0.53]]
            )
            k = len(verts)
            verts.extend((pts * size) @ rotation.T + loc)
            faces.extend(
                [(k, k + 1, k + 2), (k + 2, k + 1, k + 3), (k + 3, k + 1, k + 4), (k + 4, k + 1, k)]
            )
        s.geom(col, "Hedge", verts, faces, shades, sub=1)
    bpy.data.lights["Window"].color = (1, 0.96, 0.90)
    bpy.data.lights["Window"].energy = 17.3
    bpy.data.lights["Bounce"].color = (0.65, 0.78, 1)
    bpy.data.lights["Bounce"].energy = 3.5
    bpy.data.lights["Crown"].energy = 14.0
    bpy.data.lights["Crown"].color = (0.76, 0.87, 1.0)
    bpy.data.lights["Plaster"].energy = 9.7
    bpy.context.scene.camera.data.dof.aperture_fstop = 5.8


def coils():
    rng = np.random.default_rng(104)
    gold = []
    t = np.linspace(0, 1, 76)
    for _ in range(54):
        phase = rng.random(4) * 2 * pi
        angle = phase[0] + 2 * pi * t * rng.uniform(1.32, 2.4)
        turn = rotate([0, 0, 1], rng.uniform(0, 180)) @ rotate([1, 0, 0], rng.uniform(-68, 68))
        radius = 26 + 11 * np.sin(phase[1] + t * 4) + 4 * np.sin(phase[2] + t * 15)
        x = radius * np.sin(angle)
        y = radius * np.cos(angle)
        z = 12 * np.cos(phase[3] + t * 8) + 18 * (t - 0.5)
        pts = np.stack([x, y, z], 1) @ turn.T
        pts += rng.uniform([-9, -7, 0], [9, 7, 12])
        pts[:, 2] = np.maximum(-29, pts[:, 2])
        gold.append(pts)
    return np.stack(gold)


def tug(a, base):
    f = tick(a.frame)
    heft = reach(f - 0.8)
    # Compress the mass on contact and let it rebound out of phase.
    count = sum(smooth((f - c + 1) / 9) for c in BITES)
    local = base * (1 - count * 0.088)
    local = local * np.array([1 + heft * 0.13, 1 - 0.22 * heft, 1 - 0.14 * heft])
    local[:, :, 2] += np.sin(0.22 * f + 0.16 * base[:, :, 0] + base[:, :, 1] * 0.05) * (0.83 + heft)
    local[:, :, 2] -= count * 1.2
    local[:, :, 1] += 1.45 * np.cos(f * 0.17 + 0.06 * base[:, :, 2])
    return a.fork(HANDFUL + local)


def strings(a):
    f = tick(a.frame)
    ball = a.fork(HANDFUL)
    paths = []
    for i in range(10):
        start = ball + [28 * cos(i * 4.0), -15 - 14 * sin(i * 2.0), 13]
        length = 48 + 40 * (0.5 + 0.5 * cos(i * 2.8)) + 7 * sin(i + 0.15 * f)
        swing = swing_offsets(True)[a.frame - 1, i % 4]
        drift = 0.35 * sin(f * 0.17 + i * 1.1) + swing[0] / 22
        end = start + [21 * drift, -16 + 0.68 * swing[1], -length]
        paths.append(
            sample(
                [
                    start,
                    start + [6 * drift, -14, 0],
                    start + [9, -29, -10],
                    0.56 * start + 0.44 * end + [13 * drift, -13, -8],
                    end + [10 * drift, -4, 19],
                    end,
                ],
                38,
            )
        )
    for i in range(6):
        pos = ball + [(i - 2) * 6, 9, 21 + sin(i) * 7]
        bite = max(smooth((f - c + 7) / 6) * (1 - smooth((f - c - 10 - i) / 9)) for c in BITES)
        # The last dangling thread sticks to the lip after the third bite.
        sticky = smooth((f - BITES[-1]) / 7) if i == 2 else 0.0
        hold = max(sticky, bite)
        lip = a.world(LIP + [(i - 2.5) * 3.2, 0, -3.5 - 8 * sum(pulse(f, c, 5.0) for c in BITES)])
        whip = 0.7 * sin(0.21 * f + 1.9 * i)
        top = pos + [13 * whip, -12, 3]
        start = top * (1 - hold) + lip * hold
        dest = pos * (1 - sticky) + sticky * (
            lip + [28 * sin((f - 110) * 0.26) * np.exp(-max(0, f - 113) / 21), -48, -97 + 7 * whip]
        )
        mid = (start + dest) * 0.5 + [17 * whip, -19, -10]
        paths.append(sample([start, start + [0, -14, -2], mid, dest + [8, -13, 16], dest], 38))
    return np.stack(paths)


def build(col, takes):
    garden()
    pasta = s.surface(
        "Late lunch • butter",
        "ffcf56",
        0.34,
        **{"Coat Weight": 0.29, "Subsurface Weight": 0.27, "Subsurface Scale": 0.00048},
    )
    base = coils()
    mass = tails = None
    for a in takes:
        clump = tug(a, base)
        ends = strings(a)
        full = s.tube(clump, 1.96, 7)
        loose = s.tube(ends, 1.62, 8)
        if mass is None:
            mass = s.geom(col, "An unreasonable portion", full, s.links(clump, 7), pasta)
            tails = s.geom(col, "Escapees", loose, s.links(ends), pasta, sub=1)
        s.morph(mass, a.frame, full)
        s.morph(tails, a.frame, loose)
