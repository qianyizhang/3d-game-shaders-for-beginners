"""Stereo café bed with original modal cutlery, cloth and close Foley."""

import argparse
from hashlib import file_digest
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

from motion import FPS, LAST

RATE = 48000
SAMPLES = RATE * LAST // FPS
ROOM_SHA = "0aeb1fa7a3d9647d3284e97d9880b6375b54db2eda6a517c64e3bb02ac8a51cc"


def band(audio, lo, hi):
    sos = signal.butter(3, [lo, hi], fs=RATE, btype="bandpass", output="sos")
    return signal.sosfilt(sos, audio, axis=0)


def normalize(samples):
    return samples / max(np.sqrt(np.mean(samples**2)), 1e-9)


def cafe(path):
    with path.open("rb") as f:
        if file_digest(f, "sha256").hexdigest() != ROOM_SHA:
            raise ValueError("Unexpected restaurant recording. See the Al Dente source notes.")
    chunk = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ac",
            "2",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "-",
        ]
    )
    stereo = np.frombuffer(chunk, dtype="<f4").reshape(-1, 2)
    track = np.zeros((SAMPLES, 2))
    # Two distant tables. The lower bed tucks the chatter behind the actions.
    for start, gain, high in [(37, 0.028, 4600), (20, 0.017, 2610)]:
        section = stereo[start * RATE : start * RATE + SAMPLES]
        track += normalize(band(section, 135, high)) * gain
    return track


def score(room):
    rng = np.random.default_rng(45)
    close = np.zeros((SAMPLES, 2))

    def place(frame, sound, pan, level):
        i = round((frame - 1) * RATE / FPS)
        n = min(len(sound), SAMPLES - i)
        close[i : i + n] += sound[:n, None] * level * np.sqrt([1 - pan, 1 + pan])

    def timeline(duration):
        return np.arange(round(RATE * duration)) / RATE

    def noise(t, lo, hi):
        return normalize(band(rng.normal(size=len(t)), lo, hi))

    def strike(frame, base, gain, pan, length=0.14):
        t = timeline(0.8)
        metallic = np.zeros_like(t)
        for i, mode in enumerate([1, 1.593, 2.357, 3.422, 4.772]):
            cycles = t * base * mode * rng.uniform(0.995, 1.005)
            metallic += np.sin(2 * np.pi * cycles) * np.exp(-(1 + i * 0.54) * t / length) / (i + 1)
        metallic *= 1 - np.exp(-t * 4000)
        metallic += noise(t, 500, 9680) * np.exp(-t * 340) * 0.38
        place(frame, metallic, pan, gain)

    def rustle(frame, seconds, volume, low, high, pan=0):
        t = timeline(seconds)
        envelope = np.sin(np.pi * t / seconds) ** 1.8
        place(frame, noise(t, low, high) * envelope, pan, volume)

    def wet(frame, volume, pan, pitch=1):
        t = timeline(0.065)
        air = noise(t, 500 * pitch, 4130 * pitch)
        phase = rng.uniform(240, 890) * (t + 19 * t**2) * 2 * np.pi * pitch
        click = (0.5 * np.sin(phase) + 0.42 * air) * np.exp(-116 * t) * (1 - np.exp(-5100 * t))
        place(frame, click, pan, volume)

    strike(3.1, 1327, 0.084, -0.25, 0.064)
    strike(4.53, 2240, 0.034, -0.25, 0.046)
    strike(13.3, 1331, 0.102, -0.17, 0.073)
    strike(13.8, 2487, 0.047, -0.13, 0.038)
    rustle(1.1, 0.74, 0.021, 334, 1270, -0.17)
    rustle(9, 0.29, 0.011, 1760, 3540, -0.12)
    for _ in range(30):
        wet(rng.uniform(2, 34), rng.uniform(0.012, 0.047), -0.17, rng.uniform(0.82, 1.2))
    rustle(29, 0.77, 0.015, 104, 860, -0.38)
    rustle(46, 0.61, 0.009, 440, 2350, -0.24)
    rustle(53, 0.69, 0.014, 440, 1861, 0.13)
    wet(70.75, 0.08, 0.05)
    rustle(71, 0.37, 0.022, 220, 1030, 0.1)
    strike(78.2, 2481, 0.022, 0.03, 0.022)
    wet(80.2, 0.086, 0.08)
    # Fluttering airflow and small saliva clicks while drawing in the last strand.
    t = timeline(1.15)
    flutter = np.sin(2 * np.pi * (9 * t + 4.7 * t**2)) * 0.115 + np.sin(29 * t) * 0.17
    air = noise(t, 560, 2080) + 0.41 * noise(t, 1800, 4020) + 0.44 * noise(t, 195, 485)
    hiss = air * np.sin(np.pi * t / 1.15) ** 1.13 * (0.83 + flutter)
    place(77.5, hiss, 0.03, 0.037)
    for _ in range(36):
        wet(rng.uniform(77.5, 103.5), rng.uniform(0.021, 0.061), 0.08, rng.uniform(0.6, 1.25))
    wet(103.6, 0.139, 0.08, 0.75)
    rustle(92, 0.56, 0.008, 195, 635, -0.32)
    for i, f in enumerate((114, 127, 141, 155)):
        gain = 0.86**i
        rustle(f, 0.18, 0.017 * gain, 144, 463, 0.13)
        for _ in range(7):
            wet(f + rng.uniform(0.7, 3.4), rng.uniform(0.013, 0.052) * gain, 0.16, 0.51)
    strike(124.5, 1291, 0.047, -0.48, 0.044)
    strike(126.7, 3081, 0.024, -0.53, 0.07)
    strike(139.7, 1974, 0.032, 0.74, 0.12)
    rustle(150, 0.66, 0.012, 420, 1690, 0.11)

    bed = cafe(room)
    for channel in (0, 1):
        t = timeline(0.48)
        impulse = rng.normal(size=len(t)) * np.exp(-t * 16)
        impulse[:543] = 0
        impulse *= 0.15 / np.linalg.norm(impulse)
        bed[:, channel] += signal.fftconvolve(close[:, channel], impulse, mode="full")[:SAMPLES]
    mixed = bed + close
    t = np.arange(SAMPLES) / RATE
    fade = np.minimum(1, t / 0.068) * np.minimum(1, (t[-1] - t) / 0.28)
    mixed = np.tanh(mixed * 1.81) * fade[:, None]
    return (mixed * 32767).astype("<i2")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("recording", type=Path)
    args.add_argument("wav", type=Path)
    options = args.parse_args()
    wavfile.write(options.wav, RATE, score(options.recording))
