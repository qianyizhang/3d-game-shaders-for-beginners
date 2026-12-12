"""Export two clean singles and a deliberately lo-fi left half in the comparison."""

from pathlib import Path
import argparse
import json
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "al_dente"))
from encode import check_inputs, mux
from timing import END
from motion import FPS

SIZES = {"forkful": 1080, "handful": 720}
CREDIT = "3D parody based on an uploaded image. Synthetic likeness and Foley. No live action."
GRADE = (
    "vignette=angle=PI/8.0:eval=init,"
    "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,"
    "format=yuv420p,noise=c0s=2:c0f=t+u"
)
RETRO = (
    "scale=352:352:in_range=full:out_range=tv:out_color_matrix=bt709:flags=area,"
    "format=yuv420p,eq=saturation=0.87:contrast=1.07,unsharp=5:5:0.63,"
    "noise=alls=5:allf=t+u,scale=1080:1080:flags=bicubic"
)


def inputs(folder, name):
    frames = folder / (name + "-master")
    mix = folder / (name + ".wav")
    check_inputs(frames, mix, END)
    for frame in frames.glob("*.png"):
        with frame.open("rb") as src:
            header = src.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[16:24] != struct.pack(
            ">II", SIZES[name], SIZES[name]
        ):
            raise ValueError(f"Bad frame size or format: {frame}")
    return ["-framerate", str(FPS), "-start_number", "1", "-i", str(frames / "%04d.png"), "-i", str(mix)]


def export(folder, output, name):
    dest = output / (name + ".mp4")
    if name == "comparison":
        command = inputs(folder, "handful") + inputs(folder, "forkful")
        graph = (
            f"[0:v]{RETRO}[old];[2:v]{GRADE}[new];"
            "[old][new]hstack,drawbox=x=1077:y=0:w=6:h=ih:color=0xfff8e9:t=fill[v];"
            "[1:a]pan=stereo|c0=0.61*c0|c1=0.23*c1[left];"
            "[3:a]pan=stereo|c0=0.61*c0|c1=0.94*c1[right];"
            "[left][right]amix=inputs=2:normalize=0:duration=shortest[a]"
        )
        command += ["-filter_complex", graph, "-map", "[v]", "-map", "[a]"]
        size = (2160, 1080)
        title = "Handful / Forkful"
    else:
        command = inputs(folder, name) + ["-map", "0:v:0", "-map", "1:a:0", "-vf", GRADE]
        size = (SIZES[name],) * 2
        title = name.title()
    output.mkdir(parents=True, exist_ok=True)
    return mux(command, dest, title, CREDIT, END, size)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--only", choices=[*SIZES, "comparison"])
    a = p.parse_args()
    for name in [a.only] if a.only else [*SIZES, "comparison"]:
        print(json.dumps({name: export(a.folder, a.output, name)}, indent=2))
