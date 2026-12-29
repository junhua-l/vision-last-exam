"""Display pose readings and calibration crops in the same camera frames."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, sys

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
book = json.loads((assets / "records.json").read_text())
pose = json.loads((root / "solution/anchors.json").read_text())
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
font = ImageFont.load_default(size=15)
examples = [(f"ref{k:03d}", [p[1], p[9]]) for k, p in enumerate(book["calibration"], 1)]
survey = [(f"w{k:03d}", p) for k, p in enumerate(pose, 1)]


def render(items, path):
    page = Image.new("RGB", (4 * 356, ((len(items) + 3) // 4) * 210), "#f9f9f5")
    draw = ImageDraw.Draw(page)
    for j, (prefix, xy) in enumerate(items):
        with Image.open(assets / (prefix + ".jpg")) as im:
            for i, (a, b) in enumerate(xy):
                x, y = round(a), round(b)
                l, t = j % 4 * 356 + i * 176, j // 4 * 210
                crop = im.crop((x - 86, y - 86, x + 86, y + 86))
                page.paste(crop, (l, t + 24))
                u, v = l + 86 + a - x, t + 110 + b - y
                draw.ellipse(
                    (u - 10, v - 10, u + 10, v + 10), outline="#fcce00", width=2
                )
                draw.text(
                    (l, t),
                    f"{prefix}  p{2 + 8 * i}  {x},{y}",
                    fill="#192940",
                    font=font,
                )
    page.save(path, quality=96)


render(examples, dest / "calibration.jpg")
for i in range(0, len(survey), 16):
    render(examples[0:4] + survey[i : i + 16], dest / f"page_{i + 1:03}.jpg")

# Invert every transcribed offset to display it in the original camera frame.
import numpy as np


def complex_xy(points):
    a = np.asarray(points)
    return a[..., 0] + 1j * a[..., 1]


refpts = complex_xy(book["calibration"])
refnorm = (
    480 * (refpts - refpts[:, 1, None]) / (refpts[:, 9, None] - refpts[:, 1, None])
)
mean = refnorm.mean(axis=0)
anchors = complex_xy(pose)
transcript = json.loads((root / "solution/readings.json").read_text())
for start in range(0, len(transcript), 8):
    canvas = Image.new("RGB", (2000, 8 * 217), "#f4f6ef")
    draw = ImageDraw.Draw(canvas)
    for i, row in enumerate(transcript[start : start + 8], start):
        name = f"w{i + 1:03d}"
        a, b = anchors[i]
        with Image.open(assets / (name + ".jpg")) as im:
            for col, (k, x, y) in enumerate(row):
                xy = a + (b - a) * (mean[k - 1] + x + 1j * y) / 480
                left = col * 200
                top = (i - start) * 217
                x0 = round(xy.real) - 95
                y0 = round(xy.imag) - 95
                canvas.paste(im.crop((x0, y0, x0 + 190, y0 + 190)), (left, top + 22))
                cx = left + xy.real - x0
                cy = top + 22 + xy.imag - y0
                color = "#ffaf20" if k in (1, 3, 4, 6, 13) else "#17d6ca"
                draw.ellipse(
                    (cx - 10, cy - 10, cx + 10, cy + 10), outline=color, width=2
                )
                draw.text(
                    (left + 2, top + 1),
                    f"{name} p{k}  {xy.real:.0f},{xy.imag:.0f}",
                    font=font,
                    fill="#19333b",
                )
    canvas.save(dest / f"readings_{start + 1:03d}.jpg", quality=96)
