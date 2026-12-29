"""Solve the register using transcribed wall details and measured image profiles."""

import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

# Alternatives on the calibration sheets. These are not ledger row numbers.
KEY = {
    "pearls": (8,),
    "round": (13,),
    "fine": (4,),
    "spokes": (11,),
    "satin": (12, 17),
    "shield": (8,),
    "rim": (10,),
    "clover": (13,),
    "scarlet": (14,),
    "fans": (14,),
    "beak": (17,),
    "halo": (12,),
    "broad": (12, 17),
    "nick": (10,),
    "ochre": (1, 2, 13),
    "band": (11, 12),
    "needle": (16,),
    "giant": (5,),
    "lobes": (13, 14),
    "chambers": (9,),
    "plates": (14, 15),
    "beads": (4, 11, 12),
    "soft": (8, 10, 17),
    "arches": (10, 12, 17),
    "wedge": (6, 16),
    "pore": (2, 12, 13),
    "rays": (14,),
    "haze": (8, 10, 17),
    "seam": (12, 17),
    "crease": (7, 9, 13),
}


def read_tags(sites):
    """The spans for round/oval grains will be measured from the JPEGs."""
    tags = []
    for line in Path(__file__).with_name("observations.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        field, *words = line.split()
        for word in words:
            assert int(field) == sites[len(tags)][0]
            tags.append(word)
    assert len(tags) == len(sites)
    return tags


def image(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"))


def span(rgb, x, y):
    """Median chord from 60 opposing pairs of radial colour transitions."""
    a = np.arange(120) * np.pi / 60
    radii = np.arange(16, 116)
    xx = x + np.rint(np.outer(radii, np.cos(a))).astype(int)
    yy = y + np.rint(np.outer(radii, np.sin(a))).astype(int)
    h, w = rgb.shape[:2]
    valid = (xx >= 0) & (xx < w) & (yy >= 0) & (yy < h)
    colors = rgb[yy.clip(0, h - 1), xx.clip(0, w - 1)].astype(float)
    contrast = np.linalg.norm(colors[10:] - colors[:-10], axis=2)
    contrast[~valid[10:]] = 0
    edge = radii[5:-5][np.argmax(contrast, axis=0)]
    return float(np.median(edge[:60] + edge[60:]))


def calibrate(root, guide):
    sheet = image(root / f"g{guide:02d}.jpg")
    return [span(sheet, 240 + j % 3 * 480, 240 + j // 3 * 480) for j in range(6)]


def alternatives(root, sites, tags):
    small = calibrate(root, 3)
    large = calibrate(root, 7)
    assert max(small) < min(large)
    choices = []
    for (f, x, y), tag in zip(sites, tags):
        if tag == "oval":
            value = span(image(root / f"f{f:03d}.jpg"), x, y)
            # Short chords can reflect foreshortening. Keep both for these.
            choices.append((7,) if value >= min(large) else (3, 7))
        else:
            choices.append(KEY[tag])
    return choices


def fit(data, candidates, report=True, original=None):
    sites = data["sites"]
    ledger = np.array(data["ledger"])
    n = len(ledger)
    bins = [
        (x // 320, 4 + y // 256, 8 + (f - 1) % 4, 12 + ((f - 1) // 4) % 4)
        for f, x, y in sites
    ]
    # x[i,g] chooses a guide per site. y[g,r] chooses a ledger row per guide.
    pairs = [(i, g - 1) for i, options in enumerate(candidates) for g in options]
    x = {p: i for i, p in enumerate(pairs)}
    end = len(x) + n * n
    y = np.arange(len(x), end).reshape(n, n)
    nvar = end
    rr, cc, values, lo, hi = [], [], [], [], []

    def rule(ids, low, high, weights=None):
        rr.extend([len(lo)] * len(ids))
        cc.extend(ids)
        values.extend([1] * len(ids) if weights is None else weights)
        lo.append(low)
        hi.append(high)

    if original is not None:
        # Audit only. Permit a total of one selection outside the fine readings.
        rule([k for (i, g), k in x.items() if g + 1 not in original[i]], 0, 1)
    for i, options in enumerate(candidates):
        rule([x[i, g - 1] for g in options], 1, 1)
    for g in range(n):
        rule(y[g], 1, 1)
        rule(y[:, g], 1, 1)
        for b in range(ledger.shape[1]):
            hits = [k for (i, j), k in x.items() if j == g and b in bins[i]]
            rule(hits + list(y[g]), 0, 0, [1] * len(hits) + list(-ledger[:, b]))

    for field, peak in enumerate(data["peak"], 1):
        indices = [i for i, s in enumerate(sites) if s[0] == field]
        if len(indices) == 1:
            continue
        # No class exceeds peak. At least one designated class must attain it.
        witness = np.arange(nvar, nvar + n)
        nvar += n
        rule(witness, 1, 1)
        for g in range(n):
            hits = [x[i, g] for i in indices if (i, g) in x]
            rule(hits, 0, peak)
            rule(hits + [witness[g]], 0, peak, [1] * len(hits) + [-peak])

    matrix = coo_matrix((values, (rr, cc)), shape=(len(lo), nvar))
    cons = LinearConstraint(matrix, lo, hi)

    def run(cost):
        res = milp(cost, integrality=1, bounds=Bounds(0, 1), constraints=cons)
        if not res.success:
            raise RuntimeError(res.message)
        v = np.rint(res.x).astype(int)
        totals = matrix @ v
        assert np.all(totals >= lo) and np.all(totals <= hi)
        return v

    first = run(np.zeros(nvar))
    # Minimise agreement with the first solution. Witness choices do not count.
    cost = first.copy()
    cost[end:] = 0
    other = run(cost)
    if not np.array_equal(first[:end], other[:end]):
        raise RuntimeError("ambiguous reconstruction")
    if report:
        print("Retained site-guide edges", len(x))
        print("Sites with alternatives", sum(len(c) > 1 for c in candidates))
        print("Minimum agreement", cost @ other, "of", len(sites) + n)
    row = np.argmax(first[y], axis=1) + 1
    return [int(row[g]) for (i, g), k in x.items() if first[k]]


def main():
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    data = json.loads((root / "survey.json").read_text())
    sites = data["sites"]
    candidates = alternatives(root, sites, read_tags(sites))
    result = fit(data, candidates)
    (root / "answer.json").write_text(json.dumps({"rows": result}) + "\n")


if __name__ == "__main__":
    main()
