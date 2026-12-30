"""Image encoding, measured byte limits, and safe batch processing."""

import math
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageOps

FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}


@dataclass(frozen=True)
class EncodedImage:
    data: bytes
    size: tuple[int, int]
    quality: int | None
    format: str


@dataclass(frozen=True)
class ResizeResult:
    source: Path
    output: Path
    original_size: tuple[int, int]
    size: tuple[int, int]
    original_bytes: int
    encoded_bytes: int
    quality: int | None

    @property
    def savings(self) -> float:
        return 1 - self.encoded_bytes / self.original_bytes


def _validate(target_size, target_weight, quality, min_quality):
    if target_size is not None and (len(target_size) != 2 or min(target_size) < 1):
        raise ValueError("Image dimensions must be positive")
    if target_weight is not None and target_weight < 1:
        raise ValueError("Target weight must be positive")
    if not 1 <= min_quality <= quality <= 100:
        raise ValueError("Expected 1 <= min_quality <= quality <= 100")


def _encode(image, format, quality):
    buffer = BytesIO()
    if format == "JPEG":
        image.save(buffer, format, quality=quality, optimize=True)
    elif format == "WEBP":
        image.save(buffer, format, quality=quality, method=4)
    else:
        image.save(buffer, format, optimize=True)
    return buffer.getvalue()


def _prepare(image, format):
    if format == "JPEG":
        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            background = Image.new("RGB", image.size, "white")
            background.paste(rgba, mask=rgba.getchannel("A"))
            return background
        return image.convert("RGB")
    if format == "WEBP":
        return image.convert(
            "RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB"
        )
    if image.mode in {"CMYK", "LAB", "HSV", "F"}:
        return image.convert("RGB")
    return image


def encode_image(
    image: Image.Image,
    *,
    format: str = "JPEG",
    target_size: tuple[int, int] | None = None,
    target_weight: int | None = None,
    quality: int = 92,
    min_quality: int = 35,
    keep_aspect: bool = False,
) -> EncodedImage:
    """Encode a still image; return actual bytes within an optional hard limit.

    Exact dimensions are used by default. With keep_aspect, the target is a
    bounding box. A byte limit may reduce the dimensions further.
    """
    _validate(target_size, target_weight, quality, min_quality)
    format = format.upper()
    if format not in {"JPEG", "PNG", "WEBP"}:
        raise ValueError(f"Unsupported output format: {format}")
    if getattr(image, "is_animated", False):
        raise ValueError("Animated images require a frame-aware encoder")
    reference = _prepare(ImageOps.exif_transpose(image), format)
    dimensions = reference.size
    if target_size is not None:
        if keep_aspect:
            scale = min(target_size[0] / dimensions[0], target_size[1] / dimensions[1])
            dimensions = tuple(max(1, round(value * scale)) for value in dimensions)
        else:
            dimensions = tuple(target_size)

    lossy = format in {"JPEG", "WEBP"}
    while True:
        current = (
            reference
            if dimensions == reference.size
            else reference.resize(dimensions, Image.Resampling.LANCZOS)
        )
        best = _encode(current, format, quality)
        if target_weight is None or len(best) <= target_weight:
            return EncodedImage(best, dimensions, quality if lossy else None, format)

        if lossy and min_quality < quality:
            smallest = _encode(current, format, min_quality)
            if len(smallest) <= target_weight:
                best, best_quality = smallest, min_quality
                low, high = min_quality + 1, quality - 1
                while low <= high:
                    middle = (low + high) // 2
                    data = _encode(current, format, middle)
                    if len(data) <= target_weight:
                        best, best_quality = data, middle
                        low = middle + 1
                    else:
                        high = middle - 1
                return EncodedImage(best, dimensions, best_quality, format)
            best = smallest

        if dimensions == (1, 1):
            raise ValueError(f"Cannot encode a {format} image within {target_weight} bytes")
        scale = min(0.85, max(0.25, 0.93 * math.sqrt(target_weight / len(best))))
        dimensions = tuple(max(1, int(value * scale)) for value in dimensions)


def resize_image(
    image_path,
    output_path,
    target_size=None,
    target_weight=None,
    remove_original=False,
    *,
    quality=92,
    min_quality=35,
    keep_aspect=False,
    overwrite=False,
) -> ResizeResult:
    """Resize a file and atomically publish a successful measured encoding."""
    source, destination = Path(image_path), Path(output_path)
    if source.resolve() == destination.resolve():
        raise ValueError("Source and output must be different files")
    if destination.exists() and not overwrite:
        raise FileExistsError(destination)
    format = FORMATS.get(destination.suffix.lower())
    if format is None:
        raise ValueError(f"Unsupported output extension: {destination.suffix}")

    original_bytes = source.stat().st_size
    with Image.open(source) as image:
        original_size = ImageOps.exif_transpose(image).size
        encoded = encode_image(
            image,
            format=format,
            target_size=target_size,
            target_weight=target_weight,
            quality=quality,
            min_quality=min_quality,
            keep_aspect=keep_aspect,
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, delete=False) as file:
            temporary = Path(file.name)
            file.write(encoded.data)
        if overwrite:
            os.replace(temporary, destination)
        else:
            # Linking is an atomic no-clobber operation on the same filesystem.
            os.link(temporary, destination)
        if remove_original:
            source.unlink()
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return ResizeResult(
        source,
        destination,
        original_size,
        encoded.size,
        original_bytes,
        len(encoded.data),
        encoded.quality,
    )


def explore_directory(
    directory,
    recursive=False,
    target_size=None,
    target_weight=None,
    remove_original=False,
    *,
    output_dir=None,
    workers=1,
    **options,
) -> list[ResizeResult]:
    """Process a stable file snapshot, retaining relative directory structure."""
    root = Path(directory).resolve()
    if not root.is_dir():
        raise NotADirectoryError(root)
    if workers < 1:
        raise ValueError("workers must be positive")
    output_root = Path(output_dir).resolve() if output_dir is not None else None
    if output_root == root:
        raise ValueError("Use the default output location or a different output directory")
    inputs = root.rglob("*") if recursive else root.iterdir()
    files = sorted(
        path
        for path in inputs
        if path.is_file()
        and not path.is_symlink()
        and path.suffix.lower() in FORMATS
        and not path.name.startswith("resized_")
        and not (output_root and output_root.is_relative_to(root) and output_root in path.parents)
    )

    def process(source):
        output = (
            output_root / source.relative_to(root)
            if output_root is not None
            else source.with_name("resized_" + source.name)
        )
        return resize_image(source, output, target_size, target_weight, remove_original, **options)

    if workers == 1:
        return [process(source) for source in files]
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(process, files))
