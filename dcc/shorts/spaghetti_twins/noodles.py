"""Slide over the tines, then shorten by arc length with a damped tip swing."""

from math import sin, cos, pi
from functools import lru_cache
import numpy as np
from motion import LIP
from performer import smooth
from cues import frame_at, tick, soft, FPS, END
from timing import take, HANDFUL


FINISH = [86, 93, 89, 80]
WIDTH = 1.74


@lru_cache(maxsize=2)
def swing_offsets(comic):
    """Small-angle pendulum response to horizontal acceleration of the grip.

    Integrate the entire shot for reproducible random access. A few lengths
    keep adjacent loops from swinging or coming to rest all at once.
    """
    center = HANDFUL if comic else [-14, 0, 0]
    path = np.stack([take(frame, comic).fork(center)[:2] for frame in range(1, END + 1)])
    accel = np.gradient(np.gradient(path, axis=0), axis=0) * FPS**2
    omega = np.sqrt(9810 / np.array([[54], [78], [112], [139]]))
    pos = np.zeros((4, 2))
    speed = np.zeros_like(pos)
    result = []
    for drive in accel:
        for _ in range(4):
            speed -= (drive + omega**2 * pos + 1.12 * omega * speed) / (4 * FPS)
            pos += speed / (4 * FPS)
        result.append(18 * np.tanh(pos / 18))
    return np.stack(result)


def sample(knots, count=76):
    # Round corners before sampling by arc length so the rings in the tube
    # never bunch near the transition from steel to unsupported noodle.
    path = np.array(knots)
    for _ in range(3):
        delta = 0.25 * np.diff(path, axis=0)
        path = np.vstack(
            [path[0], np.stack([path[:-1] + delta, path[1:] - delta], 1).reshape(-1, 3), path[-1]]
        )
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, length[-1], count), length, c) for c in path.T], 1)


def on_fork(a, i):
    # The strands bridge the tines. Their trailing ends hang in front of
    # the fork. Four of the turns are caught by the mouth.
    f = tick(a.frame)
    reach = smooth((f - 30) / 9)
    pressure = smooth((f - 40) / 7)
    slot = [-24, -18, -12, -6][i]
    lag = sin(0.21 * f + 1.86 * i)
    spread = (i - 1.5) * 3.11
    depth = 0.94 + 1.5 * (i % 2)
    gate = soft(f, (30, -12), (37, -9), (43, -6.5), (49, -2.7), (79, -2.55), (94, -1.4))
    b = a.fork([slot, 9, depth])
    c = a.fork([slot, -2, depth + 2.3])
    d = a.fork([slot - 0.6, -12, depth - 1.5])
    e = a.fork([slot + 0.5, -14, -11])
    lip = a.world(LIP + [spread, 4.2, gate])
    mouth = a.world(LIP + [spread, -11, gate - 0.2])
    swing = sin(i * 1.4 + f * 0.193)
    b[0] += 1.4 * swing
    free = b + [1.5 * lag, 5 + lag, -24 - i * 4]
    start = free * (1 - reach) + lip * reach
    first = (b + [lag, 4, -6]) * (1 - reach) + mouth * reach
    # At maximum insertion, compress the top turns against the tines.
    slip = smooth((f - 34) / 5) * (1 - smooth((f - 42) / 8))
    b = b * (1 - slip) + (0.44 * c + 0.56 * first + [0, -4, 0.3]) * slip
    c -= np.array([0, 0, (2.5 + depth) * pressure * (1 - smooth((f - 46) / 7))])
    bow = smooth((f - 49) / 8) * np.array([3.7 * swing, -1.6, -3.0 - i])
    over = [start, first, (first + b) * 0.5 + bow, b, c, d, e]
    # Free length hangs over the plate with a slight torsional curl.
    end = np.array([-8 + spread * 2.6, -140 + i * 8.0, 42])
    end[2] += 7 * cos(i * 2)
    along = np.linspace(0, 1, 10)[:, None]
    drop = e * (1 - along) + end * along
    drop[:, :2] += swing_offsets(False)[a.frame - 1, i] * np.sin(along * pi) * 0.63
    drop[:, 0] += 3.4 * np.sin(along[:, 0] * 9 + i * 3 + f * 0.10) * np.sin(along[:, 0] * pi)
    drop[:, 1] += np.sin(along[:, 0] * 5 + i * 3 - f * 0.08) * 5 * along[:, 0]
    resting = sample(over + list(drop[1:]))
    # Let go as the tines move aside. Interpolate equal arc intervals.
    release = smooth((f - 60 - 1.35 * i) / 10)
    direction = sin(0.31 * (f - 68) - 0.38 * i) * np.exp(-max(0, f - 68) / 14)
    tip = mouth + [11 * direction + spread * 1.6, -42 - 5 * i + 5 * lag, -170]
    taut = sample(
        [
            lip,
            mouth,
            mouth + [0, -14, -9],
            mouth + [spread * 0.29, -21, -32],
            mouth + [12 * direction + spread, -34, -81],
            tip + [lag * 3, -4, 46],
            tip,
        ]
    )
    path = resting * (1 - release) + taut * release
    # Fixed-distance traversal through the lips. Each tip departs at a
    # different time. Preserve full width until only a tiny tail remains.
    stop = FINISH[i]
    feed = smooth((f - 62 - i) / (stop - 62 - i))
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    length = max(0.04, arc[-1] * (1 - feed))
    target = np.linspace(0, length, len(path))
    path = np.stack([np.interp(target, arc, c) for c in path.T], 1)
    return path, smooth(length / 6)


