"""Stage the pinned CC0 inputs and settle the cooked spaghetti on the plate."""

import argparse
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.spatial import cKDTree

from motion import PLATE, action
from pasta import RADIUS
from performer import sculpt, unit

BASE = "a8bc2d54ff0ac92e78ff71431b1023eda42bf482"
PACKS = {
    "makehuman": (
        "https://codeload.github.com/makehumancommunity/makehuman/zip/" + BASE,
        "1604d6b35925c8b1c0a7a5e8be8d1f01a53ca8dd80e07dea95c1ba84b192e9b5",
    ),
    "system": (
        "https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip",
        "b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107",
    ),
    "faceunits": (
        "https://files.makehumancommunity.org/functional/faceunits01.zip",
        "d113107bd7eb59f3af4df6fc0ec29bfcc593f496d0b336aec14f086a80ce7146",
    ),
}


def stage(folder, dest):
    for label, (url, digest) in PACKS.items():
        path = folder / (label + ".zip")
        if not path.is_file():
            raise FileNotFoundError(f"Download {url} as {path}")
        with path.open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError(f"Unexpected bytes in {path}. Expected the pinned archive from {url}.")
    base = ["3dobjs/base.obj", "rigs/default.mhskel", "rigs/default_weights.mhw"]
    base += [f"targets/{name}.target" for name, _ in sculpt()]
    units = [f"targets/faceunits/{key}.target" for key in action(1).face]
    system = [
        "skins/middleage_caucasian_male/middleage_lightskinned_male_diffuse.png",
        "clothes/male_casualsuit01/male_casualsuit01_diffuse.png",
        "clothes/male_casualsuit01/male_casualsuit01_normal.png",
        "teeth/teeth_base/teeth.png",
        "tongue/tongue01/tongue01_diffuse.png",
    ]
    for model in ("clothes/male_casualsuit01", "tongue/tongue01", "teeth/teeth_base"):
        system += [f"{model}/{Path(model).name}.{ext}" for ext in ("mhclo", "obj")]
    for title, names, prefix in [
        ("makehuman", base, f"makehuman-{BASE}/makehuman/data/"),
        ("system", system, ""),
        ("faceunits", units, ""),
    ]:
        with ZipFile(folder / f"{title}.zip") as archive:
            for name in names:
                file = dest / name
                file.parent.mkdir(exist_ok=True, parents=True)
                file.write_bytes(archive.read(prefix + name))
            if title == "makehuman":
                (dest / "LICENSE.ASSETS.md").write_bytes(
                    archive.read(f"makehuman-{BASE}/LICENSE.ASSETS.md")
                )


def coils(rng, count):
    """Loose nests with a few strands raked across the uppermost layer."""
    curves = []
    along = np.linspace(0, 1, 250)
    for i in range(count):
        heading, a, b, c, d = rng.uniform(0, 2 * np.pi, 5)
        radius = rng.uniform(19, 67)
        if i > count * 0.67:
            radius = rng.uniform(17, 50)
        width = rng.uniform(0.56, 1)
        x0, y0 = (72 - radius) * rng.uniform(0.05, 0.77) * np.array([np.cos(a), np.sin(a)])
        angle = b + along * 250 / (radius * np.sqrt(width))
        r = radius + 7 * np.sin(2.1 * angle + c) + 2.7 * np.cos(4.7 * angle + d)
        x = x0 + r * np.cos(angle)
        y = y0 + r * width * np.sin(angle)
        z = (
            17
            + 45 * (i / count) ** 1.12
            - 16 * (np.hypot(x, y) / 76) ** 2 * (i / count)
            + 4.5 * np.sin(2.8 * angle + a)
            + 1.9 * np.cos(3.7 * angle + d)
        )
        path = np.stack(
            [x * np.cos(heading) - y * np.sin(heading), y * np.cos(heading) + x * np.sin(heading), z],
            axis=-1,
        )
        distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        targets = np.linspace(0, min(234, distance[-1]), 107)
        curves.append(np.stack([np.interp(targets, distance, col) for col in path.T], axis=-1))
    return np.array(curves)


def nest():
    """Project stretch, curvature and separation constraints before meshing."""
    points = coils(np.random.default_rng(41), 151)
    length = np.linalg.norm(np.diff(points, axis=1), axis=-1, keepdims=True)
    v = points.reshape(-1, 3)
    for iteration in range(76):
        if iteration < 61:
            points[:, :, 2] -= 0.16
        points[:, 1:-1] += 0.105 * (points[:, :-2] + points[:, 2:] - 2 * points[:, 1:-1])
        a, b = cKDTree(v).query_pairs(2.85, output_type="ndarray").T
        other = b - a > 2
        a, b = a[other], b[other]
        delta = v[b] - v[a]
        gap = 2.26 * RADIUS - np.linalg.norm(delta, axis=1, keepdims=True)
        nudge = unit(delta) * gap * 0.28
        np.add.at(v, a, -nudge)
        np.add.at(v, b, nudge)
        for _ in range(2):
            delta = np.diff(points, axis=1)
            move = (delta - length * unit(delta)) * 0.38
            points[:, :-1] += move
            points[:, 1:] -= move
        v[:, 2] = np.maximum(
            v[:, 2], 12.5 + (np.maximum(0, np.linalg.norm(v[:, :2], axis=1) - 66) * 0.11) ** 2
        )
    return points + PLATE


def main():
    p = argparse.ArgumentParser()
    p.add_argument("archives", type=Path)
    p.add_argument("destination", type=Path)
    args = p.parse_args()
    stage(args.archives, args.destination)
    np.save(args.destination / "nest.npy", nest(), allow_pickle=False)


if __name__ == "__main__":
    main()
