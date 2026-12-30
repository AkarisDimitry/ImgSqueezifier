"""Compatibility entry point for running the project from a source checkout."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from imgsqueezifier import explore_directory, resize_image
from imgsqueezifier.cli import main

__all__ = ["explore_directory", "resize_image"]

if __name__ == "__main__":
    raise SystemExit(main())
