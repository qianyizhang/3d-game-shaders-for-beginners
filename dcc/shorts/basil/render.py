# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["numpy==2.5.5", "skia-python==144.1"]
# ///
"""Basil's Midnight Spaghetti · original procedural animation and score.

Run from the checkout with uv and FFmpeg (libx264 and AAC).
    uv run dcc/shorts/basil/render.py basil.mp4
    uv run dcc/shorts/basil/render.py poses.png --width 480 --sheet 1.75 2.6 3.8 4.6 6.3 7

Standalone local short. All art and sound originate in this directory.
No lesson assets, external media, fonts or delivery pins are needed.
"""

import argparse
from functools import lru_cache
from math import isfinite
from pathlib import Path

import numpy as np
import skia as sk
from basil import Pose, arm, body, head, paw, tail
from ink import Ink, ease, pulse, radial
from sound import SECONDS, soundtrack
from supper import accents, bundle, dinner, fork, noodles, steam
from trattoria import bread, chianti, cloth, flicker, lanterns, skyline, tomatoes


@lru_cache(maxsize=1)
def terrace(width):
    surface = sk.Surface(width, width * 9 // 16)
    c = surface.getCanvas()
    c.scale(width / 1280, width / 1280)
    d = Ink(c)
    skyline(d)
    lanterns(d)
    # Defocus the distant buildings and the vines.
    blur = sk.Paint()
    sigma = width / 590
    blur.setImageFilter(sk.ImageFilters.Blur(sigma, sigma, sk.TileMode.kClamp))
    background = sk.Surface(width, width * 9 // 16)
    background.getCanvas().drawImage(surface.makeImageSnapshot(), 0, 0, paint=blur)
    return background.makeImageSnapshot()


@lru_cache(maxsize=1)
def paper(width):
    rng = np.random.default_rng(42)
    grain = rng.normal(0, 1, (width * 9 // 16, width))
    rgba = np.empty((*grain.shape, 4), np.uint8)
    rgba[:, :, :3] = np.where(grain[:, :, None] > 0, 255, 0)
    rgba[:, :, 3] = np.minimum(abs(grain) * 6, 25).astype(np.uint8)
    return sk.Image.fromarray(rgba, colorType=sk.ColorType.kRGBA_8888_ColorType)


def scene(d, t):
    p = Pose(t)
    tail(d, t)
    body(d, p)
    cloth(d)
    head(d, p)
    arm(d, p)
    paw(d, 925, 502 - 6 * pulse(t, 1.13, 1.8, 2.44) - 3 * p.chew, -4, False)
    dinner(d)
    steam(d, t)
    noodles(d, p)
    fork(d, p)
    bundle(d, p)
    paw(d, *p.paw, p.rot, True)
    tomatoes(d)
    bread(d)
    chianti(d, t)
    accents(d, p)
    d.box(radial(635, 340, 750, "30102e00", "30102e00", "24082f68"), 0, 0, 1280, 720)


def still(width, t):
    t = t % SECONDS
    surface = sk.Surface(width, width * 9 // 16)
    c = surface.getCanvas()
    c.drawImage(terrace(width), 0, 0)
    d = Ink(c)
    # Hold on the face during the gulp, ease back out for the loop.
    zoom = 1 + 0.029 * (ease(t, 0.8, 3.98) - ease(t, 5.87, 7.85))
    with d.at(0, 0, 0, width / 1280, width / 1280):
        flicker(d, t)
        with d.at(640 * (1 - zoom), 300 * (1 - zoom), 0, zoom, zoom):
            scene(d, t)
    c.drawImage(paper(width), 0, 0)
    return surface.makeImageSnapshot()


def encode(output, width):
    import subprocess
    from tempfile import TemporaryDirectory

    fps = 30
    with TemporaryDirectory(dir=output.parent) as work:
        music = Path(work) / "basil.wav"
        soundtrack(music)
        movie = Path(work) / "basil.mp4"
        command = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{width}x{width * 9 // 16}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-i",
            str(music),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-vf",
            "scale=out_color_matrix=bt709",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for i in range(SECONDS * fps):
                frame = still(width, i / fps)
                encoder.stdin.write(frame.toarray(colorType=sk.ColorType.kRGBA_8888_ColorType).tobytes())
            encoder.stdin.close()
            if encoder.wait() != 0:
                raise RuntimeError(f"ffmpeg failed with status {encoder.returncode}")
        movie.replace(output)


def main():
    parser = argparse.ArgumentParser(description="Render Basil's midnight spaghetti.")
    parser.add_argument("output", type=Path, help="MP4 movie or PNG still")
    parser.add_argument("--width", type=int, default=1920)
    pose = parser.add_mutually_exclusive_group()
    pose.add_argument("--time", type=float, help="Seconds into the short (PNG)")
    pose.add_argument("--sheet", nargs="+", type=float, help="Times to compare (PNG)")
    parser.add_argument("--cols", type=int, default=3)
    args = parser.parse_args()
    if not all(isfinite(t) for t in (args.sheet or [args.time or 0])):
        parser.error("Frame times must be finite")
    if args.width < 32 or args.width % 32:
        parser.error("Width must be a positive multiple of 32 for 16:9 YUV output")
    if args.cols < 1:
        parser.error("Use at least one column")
    if not args.output.parent.is_dir():
        parser.error("The output directory does not exist")
    if args.output.suffix.lower() == ".mp4":
        if args.sheet or args.time is not None:
            parser.error("Use PNG for stills and contact sheets")
        encode(args.output, args.width)
    elif args.output.suffix.lower() == ".png":
        if args.sheet:
            w, h = args.width, args.width * 9 // 16
            surface = sk.Surface(args.cols * w, h * ((len(args.sheet) + args.cols - 1) // args.cols))
            surface.getCanvas().clear(sk.ColorBLACK)
            for i, t in enumerate(args.sheet):
                surface.getCanvas().drawImage(still(w, t), i % args.cols * w, i // args.cols * h)
            img = surface.makeImageSnapshot()
        else:
            img = still(args.width, 1.75 if args.time is None else args.time)
        img.save(str(args.output), sk.kPNG)
    else:
        parser.error("Use .mp4 or .png")


if __name__ == "__main__":
    main()
