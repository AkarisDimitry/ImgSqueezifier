"""Command-line interface."""

import argparse

from .core import explore_directory


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Resize images and enforce actual output byte limits."
    )
    parser.add_argument("--dir", required=True, help="Input directory")
    parser.add_argument("--recursive", action="store_true", help="Include nested directories")
    parser.add_argument("--size", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"))
    parser.add_argument("--weight", type=int, help="Maximum encoded bytes per image")
    parser.add_argument("--fit", action="store_true", help="Preserve aspect ratio within --size")
    parser.add_argument("--quality", type=int, default=92)
    parser.add_argument("--min-quality", type=int, default=35)
    parser.add_argument("--output-dir", help="Separate output tree")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--remove", action="store_true", help="Remove source after successful output"
    )
    args = parser.parse_args(argv)
    if not (args.size or args.weight):
        parser.error("Specify --size or --weight")
    try:
        results = explore_directory(
            args.dir,
            args.recursive,
            args.size,
            args.weight,
            args.remove,
            output_dir=args.output_dir,
            workers=args.workers,
            keep_aspect=args.fit,
            quality=args.quality,
            min_quality=args.min_quality,
            overwrite=args.overwrite,
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"imgsqueezifier: {exc}\n")
    for result in results:
        print(
            f"{result.output}: {result.size[0]}x{result.size[1]}, "
            f"{result.encoded_bytes:,} bytes ({result.savings:.1%} saved)"
        )
    print(f"Processed {len(results)} image(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
