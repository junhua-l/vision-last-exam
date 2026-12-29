"""Build validation and held-out survey fields, calibration and independent answers."""

import argparse
import hashlib
import io
import json
import random
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

DIGEST = "3c67c78f0c64c4ac9440380ed97ad10d278202bd2c866f0e5f689405218b0d7c"


def center(ann):
    x, y, w, h = ann["bbox"]
    return [round(x + w / 2), round(y + h / 2)]


def clean(z, item):
    im = Image.open(io.BytesIO(z.read(item["file_name"]))).convert("RGB")
    assert im.size == (1280, 1024)
    im.info.clear()
    return im


def save(im, path, gallery=False):
    im.save(
        path,
        format="JPEG",
        quality=95 if gallery else 90,
        subsampling=0 if gallery else 2,
        optimize=True,
    )


def write(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def build(archive, root):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Supply the original Zenodo 10017809 ZIP")
    dest = root / "environment/assets"
    for d in (dest, root / "tests", root / "authoring"):
        d.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(archive)
    train = json.loads(z.read("train.json"))
    val = json.loads(z.read("val.json"))
    assert train["categories"] == val["categories"]
    cats = sorted(item["id"] for item in val["categories"])
    assert len(cats) == 17
    # Independent streams for field order, anonymous row codes and guide order.
    codes, guides = cats.copy(), cats.copy()
    random.Random(38120743).shuffle(codes)
    random.Random(236728964).shuffle(guides)
    items = sorted(val["images"], key=lambda r: r["id"])
    random.Random(91360047).shuffle(items)
    assert len(items) == 85 and len(val["annotations"]) == 153
    training = {item["id"]: item for item in train["images"]}
    rng = random.Random(39258519)
    vouchers = []
    for i, cat in enumerate(guides, 1):
        # One voucher per training field. Require complete, nonborder boxes.
        eligible = {}
        for a in train["annotations"]:
            x, y, w, h = a["bbox"]
            if a["category_id"] == cat and min(x, y, 1280 - x - w, 1024 - y - h) >= 8:
                eligible.setdefault(a["image_id"], a)
        draw = rng.sample(sorted(eligible), 6)
        sheet = Image.new("RGB", (1440, 960))
        for j, key in enumerate(draw):
            a = eligible[key]
            x, y = center(a)
            im = clean(z, training[key])
            # Common native scale except the single giant morphotype.
            r = 512 if max(a["bbox"][2:]) > 470 else 240
            tile = im.crop((x - r, y - r, x + r, y + r))
            if r == 512:
                tile = tile.resize((480, 480), Image.Resampling.LANCZOS)
            sheet.paste(tile, (480 * (j % 3), 480 * (j // 3)))
            vouchers.append([i, j + 1, key, a["id"], r])
        save(sheet, dest / f"g{i:02d}.jpg", gallery=True)
    # Draw once without replacement before any signal measurements.
    reserved = {key for _, _, key, _, _ in vouchers}
    ann_by_field = {}
    for a in train["annotations"]:
        ann_by_field.setdefault(a["image_id"], []).append(a)

    def clear(a):
        x, y, w, h = a["bbox"]
        return min(x, y, 1280 - x - w, 1024 - y - h) >= 5

    pool = sorted(
        key
        for key in training
        if key not in reserved and all(clear(a) for a in ann_by_field[key])
    )
    random.Random(23482037).shuffle(pool)
    records = [
        ("val", i, [a for a in val["annotations"] if a["image_id"] == i["id"]])
        for i in items
    ]
    records.extend(("train", training[key], ann_by_field[key]) for key in pool[:256])
    assert len(records) == 341
    sites, targets, mapping, peak = [], [], [], []
    ledger = [[0] * (4 + 4 + 4 + 4) for _ in cats]
    for field, (split, item, anns) in enumerate(records, 1):
        save(clean(z, item), dest / f"f{field:03d}.jpg")
        peak.append(max(Counter(a["category_id"] for a in anns).values()))
        for a in sorted(anns, key=lambda a: center(a)[::-1]):
            x, y = center(a)
            row = codes.index(a["category_id"])
            ledger[row][x // 320] += 1
            ledger[row][4 + y // 256] += 1
            ledger[row][8 + (field - 1) % 4] += 1
            ledger[row][12 + ((field - 1) // 4) % 4] += 1
            sites.append([field, x, y])
            targets.append(row + 1)
            mapping.append([split, item["id"], a["id"]])
    assert len(sites) == len(set(map(tuple, sites))) == 489
    assert len(set(map(tuple, ledger))) == 17
    write(dest / "survey.json", {"sites": sites, "ledger": ledger, "peak": peak})
    write(root / "tests/gt.json", {"rows": targets})
    write(
        root / "authoring/source_map.json",
        {
            "categories": val["categories"],
            "ledger_categories": codes,
            "guide_categories": guides,
            "site_image_annotation_ids": mapping,
            "guide_tile_image_annotation_radius": vouchers,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    arguments = parser.parse_args()
    build(arguments.archive, arguments.destination)