def loop(a, i):
    f = tick(a.frame)
    # Loose U-bends between two neighbouring tines. They slide down to
    # the plate once the fork has tilted, before the final strand clears.
    fall = smooth((f - 61 - i * 1.7) / 12)
    slot = -30 + 4.35 * i + fall * 17
    width = 5 + 1.26 * (i % 2)
    h = 6.2 + 0.83 * (i % 3) - smooth((f - 32) / 6) * (1 - smooth((f - 44) / 9)) * 3.6
    top = a.fork([slot, 0, h])
    depth = [41, 61, 27, 89, 52, 68][i]
    hang = min(depth, max(14, top[2] - 43))
    u = np.linspace(0, 1, 19)
    drift = swing_offsets(False)[a.frame - 1, i % 4]
    bend = sin(0.086 * f + i)
    arch = []
    for t in u:
        coord = a.fork([slot + width * (1 - cos(pi * t)), -14 - 3.7 * (i % 2), -4.2])
        coord += np.array(
            [
                (bend * 2.9 + drift[0] * 0.53) * sin(pi * t) + 3.35 * sin(pi * t * 2),
                (-6 + drift[1] * 0.46) * sin(pi * t),
                -hang * sin(pi * t) ** 0.55,
            ]
        )
        arch.append(coord)
    coords = sample(
        [
            a.fork([slot + 2, 11, -12]),
            a.fork([slot, 11, h - 1]),
            top,
            a.fork([slot, -11, h]),
            *arch,
            a.fork([slot + 2 * width, -13, h - 2]),
            a.fork([slot + 2 * width, 0, h]),
            a.fork([slot + 2 * width, 10, 0]),
            a.fork([slot + 2 * width, 12, -18]),
        ]
    )
    coords[:, 2] -= fall**2 * 118
    coords[:, 0] += fall * 14
    # Land among the settled coils without crossing the porcelain.
    coords[:, 2] = np.maximum(coords[:, 2], 26 + 2 * np.sin(np.arange(len(coords)) * 0.4 + i))
    return coords, 1 - smooth((fall - 0.83) / 0.17)


def forkful(a):
    result = [on_fork(a, i) for i in range(4)] + [loop(a, i) for i in range(6)]
    return np.stack([r[0] for r in result]), WIDTH * np.array([r[1] for r in result])


def animate(col, takes, mat):
    from studio import geom, links, morph, tube

    ob = None
    for a in takes:
        if a.frame >= frame_at(max(FINISH)):
            break
        paths, width = forkful(a)
        # Align the circular sections to the material direction.
        coords = tube(paths, width[:, None], 10)
        if ob is None:
            ob = geom(col, "Silk • four strands and six loose turns", coords, links(paths, 10), mat, sub=1)
        morph(ob, a.frame, coords)
    if ob is not None:
        for f, hidden in [(frame_at(max(FINISH)) - 1, False), (frame_at(max(FINISH)), True)]:
            ob.hide_render = ob.hide_viewport = hidden
            for name in ["hide_render", "hide_viewport"]:
                ob.keyframe_insert(data_path=name, frame=f)
    return ob
