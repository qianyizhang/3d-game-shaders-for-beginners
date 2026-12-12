"""Performance time uses the original 24 Hz cue sheet, sampled in 3D at 48 fps."""

from functools import lru_cache
from math import exp
import numpy as np
from motion import FPS as HZ, ease
from performer import smooth

FPS = 48
END = 6 * FPS
BITES = (38, 68, 108)
CHEWS = (99, 111, 125, 136)
EXTRA = (
    "jawLeft",
    "mouthPressLeft",
    "mouthPressRight",
    "mouthRollLower",
    "mouthRollUpper",
    "mouthLeft",
    "mouthRight",
    "eyeLookUpLeft",
    "eyeLookUpRight",
)


def tick(frame):
    return 1 + (frame - 1) * HZ / FPS


def frame_at(t):
    return 1 + round((t - 1) * FPS / HZ)


HERO = frame_at(60)


@lru_cache(maxsize=100)
def accelerations(points):
    # Natural cubic for continuous velocity and acceleration across blocking poses.
    x, y = np.array(points, dtype=float).T
    dt = np.diff(x)
    diag = 2 * (dt[:-1] + dt[1:])
    off = np.diag(dt[1:-1], 1)
    rhs = 6 * np.diff(np.diff(y) / dt)
    return np.r_[0, np.linalg.solve(np.diag(diag) + off + off.T, rhs), 0]


def arc(t, *points):
    second = accelerations(points)
    i = next((k - 1 for k, (x, _) in enumerate(points) if x > t), len(points) - 2)
    i = max(0, i)
    (x0, y0), (x1, y1) = points[i : i + 2]
    dt = x1 - x0
    b = min(1, max(0, (t - x0) / dt))
    a = 1 - b
    return a * y0 + b * y1 + dt**2 / 6 * ((a**3 - a) * second[i] + (b**3 - b) * second[i + 1])


def soft(t, *points):
    # Monotone controls (lids, lips and contact) must stay inside their limits.
    return sum(w * ease(t + i * 0.78, *points) for i, w in [(-2, 1), (-1, 4), (0, 6), (1, 4), (2, 1)]) / 16


def accent(t, peak, rise, settle):
    """A short anticipation with a separately timed recovery."""
    return exp(-(((t - peak) / (rise if t < peak else settle)) ** 2))


def reach(t):
    return sum(
        a * accent(t, c, w, s)
        for c, (a, w, s) in zip(BITES, [(1, 8.8, 10.7), (0.89, 7.6, 8.3), (1.03, 10.4, 11.4)], strict=True)
    )


def blink(t, center, close, hold, open_time):
    return smooth((t - center + close) / close) * (1 - smooth((t - center - hold) / open_time))
