"""Original close Foley over the verified Al Dente restaurant recording."""

import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.io import wavfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "al_dente"))
from motion import FPS
from sound import RATE, cafe, normalize, band
from timing import END


def foley(recording, comic):
    samples = END * RATE // FPS
    rng = np.random.default_rng(211 + comic)
    mix = cafe(recording)[:samples] * (0.35 if comic else 0.83)

    def event(frame, duration, gain, pan, kind, base=1.0):
        start = round((frame - 1) * RATE / FPS)
        t = np.arange(round(duration * RATE)) / RATE
        env = np.sin(np.pi * t / duration).clip(0, 1) ** 1.4
        r = rng.normal(size=t.shape)
        if kind == "silk":
            wave = normalize(band(r, 195, 1190))
        elif kind == "sip":
            wave = normalize(band(r, 670, 2510)) + 0.43 * normalize(band(r, 260, 652))
            env *= 0.81 + 0.15 * np.sin(2 * np.pi * (8 * t + 3 * t * t)) + 0.15 * np.sin(35 * t)
        elif kind == "tap":
            wave = sum(
                np.sin(2 * np.pi * t * base * ratio) * np.exp(-t * 9 * i) / i
                for i, ratio in enumerate([1, 1.62, 2.91, 4.2], 1)
            )
            wave += 0.19 * normalize(band(r, 2610, 6780)) * np.exp(-t * 145)
            env = (1 - np.exp(-4500 * t)) * np.exp(-t * 3.4)
        elif kind == "pop":
            wave = np.sin(2 * np.pi * base * (t + 11 * t * t)) + 0.43 * normalize(band(r, 553, 3740))
            env = (1 - np.exp(-5400 * t)) * np.exp(-106 * t)
        else:
            wave = np.sin(2 * np.pi * base * (t - 1.12 * t * t)) + 0.32 * np.sin(
                2 * np.pi * base * 2.01 * t
            )
        wave = wave * env * gain
        n = min(len(t), samples - start)
        mix[start : start + n] += wave[:n, None] * np.sqrt([1 - pan, 1 + pan])

    def splash(f, count, duration, level):
        for _ in range(count):
            event(
                f + rng.uniform(0, duration),
                0.073,
                rng.uniform(0.2, 1) * level,
                rng.uniform(-0.17, 0.17),
                "pop",
                rng.uniform(240, 874),
            )

    if comic:
        for i, f in enumerate([40, 73, 105]):
            event(f - 14, 0.46, 0.022, -0.39, "silk")
            event(f - 6, 0.57, 0.046, 0.1, "sip")
            event(f, 0.22, 0.092, 0.07, "slide", 245 + 40 * i)
            splash(f, 23, 9, 0.080)
            event(f + 6, 0.14, 0.055, 0, "silk")
        event(131, 0.67, 0.074, 0.06, "tap", 1620)
    else:
        event(1.7, 0.62, 0.023, -0.34, "silk")
        event(3, 0.62, 0.035, -0.3, "tap", 1512)
        splash(2, 15, 23, 0.038)
        event(22, 0.52, 0.014, -0.18, "silk")
        event(37, 0.08, 0.125, 0, "pop", 459)
        event(42, 0.35, 0.019, -0.15, "tap", 2233)
        event(42, 1.26, 0.024, 0, "sip")
        event(64, 1.20, 0.036, 0.04, "sip")
        splash(41, 55, 48, 0.063)
        event(91, 0.06, 0.16, 0.07, "pop", 397)
        for i, f in enumerate([99, 112, 125, 137]):
            event(f, 0.22, 0.017 * 0.86**i, 0.08, "silk")
            splash(f, 6, 4, 0.059 * 0.85**i)
        event(109, 0.55, 0.056, -0.41, "tap", 1293)
        event(116, 0.45, 0.029, -0.25, "tap", 1790)
        event(122, 0.68, 0.013, -0.16, "silk")
    fade = np.minimum(1, np.arange(samples) / (0.07 * RATE)) * np.minimum(
        1, np.arange(samples)[::-1] / (0.25 * RATE)
    )
    return (np.tanh(2.09 * mix) * fade[:, None] * 32767).astype("<i2")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("recording", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for name, comic in [("forkful", False), ("handful", True)]:
        wavfile.write(a.out / (name + ".wav"), RATE, foley(a.recording, comic))
