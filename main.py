"""Compatibility entry point for running the project from a source checkout."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from imgsqueezifier import explore_directory, resize_image  # noqa: E402,F401
from imgsqueezifier.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
