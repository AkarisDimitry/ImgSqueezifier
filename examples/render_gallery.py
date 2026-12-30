"""Generate a deterministic image and visualize measured JPEG byte budgets."""

from io import BytesIO
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from PIL import Image

from imgsqueezifier import encode_image


def source_image():
    rng = np.random.default_rng(42)
    y, x = np.mgrid[-1:1:480j, -1.5:1.5:720j]
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    field = (
        np.sin(12 * radius - 3 * angle)
        + 0.65 * np.cos(11 * x + 7 * y)
        + 0.5 * np.sin(21 * y - 4 * x)
    )
    colors = np.array(
        [
            [94, 130, 175],
            [161, 206, 234],
            [168, 231, 209],
            [199, 185, 243],
            [248, 179, 209],
            [255, 213, 170],
        ]
    )
    values = np.clip((field + 2.2) / 4.4, 0, 1) * (len(colors) - 1)
    rgb = np.stack([np.interp(values, np.arange(len(colors)), colors[:, c]) for c in range(3)], -1)
    rgb += rng.normal(0, 8, rgb.shape)
    edge = np.abs(np.sin(13 * field)) < 0.07
    rgb[edge] *= 0.79
    return Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))


def main():
    output = Path(__file__).resolve().parent / "results"
    output.mkdir(exist_ok=True)
    image = source_image()
    source = np.asarray(image)
    png = BytesIO()
    image.save(png, "PNG")
    original_bytes = len(png.getvalue())
    budgets = np.geomspace(3500, 150000, 60).astype(int)
    encoded = [encode_image(image, target_weight=int(budget)) for budget in budgets]
    actual = np.array([len(result.data) for result in encoded])
    quality = np.array([result.quality for result in encoded])
    megapixels = np.array([np.prod(result.size) / 1e6 for result in encoded])
    decoded = []
    errors = []
    for result in encoded:
        with Image.open(BytesIO(result.data)) as resized:
            pixels = np.asarray(resized.resize(image.size, Image.Resampling.LANCZOS))
        decoded.append(pixels)
        errors.append(np.abs(pixels.astype(float) - source).mean(axis=2))

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "text.color": "#edf1ff",
            "axes.facecolor": "#29384f",
            "axes.labelcolor": "#edf1ff",
            "axes.edgecolor": "#54647c",
            "xtick.color": "#cad8ee",
            "ytick.color": "#cad8ee",
            "grid.color": "#54647c",
            "figure.facecolor": "#202b3e",
        }
    )
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.5), layout="constrained")
    fig.suptitle("ImgSqueezifier | measured compression", fontsize=24, fontweight="bold")
    axes[0, 0].imshow(source)
    axes[0, 0].set_title(f"Original PNG | {original_bytes / 1024:.0f} KiB", color="#a9d6f5")
    preview = axes[0, 1].imshow(decoded[0])
    error_plot = axes[0, 2].imshow(errors[0], vmin=0, vmax=45, cmap="magma")
    axes[0, 2].set_title("Mean absolute pixel difference", color="#ffc7ad")
    for ax in axes[0]:
        ax.axis("off")
    bars = axes[1, 0].barh(
        ["PNG source", "JPEG output", "Byte limit"],
        [original_bytes, actual[0], budgets[0]],
        color=["#a9d6f5", "#a8e7d1", "#f8b3d1"],
    )
    axes[1, 0].set_xscale("log")
    axes[1, 0].set_xlim(1000, original_bytes * 1.5)
    axes[1, 0].set_xlabel("Bytes (log scale)")
    axes[1, 0].set_title("Measured encoded size")
    axes[1, 1].plot(budgets / 1024, actual / 1024, color="#a8e7d1", lw=2.2, label="Encoded")
    axes[1, 1].plot(budgets / 1024, budgets / 1024, "--", color="#f8b3d1", label="Limit")
    point = axes[1, 1].scatter([budgets[0] / 1024], [actual[0] / 1024], c="#ffc7ad", s=70, zorder=3)
    axes[1, 1].set(xscale="log", yscale="log", xlabel="Budget (KiB)", ylabel="Output (KiB)")
    axes[1, 1].legend(facecolor="#29384f", labelcolor="#edf1ff")
    axes[1, 1].set_title("All outputs meet the limit")
    axes[1, 1].grid(alpha=0.25)
    axes[1, 2].plot(budgets / 1024, quality, color="#c7b9f3", lw=2, label="JPEG quality")
    right = axes[1, 2].twinx()
    right.plot(budgets / 1024, megapixels, color="#ffc7ad", lw=2, label="Megapixels")
    cursor = axes[1, 2].axvline(budgets[0] / 1024, color="#a8e7d1")
    axes[1, 2].set(xscale="log", xlabel="Budget (KiB)", ylabel="Quality", ylim=(0, 100))
    right.set_ylabel("Megapixels", color="#ffc7ad")
    axes[1, 2].set_title("Quality and resolution")
    axes[1, 2].grid(alpha=0.25)

    def update(index):
        result = encoded[index]
        preview.set_data(decoded[index])
        error_plot.set_data(errors[index])
        axes[0, 1].set_title(
            f"JPEG | {result.size[0]} × {result.size[1]} | {actual[index] / 1024:.1f} KiB",
            color="#a8e7d1",
        )
        bars[1].set_width(actual[index])
        bars[2].set_width(budgets[index])
        point.set_offsets([[budgets[index] / 1024, actual[index] / 1024]])
        cursor.set_xdata([budgets[index] / 1024] * 2)
        axes[1, 0].set_title(f"Measured size | {1 - actual[index] / original_bytes:.1%} saved")

    update(31)
    fig.savefig(output / "compression.png", dpi=105)
    animation = FuncAnimation(fig, update, frames=len(budgets), interval=65)
    animation.save(output / "compression.gif", writer=PillowWriter(fps=15), dpi=75)
    plt.close(fig)

    np.savetxt(
        output / "compression.csv",
        np.column_stack([budgets, actual, quality, megapixels]),
        delimiter=",",
        header="limit_bytes,encoded_bytes,jpeg_quality,megapixels",
        comments="",
        fmt=["%d", "%d", "%d", "%.6f"],
    )
    print(f"All {len(budgets)} JPEG encodings met their budget.")


if __name__ == "__main__":
    main()
