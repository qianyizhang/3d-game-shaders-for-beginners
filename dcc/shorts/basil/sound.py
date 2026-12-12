"""Original miniature waltz and foley, synthesized at 48 kHz."""

import wave
from math import tau

import numpy as np

RATE = 48000
SECONDS = 8


def clock(length):
    return np.arange(round(RATE * length)) / RATE


def attack(t, dt=0.008):
    return 1 - np.exp(-t / dt)


def tone(note):
    return 440 * 2 ** ((note - 69) / 12)


class Score:
    """Tails and room reflections wrap onto the opening beat."""

    def __init__(self):
        self.rng = np.random.default_rng(421)
        self.bus = np.zeros((RATE * SECONDS, 2))

    def add(self, start, samples, volume, pan=0):
        offset = round(start * RATE)
        fade = min(len(samples) // 2, 1200)
        samples = samples.copy()
        samples[-fade:] *= np.linspace(1, 0, fade)
        stereo = samples[:, None] * np.sqrt([1 - pan, 1 + pan]) * volume
        self.bus[(offset + np.arange(len(samples))) % len(self.bus)] += stereo

    def string(self, start, note, level, length=0.65, pan=0, bass=False):
        t = clock(length)
        hz = tone(note)
        # Two slightly detuned courses and faster decay on high partials.
        a = tau * hz * (t + 0.00015 * attack(t, 0.012))
        signal = np.zeros_like(t)
        for i, gain in enumerate([1, 0.49, 0.18, 0.11, 0.061, 0.03]):
            h = i + 1
            phase = a * h * (1 + 0.00008 * h * h)
            sound = np.sin(phase) if bass else 0.5 * (np.sin(phase) + np.sin(phase * 1.003))
            signal += gain * sound * np.exp(-t * (2.6 + h * 1.5) / length)
        self.add(start, signal * attack(t, 0.004 if bass else 0.0018), level, pan)

    def chime(self, start, hz, level, pan, short=False):
        t = clock(0.42 if short else 1.3)
        ring = np.zeros_like(t)
        for f, g, damp in [(1, 1, 4), (2.74, 0.29, 14), (4.18, 0.12, 22), (1.007, 0.21, 3)]:
            ring += g * np.sin(tau * hz * f * t) * np.exp(-t * damp * (3 if short else 1))
        self.add(start, ring * attack(t, 0.001), level, pan)

    def waltz(self):
        harmony = [
            (36, (55, 60, 64)),
            (43, (55, 59, 64)),
            (45, (52, 57, 60)),
            (40, (55, 60, 64)),
            (38, (53, 57, 60)),
            (43, (53, 59, 62)),
            (36, (52, 55, 60)),
            (43, (53, 57, 59)),
        ]
        for bar, (bass, chord) in enumerate(harmony):
            self.string(bar, bass, 0.185, 0.86, -0.03, True)
            for beat in (1, 2):
                for i, note in enumerate(chord):
                    self.string(
                        bar + beat / 3 + i * 0.011, note, 0.042 if beat == 1 else 0.032, 0.33, -0.36
                    )
                t = clock(0.128)
                brushes = np.diff(self.rng.normal(size=len(t) + 1)) * np.exp(-40 * t) * attack(t, 0.01)
                self.add(bar + beat / 3, brushes, 0.016, 0.42)
        melody = [
            (0, 67),
            (0.32, 64),
            (0.66, 67),
            (0.84, 69),
            (1, 71),
            (1.34, 74),
            (1.5, 76),
            (2, 72),
            (2.34, 69),
            (2.5, 67),
            (2.67, 64),
            (3, 60),
            (3.33, 64),
            (4, 65),
            (4.67, 69),
            (5, 67),
            (5.34, 65),
            (5.67, 62),
            (5.84, 59),
            (6, 60),
            (6.34, 64),
            (6.5, 67),
            (6.67, 72),
            (7, 71),
            (7.34, 69),
            (7.67, 62),
        ]
        for start, note in melody:
            self.string(start, note, 0.089 if start % 1 == 0 else 0.063, 0.64, 0.23)
        for start, note in [(1.67, 79), (1.79, 83), (1.9, 86), (6.57, 76), (6.89, 79)]:
            self.chime(start, tone(note), 0.038, 0.44 if start > 6 else -0.38)

    def sweep(self, start, length, lo, hi, level, pan):
        t = clock(length)
        phase = tau * (lo * t + (hi - lo) * t * t / (2 * length))
        self.add(start, np.sin(phase) * np.sin(np.pi * t / length) ** 1.25, level, pan)

    def foley(self):
        for time in [0.09, 0.39, 0.71, 7.86]:
            self.chime(time, 1350 + time * 13, 0.029, -0.31, True)
            self.chime(time + 0.011, 2212, 0.019, -0.28, True)
        # A rush of air through a changing resonant cavity and little bubbles.
        t = clock(1.44)
        noise = self.rng.normal(size=len(t))
        breath = np.convolve(noise, np.hanning(21) / 9, mode="same")
        resonance = tau * (305 * t + 121 * t * t + 0.86 * np.sin(22 * t) + 0.25 * np.sin(67 * t))
        gate = attack(t, 0.16) * (0.74 + 0.21 * np.sin(29 * t) + 0.05 * np.sin(89 * t))
        self.add(3.01, (breath + 0.14 * np.sin(resonance)) * gate, 0.16, 0.06)
        for time in [3.08, 3.24, 3.38, 3.66, 3.85, 4.07, 4.19, 4.26, 4.34]:
            self.sweep(time, 0.055, 293, 510 + time * 55, 0.036, 0)
        self.sweep(2.76, 0.105, 415, 128, 0.094, -0.1)
        self.sweep(4.43, 0.103, 345, 922, 0.137, 0.12)
        self.sweep(4.48, 0.12, 232, 125, 0.091, 0.06)
        for time in [4.7, 5.09, 5.42]:
            self.sweep(time, 0.085, 228, 121, 0.055, 0.04)
        self.sweep(6.17, 0.175, 305, 595, 0.06, 0.06)
        self.sweep(6.34, 0.084, 710, 423, 0.052, 0.07)
        t = clock(1.22)
        purr = (np.sin(tau * 114 * t) + 0.56 * np.sin(tau * 183 * t)) * (0.6 + 0.4 * np.sin(tau * 24 * t))
        self.add(6.12, purr * np.sin(np.pi * t / 1.22) ** 2, 0.049, 0)

    def write(self, path):
        dry = self.bus
        wet = dry.copy()
        for time, level in [(0.047, 0.084), (0.081, 0.067), (0.137, 0.048), (0.234, 0.023)]:
            wet += np.roll(dry[:, ::-1], round(RATE * time), axis=0) * level
        stereo = np.tanh(wet * 1.9) * 0.87
        with wave.open(str(path), "wb") as out:
            out.setparams((2, 2, RATE, 0, "NONE", "NONE"))
            out.writeframes((stereo * 32767).astype("<i2").tobytes())


def soundtrack(path):
    score = Score()
    score.waltz()
    score.foley()
    score.write(path)
