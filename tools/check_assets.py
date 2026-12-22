"""Keep new public artwork in R2 and derived site files out of the Git index."""

from pathlib import PurePosixPath
import subprocess


def check_index() -> None:
    entries = subprocess.check_output(["git", "ls-files", "-z", "--format=%(objectsize) %(path)"])
    errors = []
    for record in entries.split(b"\0"):
        if not record:
            continue
        size, raw = record.split(b" ", 1)
        path = PurePosixPath(raw.decode())
        # Upstream's original demonstration includes large native art, sounds and maps.
        if path.parts[0] == "demonstration":
            continue
        if int(size) > 1024 * 1024 or path.suffix.lower() in {".blend", ".glb", ".fbx", ".zip"}:
            errors.append(f"{path}: keep large files and DCC payloads outside Git")
        elif path.parts[0] in {"pages", "shader-field-guide"} and path.suffix.lower() in {".png", ".gif", ".bmp"}:
            errors.append(f"{path}: use WebP or JPEG for web images")
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    check_index()
