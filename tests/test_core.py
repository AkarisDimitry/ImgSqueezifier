from io import BytesIO

import pytest
from PIL import Image

from imgsqueezifier import encode_image, explore_directory, resize_image


@pytest.fixture
def noise():
    return Image.effect_noise((512, 300), 65).convert("RGB")


@pytest.mark.parametrize("format,limit", [("JPEG", 10000), ("PNG", 5000), ("WEBP", 8000)])
def test_measured_limit(noise, format, limit):
    result = encode_image(noise, format=format, target_weight=limit)
    assert len(result.data) <= limit
    with Image.open(BytesIO(result.data)) as output:
        assert output.size == result.size
        assert output.format == format


def test_aspect_and_alpha():
    image = Image.new("RGBA", (400, 200), (130, 150, 200, 127))
    result = encode_image(image, format="PNG", target_size=(100, 100), keep_aspect=True)
    with Image.open(BytesIO(result.data)) as output:
        assert output.size == (100, 50)
        assert output.mode == "RGBA"
        assert output.getpixel((2, 2))[3] == 127


def test_file_no_clobber_and_impossible_limit(tmp_path, noise):
    original, output = tmp_path / "source.png", tmp_path / "output.jpg"
    noise.save(original)
    with pytest.raises(ValueError, match="Cannot encode"):
        resize_image(original, output, target_weight=1, remove_original=True)
    assert original.exists() and not output.exists()
    resize_image(original, output, (100, 60))
    stored = output.read_bytes()
    with pytest.raises(FileExistsError):
        resize_image(original, output, (50, 50), remove_original=True)
    assert original.exists() and output.read_bytes() == stored
    resize_image(original, output, (50, 50), remove_original=True, overwrite=True)
    assert not original.exists() and output.exists()


def test_directory_snapshot_and_parallel(tmp_path, noise):
    sub = tmp_path / "sub"
    sub.mkdir()
    noise.save(tmp_path / "a.jpg")
    noise.save(sub / "b.png")
    out = tmp_path / "out"
    results = explore_directory(tmp_path, True, (100, 80), output_dir=out, workers=2)
    assert [r.output.relative_to(out).as_posix() for r in results] == ["a.jpg", "sub/b.png"]
    with pytest.raises(FileExistsError):
        explore_directory(tmp_path, True, (100, 80), output_dir=out)
    assert len(explore_directory(tmp_path, True, (50, 50), output_dir=out, overwrite=True)) == 2
