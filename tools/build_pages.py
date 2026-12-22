"""Assemble only the public scene kits, their browser tools and the Field Guide."""

import argparse
import base64
from functools import partial
import gzip
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/qianyizhang/3d-game-shaders-for-beginners"
KITS = {"puppet-yard", "weather-station", "ferry-landing", "night-market", "glasshouse"}


def webp(source: Path) -> bytes:
    target = BytesIO()
    with Image.open(source) as image:
        image.save(target, format="WEBP", lossless=True, exact=True)
        with Image.open(target) as result:
            if result.convert("RGBA").tobytes() != image.convert("RGBA").tobytes():
                raise ValueError(f"Changed map pixels in {source}")
    return target.getvalue()


def prepare_lab(scratch: Path, site: Path) -> None:
    lab = site / "lab"
    subprocess.run(["npm", "run", "build", "--", "--mode", "pages", "--outDir", str(lab)],
                   cwd=ROOT / "mill-shader-lab", check=True)
    raw = scratch / "shots"
    subprocess.run([sys.executable, "mill-shader-lab/tools/build_scene_gallery.py",
                    "--deliveries", scratch / "deliveries", "--output", raw], cwd=ROOT, check=True)
    scenes = lab / "scenes"
    scenes.mkdir()
    shutil.copyfile(raw / "scenes.json", scenes / "scenes.json")
    for slug in KITS:
        folder = scenes / slug
        folder.mkdir()
        manifest = json.loads((raw / slug / "overview.json").read_text())
        geometry = raw / slug / manifest["geometry"]
        manifest["geometry"] = "geometry.gz.bin"
        (folder / manifest["geometry"]).write_bytes(gzip.compress(geometry.read_bytes(), mtime=0))
        # Keep lookup names stable. Send each map once in the compressed manifest.
        names = {name for maps in [manifest["resources"], *(mesh["textures"] for mesh in manifest["meshes"])]
                 for name in maps.values() if isinstance(name, str)}
        manifest["webp"] = {name: base64.b64encode(webp(raw / slug / name)).decode("ascii")
                            for name in sorted(names)}
        data = json.dumps(manifest, separators=(",", ":")).encode()
        (folder / "overview.json.gz.bin").write_bytes(gzip.compress(data, mtime=0))
    shutil.copyfile(ROOT / "mill-shader-lab/node_modules/three/LICENSE", lab / "three-LICENSE.txt")


def prepare_library(scratch: Path, site: Path) -> None:
    raw = scratch / "catalog"
    subprocess.run([sys.executable, "dcc/gallery.py", "--deliveries", scratch / "deliveries",
                    "--output", raw], cwd=ROOT, check=True)
    library = site / "library"
    (library / "textures").mkdir(parents=True)
    for path in raw.iterdir():
        if path.suffix in {".js", ".css", ".html"} and path.name != "catalog.js" and path.stem not in KITS:
            shutil.copyfile(path, library / path.name)
    # The offline viewer embeds PNGs and links to local authoring paths.
    prefix = "window.DCC_CATALOG="
    catalog = json.loads((raw / "catalog.js").read_text().removeprefix(prefix).rstrip(";\n"))
    for slug, scene in catalog["scenes"].items():
        shared = f"lab/scenes/{slug}/geometry.gz.bin"
        # The two selections are independent. Reuse a URL only for identical bytes.
        release = scratch / "deliveries" / scene["delivery"] / "manifest.json"
        expected = json.loads(release.read_text())["files"]["geometry.bin"]
        geometry = gzip.decompress((site / shared).read_bytes())
        if hashlib.sha256(geometry).hexdigest() == expected:
            scene["geometry"] = "../" + shared
        else:
            shutil.copyfile(raw / scene["geometry"], library / scene["geometry"])
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for entry in catalog["nodes"].values():
        if entry["kind"] == "texture":
            name = entry["file"]
            dest = Path(name).with_suffix(".webp")
            (library / dest).write_bytes(webp(raw / name))
            entry["data"] = entry["file"] = dest.as_posix()
            entry["sha256"] = hashlib.sha256((library / dest).read_bytes()).hexdigest()
        if "source" in entry:
            entry["sourceLink"] = f"{REPO}/blob/{revision}/dcc/{entry['source']}"
    (library / "catalog.js").write_text(prefix + json.dumps(catalog, separators=(",", ":")) + ";\n")


class Handler(SimpleHTTPRequestHandler):
    def log_request(self, code="-", size="-"):
        if int(code) >= 400:
            super().log_request(code, size)


def build(output: Path, from_source: bool) -> None:
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new Pages output directory")
    for selection in ["dcc/deliveries/index.json", "mill-shader-lab/dcc-lock.json"]:
        if set(json.loads((ROOT / selection).read_text())["scenes"]) != KITS:
            raise ValueError(f"Review public scene selection in {selection}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        scratch = Path(tmp)
        public = scratch / "public"
        site = public / "project"
        site.mkdir(parents=True)
        for name in ["index.html", "style.css"]:
            shutil.copyfile(ROOT / "pages" / name, site / name)
        guide = ROOT / "shader-field-guide"
        (site / "guide").mkdir()
        for name in ["demo.html", "GUIDE.md", "README.md", "LICENSE"]:
            shutil.copyfile(guide / name, site / "guide" / ("index.html" if name == "demo.html" else name))
        restore = ["dcc/rebuild_selected.py"] if from_source else ["dcc/recovery.py", "restore"]
        deliveries = scratch / "deliveries"
        subprocess.run([sys.executable, *restore, "--output", deliveries], cwd=ROOT, check=True)
        if json.loads((deliveries / "index.json").read_text()) != json.loads((ROOT / "dcc/deliveries/index.json").read_text()):
            raise ValueError("Recovery selection differs from the reviewed catalog")
        prepare_lab(scratch, site)
        prepare_library(scratch, site)
        with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=public)) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                subprocess.run(["node", "tools/check-pages.mjs", f"http://127.0.0.1:{server.server_port}/project/",
                                site], cwd=ROOT, check=True)
            finally:
                server.shutdown()
        site.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--from-source", action="store_true", help="Rebuild locally instead of reading R2")
    args = parser.parse_args()
    build(args.output.absolute(), args.from_source)
