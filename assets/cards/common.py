"""Saves a picture under a name that changes with its content, and points the README at it."""
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).parent


def store(name, data, ext="png"):
    new = f"{name}-{hashlib.sha256(data).hexdigest()[:8]}.{ext}"
    pattern = re.compile(re.escape(name) + r"(-[0-9a-f]{8})?\." + ext)
    readme = HERE.parent.parent / "README.md"
    text, count = re.subn(r"(?<=assets/cards/)" + pattern.pattern, new, readme.read_text())
    if not count:
        raise SystemExit(f"README.md does not use assets/cards/{name}.{ext} yet, add it first")
    for old in HERE.glob(f"{name}*.{ext}"):
        if pattern.fullmatch(old.name):
            old.unlink()
    (HERE / new).write_bytes(data)
    readme.write_text(text)
