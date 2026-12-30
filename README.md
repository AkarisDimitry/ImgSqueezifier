# ImgSqueezifier

A batch image optimizer for Python and native C++. Resize JPEG, PNG and WebP files and enforce a maximum **actual encoded file size**. The Python API supports parallel batch processing, aspect-preserving dimensions, and measured compression statistics.

[Documentation](https://akarisdimitry.github.io/ImgSqueezifier/) · [Gallery](https://akarisdimitry.github.io/ImgSqueezifier/gallery.html)

![Measured compression across different byte budgets](examples/results/compression.gif)

## Installation

```bash
pip install git+https://github.com/AkarisDimitry/ImgSqueezifier.git
imgsqueezifier --dir my_images --recursive --size 800 600 --fit --weight 40000 --workers 4
```

From a source checkout, `pip install -e .` or run `python main.py`.

## Python API

```python
from imgsqueezifier import resize_image, explore_directory

result = resize_image("photo.png", "photo.jpg", target_size=(800, 600),
                      target_weight=40000, keep_aspect=True)
print(result.size, result.encoded_bytes, result.savings)

results = explore_directory("images", recursive=True, target_weight=50000,
                            output_dir="optimized", workers=4)
```

For in-memory use, `encode_image(PIL.Image, format="JPEG", target_weight=40000)` returns encoded bytes, dimensions, quality and format.

| Option | Behavior |
| --- | --- |
| `--size W H` | Exact dimensions; with `--fit`, preserve aspect ratio within the bounding box |
| `--weight BYTES` | Hard maximum encoded bytes, possibly reducing quality and dimensions |
| `--quality`, `--min-quality` | Initial and minimum JPEG/WebP quality |
| `--recursive` | Snapshot nested image paths before processing |
| `--output-dir` | Separate output hierarchy; default adds `resized_` prefixes |
| `--workers` | Number of parallel Python workers |
| `--overwrite`, `--remove` | Explicitly replace existing outputs or remove originals after successful writes |

JPEG and WebP use a measured quality search before reducing dimensions. PNG uses lossless compression and reduces dimensions if necessary. Each result is encoded from the original prepared image to avoid cumulative resizing. Impossible budgets fail without removing the input. PNG alpha is preserved and JPEG transparency is composited on white by the Python backend. The Python backend applies EXIF orientation; animated files are rejected.

## Native C++ API and CLI

Install CMake 3.18+ and OpenCV 4 development headers.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
build/imgsqueezifier-cpp --dir my_images --size 800 600 --fit --weight 40000
ctest --test-dir build --output-on-failure
```

The library target `imgsqueezifier_native` exports `imgsqueezifier::Options`, `Result` and `resize_image` in `native/include/imgsqueezifier.hpp`. The native backend uses OpenCV's decoded pixel orientation and encoders. The Python CLI additionally supports parallel workers and EXIF-aware processing.

Both backends protect existing destinations by default through exclusive file publication on hard-link-capable filesystems. Explicit overwrite is available. Metadata is not retained by default. A lower byte budget can reduce output resolution.

## Verification and gallery

```bash
pip install -e ".[dev,docs,examples]"
pytest
ruff check src tests examples main.py
python examples/render_gallery.py
sphinx-build -W -b html docs/source docs/_build/html
```

The gallery uses a synthetic pastel image and 60 measured JPEG encodings. The animation displays decoded images, pixel differences, actual file sizes, selected quality and resolution.

Distributed under the [MIT license](LICENSE).
