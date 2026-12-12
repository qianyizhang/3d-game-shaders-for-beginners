"""Wound spaghetti and inextensible hanging ends, simulated on a fixed clock."""

from math import pi

import numpy as np

from motion import PLATE, action, ease
from performer import smooth, unit

RADIUS = 1.27
LENGTH = np.array([105.0, 82.0, 46.0, 20.0])
DONE = np.array([105, 99, 91, 86])


def envelope(points):
    x, y = (points[..., :2] - PLATE[:2]).T
    r = np.hypot(x, y)
    return 13.6 + 42 * np.sqrt(np.clip(1 - (r / 75) ** 1.7, 0, 1)) + 1.8 * np.sin(0.15 * x + 0.08 * y)


def wound():
    # Alternating outer and inner turns. The finish angle points each exit
    # down the front of the fork as gravity takes over.
    u = np.linspace(0, 1, 98)
    turns = np.array([2.65, 2.2, 2.34, 2.87])[:, None]
    phase = np.array([3.65, 3.1, 4.41, 3.38])[:, None]
    a = phase + (u - 1) * turns * 2 * pi
    strand = np.arange(4)[:, None]
    radius = (
        np.array([13.7, 10.15, 15.0, 11.0])[:, None]
        + 1.36 * np.sin(1.7 * a + strand)
        + 0.4 * np.cos(3.34 * a)
    )
    x = -np.array([3.9, 1.5, 7.2, 5.2])[:, None] - np.array([21, 19, 13, 22])[:, None] * u
    x += 1.93 * np.sin(1.32 * a + strand) + np.sin(0.52 * a + strand * 2) * 2.1
    x[2] += 11 * np.sin(u * pi) * np.cos(u * pi * 1.46)
    x[0] -= 3.6 * np.sin(u * 6.5) + 1.25 * np.sin(u * 26)
    # The fork is flat. The inner turns grip it and outer ones slump.
    y = (0.65 * radius + 4) * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.87
    z = (radius - 5.1) * np.sin(a) - 3.5 + np.cos(0.6 * a) * 1.65
    z[2] -= 4.5 * np.exp(-(((u - 0.58) / 0.14) ** 2))
    x[-1] += 3.2 * np.sin(a[-1] + 0.8)
    for i in range(4):
        x[i] += (2.8 - i) * np.sin(a[i] + 1.7 * i)
    core = []
    for j, thick in enumerate([3.25, 4.5, 7.3]):
        angle = u * (2.75 + 0.52 * j) * 2 * pi + 0.55 * j
        xx = -5 - u * 18.3 + 3.7 * np.sin(angle + j) + 1.4 * np.cos(angle * 2.4)
        yy = (9.3 + 1.15 * j) * np.cos(angle)
        zz = -3.5 + thick * np.sin(angle) - 1.5 * np.sin(angle * 1.67 + j)
        core.append(np.stack([xx, yy, zz], axis=-1))
    return np.concatenate([np.stack([x, y, z], axis=-1), core])


WRAP = wound()


def packet(a):
    """Let the lips hold the bundle while the tines reverse."""
    f = a.frame
    release = smooth((f - 70.0) / 8)
    initial = a.fork(WRAP.reshape(-1, 3)).reshape(WRAP.shape)
    if release == 0:
        return initial
    into = ease(f, (70, -1), (75, 6), (80, 16), (86, 28), (94, 43))
    squeeze = ease(f, (70, 0.94), (75, 0.82), (80, 0.55), (87, 0.34))
    x, y, z = np.moveaxis(WRAP, -1, 0)
    inside = np.stack(
        [
            -0.75 * y + 0.16 * (x + 15),
            0.9 * (x + 15) + into,
            (z + 2.5) * squeeze - 10 + 1.9 * smooth((f - 74) / 7),
        ],
        axis=2,
    )
    held = a.pivot + inside @ a.head.T
    return initial * (1 - release) + held * release


