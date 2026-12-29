"""Review the largest landmark discrepancies on selected incorrect records.

Usage from the task root:
python authoring/inspect_errors.py /tmp/compare
python authoring/inspect_errors.py /tmp/compare /tmp/pixels.json

The optional export from check.py verifies the audit coordinates. Predictions
and measured points are post-evaluation evidence, outside the public inputs.
"""

from pathlib import Path
import json
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
evidence = root / "authoring/blind"
assets = root / "environment/assets"
dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True, parents=True)


def read(p):
    return json.loads(p.read_text())


examples = read(evidence / "examples.json")
source = examples["source_positions"]
if len(sys.argv) > 2:
    all_points = read(Path(sys.argv[2]))
    for v, p in source.items():
        assert p == all_points[int(v) - 1]
target = read(assets / "records.json")["differences"]
gt = read(root / "tests/gt.json")["pairs"]
owner = {v: i for i, row in enumerate(gt, 1) for v in row}
ink, muted, warm, green = "#102e33", "#445b63", "#ab4121", "#056a62"
font = ImageFont.load_default(size=19)
small = ImageFont.load_default(size=16)
heading = ImageFont.load_default(size=24)


def registered(v):
    pts = np.asarray(source[str(v)], dtype=float)
    a, b = pts[[1, 9]]
    dx, dy = b - a
    rotation = np.array([[dx, dy], [-dy, dx]]) * 480 / (dx**2 + dy**2)
    return (pts - a) @ rotation.T, np.c_[rotation, -rotation @ a]


def render(model, records):
    submitted = read(evidence / model / "answer.json")["pairs"]
    page = Image.new("RGB", (1208, 86 + len(records) * 368), "#f5f6f2")
    draw = ImageDraw.Draw(page)
    draw.text(
        (24, 14), model + "    /    Registered wing details", fill=ink, font=heading
    )
    draw.text(
        (24, 49),
        "One frame per row. Rings mark source readings. The dashed line is the same registered x in each of the four crops.",
        fill=muted,
        font=small,
    )
    for row, r in enumerate(records):
        y = 86 + 368 * row
        correct, proposed = gt[r - 1], submitted[r - 1]
        assert set(correct) != set(proposed)
        ids = correct + proposed
        points, warps = zip(*(registered(v) for v in ids))
        original = np.linalg.norm(points[0] - points[1], axis=1)
        assert np.array_equal(np.rint(original), target[r - 1])
        estimate = np.linalg.norm(points[2] - points[3], axis=1)
        j = np.argmax(abs(estimate - target[r - 1]))
        values = np.array([p[j] for p in points])
        center = values.mean(0)
        label = f"Record {r}    /    Point {j + 1}    /    Filed distance {target[r - 1][j]} px"
        draw.text((24, y), label, fill=ink, font=heading)
        draw.text(
            (24, y + 36), f"Source pair     {original[j]:.2f} px", font=font, fill=green
        )
        draw.text(
            (610, y + 36),
            f"Submitted pair     {estimate[j]:.2f} px",
            font=font,
            fill=warm,
        )
        zoom = min(2.2, 70 / max(1.0, abs(values - center).max()))
        for m, (v, A, u) in enumerate(zip(ids, warps, values)):
            x0, y0 = 24 + m * 293, y + 70
            B = A * zoom
            B[:, 2] += [141, 110] - zoom * center
            im = cv2.imread(str(assets / f"w{v:03}.jpg"), 0)
            crop = cv2.warpAffine(
                im, B, (282, 220), flags=cv2.INTER_CUBIC, borderValue=255
            )
            page.paste(Image.fromarray(crop), (x0, y0))
            for b in range(0, 220, 10):
                draw.line(
                    [(x0 + 141, y0 + b), (x0 + 141, y0 + b + 3)],
                    fill="#548393",
                    width=1,
                )
            x, t = [x0 + 141, y0 + 110] + zoom * (u - center)
            for radius, color, w in [(11, ink, 4), (10, "#ffed7c", 2)]:
                draw.ellipse(
                    (x - radius, t - radius, x + radius, t + radius),
                    outline=color,
                    width=w,
                )
            draw.text(
                (x0, y0 + 224),
                f"w{v:03}    /    record {owner[v]}",
                fill=ink,
                font=font,
            )
            draw.text(
                (x0, y0 + 250), f"({u[0]:.2f}, {u[1]:.2f})", fill=muted, font=small
            )
    name = "astra" if "astra" in model else "sol"
    page.save(dest / f"wing-{name}.jpg", quality=97, subsampling=0)


for model, records in examples["cases"].items():
    render(model, records)
