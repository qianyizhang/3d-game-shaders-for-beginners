"""Recreate the selected gallery payloads from source without changing any pins."""

import argparse
import json
from pathlib import Path
import shutil
import tempfile

from build import make_candidate
from delivery import ReleaseRef, read_release

DCC = Path(__file__).resolve().parent


def rebuild(output: Path, catalog: Path = DCC / "deliveries") -> None:
    if output.exists() or output.is_symlink():
        raise ValueError("Choose a new directory to preserve the existing restore")
    index = (catalog / "index.json").read_bytes()
    data = json.loads(index)
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("scenes"), dict) or not data["scenes"]:
        raise ValueError("Expected a nonempty DCC selection")
    selections = data["scenes"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / "selected"
        staged.mkdir()
        for slug, release in selections.items():
            folder = staged / ReleaseRef(release).id
            folder.mkdir()
            # A shared authoring file can change a candidate ID without changing
            # this scene's bytes. Only the original reviewed manifest is authoritative.
            built = make_candidate(slug, Path(tmp) / "build")
            shutil.copyfile(catalog / release / "manifest.json", folder / "manifest.json")
            shutil.copyfile(built / "payload.zip", folder / "payload.zip")
            manifest, _ = read_release(folder)
            if manifest["scene"] != slug:
                raise ValueError(f"Unexpected scene for {release}")
        (staged / "index.json").write_bytes(index)
        staged.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DCC.parent / ".local/dcc/restored")
    args = parser.parse_args()
    try:
        rebuild(args.output)
    except (OSError, KeyError, ValueError) as error:
        raise SystemExit(f"Rebuild failed: {error}") from error
    print(f"Verified local selections at {args.output}")
