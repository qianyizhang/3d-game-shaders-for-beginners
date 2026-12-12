"""Small drawing vocabulary for the Basil short. All coordinates use a 1280 × 720 stage."""

from contextlib import contextmanager
from functools import lru_cache
from math import cos, sin, tau

import skia as sk

INK = "21172c"
CREAM = "fff3cf"
FUR = "26233b"


@lru_cache(maxsize=1024)
def color(hexcode):
    if len(hexcode) == 6:
        return int(hexcode, 16) | 0xFF000000
    return int(hexcode[-2:] + hexcode[:-2], 16)


def linear(a, b, *stops):
    return sk.GradientShader.MakeLinear([a, b], list(map(color, stops)))


def radial(x, y, r, *stops):
    return sk.GradientShader.MakeRadial((x, y), r, list(map(color, stops)))


def paint(fill, width=0):
    p = sk.Paint(AntiAlias=True)
    if isinstance(fill, str):
        p.setColor(color(fill))
    else:
        p.setShader(fill)
    if width:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
        p.setStrokeWidth(width)
    return p


def curve(start, *parts):
    """Line, quadratic or cubic from each group of one, two or three points."""
    path = sk.Path()
    path.moveTo(*start)
    for coords in parts:
        if len(coords) == 2:
            path.lineTo(*coords)
        elif len(coords) == 4:
            path.quadTo(*coords)
        else:
            path.cubicTo(*coords)
    return path


class Ink:
    def __init__(self, canvas):
        self.c = canvas

    @contextmanager
    def at(self, x=0, y=0, angle=0, sx=1, sy=1):
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(angle)
        self.c.scale(sx, sy)
        try:
            yield
        finally:
            self.c.restore()

    @contextmanager
    def clip(self, path):
        self.c.save()
        self.c.clipPath(path, doAntiAlias=True)
        try:
            yield
        finally:
            self.c.restore()

    def path(self, path, fill=None, edge=INK, w=0):
        if fill is not None:
            path.close()
            self.c.drawPath(path, paint(fill))
        if w:
            self.c.drawPath(path, paint(edge, w))
        return path

    def shape(self, fill, start, *parts, edge=INK, w=0):
        return self.path(curve(start, *parts), fill, edge, w)

    def line(self, edge, w, start, *parts):
        return self.path(curve(start, *parts), None, edge, w)

    def oval(self, fill, x, y, rx, ry=None, edge=INK, w=0):
        p = sk.Path()
        ry = rx if ry is None else ry
        p.addOval(sk.Rect.MakeXYWH(x - rx, y - ry, rx * 2, ry * 2))
        return self.path(p, fill, edge, w)

    def box(self, fill, x, y, width, height, r=0, edge=INK, w=0):
        p = sk.Path()
        p.addRoundRect(sk.Rect.MakeXYWH(x, y, width, height), r, r)
        return self.path(p, fill, edge, w)

    def glow(self, x, y, r, tint, alpha):
        self.oval(radial(x, y, r, tint + f"{int(alpha):02x}", tint + "00"), x, y, r)

    def glint(self, x, y, r, angle=0, fill="fff5b9"):
        with self.at(x, y, angle, r, r):
            self.shape(
                fill,
                (0, -1),
                (0.08, -0.21, 0.18, -0.08, 0.72, 0),
                (0.18, 0.06, 0.08, 0.2, 0, 1),
                (-0.07, 0.21, -0.18, 0.06, -0.72, 0),
                (-0.18, -0.08, -0.07, -0.21, 0, -1),
            )


def phase(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def ease(t, a, b):
    u = phase(t, a, b)
    return u * u * (3 - 2 * u)


def keys(t, *poses):
    for (a, v), (b, target) in zip(poses, poses[1:]):
        if t < b:
            return v + (target - v) * ease(t, a, b)
    return poses[-1][1]


def pulse(t, a, b, c):
    return ease(t, a, b) - ease(t, b, c)


def orbit(t):
    return cos(tau * t), sin(tau * t)