def anchor(a, bundle):
    release = smooth((a.frame - 72) / 7.5)
    gap = ease(a.frame, (71, -14), (78, -9.5), (85, -4.3), (95, -2.8), (105, -1.5))
    spread = ease(a.frame, (72, 1), (81, 0.7), (97, 0.41))
    contact = (
        a.pivot
        + np.stack(
            [
                spread * np.array([5.2, -0.8, -6.1, 8.9]),
                np.full(4, ease(a.frame, (72, 0), (80, 6.0), (86, 1.5), (104, 0.9))),
                np.full(4, gap),
            ],
            axis=-1,
        )
        @ a.head.T
    )
    return (1 - release) * bundle[:4, -1] + release * contact


def strands(last):
    """Damped follow-the-leader solve at 96 Hz with table and lip contacts."""
    count = 21
    u = np.linspace(0, 1, count)[None, :, None]
    dirs = np.array([[-1, 0, 0], [0.5, -0.86, 0], [0.27, 0.96, 0], [-0.72, 0.69, 0]])
    a = action(1)
    points = anchor(a, packet(a))[:, None] + u * LENGTH[:, None, None] * dirs[:, None]
    speed = np.zeros_like(points)
    previous = LENGTH.copy()
    dt = 1 / 96
    for tick in range(-30, 4 * min(last, 106) + 1):
        f = max(1, tick / 4)
        a = action(f)
        bundle = packet(a)
        ends = anchor(a, bundle)
        # Stagger the last few centimeters. Each free end follows the one in
        # front along the same curve as it is pulled through the lips.
        feed = smooth((f - 74) / (DONE - 74))
        lengths = np.maximum(LENGTH * (1 - feed), 0.01)
        old = points.copy()
        advect = ((previous - lengths) / np.maximum(previous, 1))[:, None, None]
        points[:, 1:] += (points[:, :-1] - points[:, 1:]) * np.minimum(1.0, advect * u[:, 1:] * (count - 1))
        speed[:, :, 2] -= 9810 * dt**2
        points += speed * (0.96 - 0.48 * feed[:, None, None])
        points[:, 1:-1] += 0.24 * (points[:, :-2] + points[:, 2:] - 2 * points[:, 1:-1])
        points[:, 0] = ends
        step = lengths[:, None] / (count - 1)
        for j in range(1, count):
            before = points[:, j - 1]
            tangent = points[:, j] - before
            # A little bend remains from the original coil.
            tangent[:, 0] += 0.09 * np.sin(0.48 * j + 1.97 * np.arange(4)) * (1 - feed)
            tangent[:, 1] += 0.07 * np.cos(0.45 * j + np.arange(4)) * (1 - feed)
            if f < 44:
                ground = envelope(points[:, j]) + RADIUS
                low = points[:, j, 2] < ground
                tangent[low, 2] = np.clip((ground - before[:, 2])[low], -1.5, 1.5)
                tangent[low] += dirs[low] * 0.22
                # The ends resting on the pile leave in different directions.
                tangent[low, 0] += 0.31 * np.sin(0.6 * j + np.arange(4)[low])
            if 66 < f:
                local = (points[:, j] - a.pivot) @ a.head
                near = smooth((f - 66) / 9) * smooth((21 - abs(local[:, 0])) / 9)
                around = -11.5 - np.clip((-local[:, 2] - 9) * 0.38, 0, 12)
                force = near * np.maximum(0, local[:, 1] - around) * 0.68
                tangent -= force[:, None] * a.head[:, 1]
            points[:, j] = before + step * unit(tangent + [0, 0, -0.0001])
        speed = (points - old) * 0.92
        speed[:, 1:] -= 0.23 * (speed[:, 1:] - speed[:, :-1])
        previous = lengths
        if tick >= 4 and tick % 4 == 0:
            yield tick // 4, bundle, points.copy(), lengths
