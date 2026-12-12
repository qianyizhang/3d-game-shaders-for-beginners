"""Stage the shared assets, extra morphs, crew neck and skin from the pinned archives."""

from pathlib import Path
from zipfile import ZipFile
import argparse
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "al_dente"))
from prep import BASE, stage, nest
from cast import features, SKIN, SUIT
from cues import EXTRA


def prepare(archives, out):
    stage(archives, out)
    with ZipFile(archives / "faceunits.zip") as archive:
        for expression in EXTRA:
            name = f"targets/faceunits/{expression}.target"
            (out / name).write_bytes(archive.read(name))
    with ZipFile(archives / "makehuman.zip") as archive:
        for target, _ in features():
            name = f"targets/{target}.target"
            (out / name).parent.mkdir(exist_ok=True, parents=True)
            (out / name).write_bytes(archive.read(f"makehuman-{BASE}/makehuman/data/" + name))
    with ZipFile(archives / "system.zip") as archive:
        for name in [SKIN] + [
            f"clothes/{SUIT}/{SUIT}" + ext for ext in (".mhclo", ".obj", "_normal.png", "_ao.png")
        ]:
            (out / name).parent.mkdir(exist_ok=True, parents=True)
            (out / name).write_bytes(archive.read(name))
    np.save(out / "nest.npy", nest(), allow_pickle=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archives", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    prepare(args.archives, args.out)
