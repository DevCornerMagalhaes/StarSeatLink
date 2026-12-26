"""Where settings live: next to the code from source, in the user's AppData when packed as an exe."""
import os
import shutil
import sys
from pathlib import Path


def settings(name, *, readonly=False):
    if not getattr(sys, 'frozen', False):
        return Path(__file__).with_name(name)
    root = Path(os.environ.get('APPDATA') or Path.home())
    folder = root / 'Star Seat Link'
    if not readonly:
        folder.mkdir(parents=True, exist_ok=True)
    target = folder / name
    previous = root / 'Seat Link' / name
    if not target.exists() and previous.exists():
        if readonly:
            return previous
        shutil.copyfile(previous, target)
    return target
