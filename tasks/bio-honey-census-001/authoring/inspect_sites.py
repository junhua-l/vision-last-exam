"""Render public pixels alongside the visual transcript and check metadata ties."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "solution"))
import reconcile as solver


def lower_bound(sites, labels):
    # Hold every multi-target field fixed. Permute only within identical bins.
    counts = Counter(f for f, _, _ in sites)
    groups = defaultdict(Counter)
    for (f, x, y), row in zip(sites, labels):
        if counts[f] == 1:
            groups[x // 320, y // 256, (f - 1) % 4, ((f - 1) // 4) % 4][row] += 1
    total = 1
    for group in groups.values():
        total *= math.factorial(sum(group.values())) // math.prod(
            math.factorial(v) for v in group.values()
        )
    return total


def render(root, sites, tags, choices, indices, out):
    width = 4
    page = Image.new(
        "RGB", (width * 390, math.ceil(len(indices) / width) * 448), "#f1f4f4"
    )
    d = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=17)
    for j, index in enumerate(indices):
        i = index - 1
        f, x, y = sites[i]
        left, top = 390 * (j % width) + 14, 448 * (j // width) + 8
        with Image.open(root / f"f{f:03d}.jpg") as im:
            r = 512 if tags[i] == "giant" else 224
            tile = im.crop((x - r, y - r, x + r, y + r)).resize(
                (360, 360), Image.Resampling.LANCZOS
            )
        title = f"Site {index}    f{f:03d}    ({x}, {y})    {2 * r} px"
        d.text((left, top), title, fill="#173a52", font=font)
        top += 27
        page.paste(tile, (left, top))
        for s in (-1, 1):
            for a, b in ((s, 0), (0, s)):
                d.line(
                    (
                        left + 180 + a * 178,
                        top + 180 + b * 178,
                        left + 180 + a * 167,
                        top + 180 + b * 167,
                    ),
                    fill="#f9f96a",
                    width=3,
                )
        ids = ", ".join(f"g{k:02d}" for k in choices[i])
        d.text((left, top + 366), f"{tags[i]}    {ids}", fill="#173a52", font=font)
        if tags[i] == "oval":
            diameter = solver.span(solver.image(root / f"f{f:03d}.jpg"), x, y)
            d.text(
                (left, top + 388),
                f"Rim chord proxy {diameter:.1f} px",
                fill="#335963",
                font=font,
            )
    page.save(out, quality=94)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    root = ROOT / "environment/assets"
    data = json.loads((root / "survey.json").read_text())
    sites = data["sites"]
    tags = solver.read_tags(sites)
    choices = solver.alternatives(root, sites, tags)
    rows = solver.fit(data, choices)
    print("Singleton-only lower bound", lower_bound(sites, rows))
    print("Profile proxies", [(k, solver.calibrate(root, k)) for k in (3, 7)])
    for start in range(1, len(sites) + 1, 16):
        render(
            root,
            sites,
            tags,
            choices,
            range(start, min(start + 16, len(sites) + 1)),
            args.output / f"page_{start:03d}.jpg",
        )
    render(root, sites, tags, choices, [61, 266, 68, 109], args.output / "exchange.jpg")
    sol = [
        3,
        15,
        32,
        72,
        106,
        185,
        197,
        232,
        252,
        266,
        267,
        322,
        328,
        336,
        350,
        352,
        365,
        366,
        391,
        441,
        451,
    ]
    for j in range(0, len(sol), 12):
        render(
            root,
            sites,
            tags,
            choices,
            sol[j : j + 12],
            args.output / f"sol_{j // 12 + 1}.jpg",
        )
    tricky = [3, 235, 184, 370, 61, 277, 42, 99, 44, 119, 137, 138, 29, 106, 24, 74]
    render(root, sites, tags, choices, tricky, args.output / "similar.jpg")
    ties = [
        211,
        297,
        278,
        301,
        391,
        456,
        261,
        349,
        267,
        428,
        451,
        489,
        208,
        263,
        294,
        386,
    ]
    render(root, sites, tags, choices, ties, args.output / "ties.jpg")


if __name__ == "__main__":
    main()
