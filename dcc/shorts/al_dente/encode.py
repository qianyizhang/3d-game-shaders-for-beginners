"""Encode a complete rendered take (including the original stereo mix)."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import tempfile
import wave

from motion import FPS, LAST
from sound import RATE


def inspect(path, *, count=LAST, size=None, fps=FPS):
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_name,codec_type,width,height,pix_fmt,avg_frame_rate,nb_frames,duration,channels,sample_rate",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"]
    if [s["codec_type"] for s in meta] != ["video", "audio"]:
        raise ValueError("Expected one picture and one sound track.")
    video, sound = meta
    if (
        video["codec_name"] != "h264"
        or video["pix_fmt"] != "yuv420p"
        or Fraction(video["avg_frame_rate"]) != fps
        or int(video["nb_frames"]) != count
        or (size is None and video["width"] * 9 != video["height"] * 16)
        or (size is not None and (video["width"], video["height"]) != size)
    ):
        raise ValueError(f"Unexpected picture format: {video}")
    if sound["codec_name"] != "aac" or sound["channels"] != 2 or int(sound["sample_rate"]) != RATE:
        raise ValueError(f"Unexpected soundtrack: {sound}")
    if any(abs(float(stream["duration"]) - count / fps) > 0.002 for stream in meta):
        raise ValueError("Picture and sound do not cover the take.")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-map", "0", "-f", "null", "-"],
        check=True,
    )
    return meta


def check_inputs(frames, mix, count, *, fps=FPS):
    expected = {f"{n:04d}.png" for n in range(1, count + 1)}
    actual = {f.name for f in frames.glob("*.png") if f.is_file()}
    if expected != actual:
        raise ValueError(f"Frame sequence incomplete or mixed. Check {sorted(expected ^ actual)[:4]}")
    with wave.open(str(mix)) as audio:
        if (audio.getnchannels(), audio.getframerate(), audio.getnframes()) != (
            2,
            RATE,
            count * RATE // fps,
        ):
            raise ValueError("The mix must span the full take in 48 kHz stereo.")


def encode(frames, mix, output):
    check_inputs(frames, mix, LAST)
    # Subtle optical falloff and fine monochrome grain after Cycles denoising.
    filters = (
        "vignette=angle=PI/7.6:eval=init,"
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,"
        "format=yuv420p,noise=c0s=2:c0f=t+u"
    )
    inputs = [
        "-framerate",
        str(FPS),
        "-start_number",
        "1",
        "-i",
        str(frames / "%04d.png"),
        "-i",
        str(mix),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        filters,
    ]
    return mux(inputs, output, "Al Dente", "Original 3D animation. Fictional character.", LAST, None)


def mux(inputs, output, title, comment, count, size, *, fps=FPS):
    """Only replace a previous cut after both tracks pass a full decode."""
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        result = Path(folder) / "verified.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-v",
                "error",
                "-xerror",
                *inputs,
                "-c:v",
                "libx264",
                "-profile:v",
                "high",
                "-preset",
                "slow",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-movflags",
                "+faststart",
                "-metadata",
                "title=" + title,
                "-metadata",
                "comment=" + comment,
                str(result),
            ],
            check=True,
        )
        streams = inspect(result, count=count, size=size, fps=fps)
        result.replace(output)
    return streams


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("frames", type=Path)
    p.add_argument("mix", type=Path)
    p.add_argument("film", type=Path)
    args = p.parse_args()
    print(json.dumps(encode(args.frames, args.mix, args.film), indent=2))
