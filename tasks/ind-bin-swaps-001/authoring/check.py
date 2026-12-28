"""Verify the instance-selection margins, run ablations and optionally log slot gains."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from rebuild import CODES, assets, atlas, infer, load, root
from select_racks import CONFIGS

sys.path.insert(0, str(root / "solution"))
from invert import assign, classify, read


def check():
    x, y, u, v = load(sys.argv[1])
    refs, stock = read(assets)
    ids = np.array(json.loads((root / "authoring/sources.json").read_text()))
    assert ids.shape == (240, 4, 3) and np.unique(ids).size == 2880
    assert np.array_equal(refs, x[atlas(y)]) and np.array_equal(stock, u[ids])
    assert (
        len({tile.tobytes() for a in (refs, stock) for tile in a.reshape(-1, 28, 28)})
        == 2960
    )
    gt = infer(v[ids])
    assert gt == json.loads((root / "tests/gt.json").read_text())
    truth = np.stack([gt[k] for k in ("category", "slot", "origin")], axis=1)
    category, slot, origin = truth.transpose(1, 0, 2)
    cycles = (origin[np.arange(240), origin[:, 0]] != 0).sum()
    print("Four-bin cycles / reciprocal pairs of swaps:", cycles, "/", 240 - cycles)
    scores = classify(refs, stock, CONFIGS).reshape(3, 240, 4, 3, 5)
    s = scores[0]
    correct = np.searchsorted(CODES, v[ids])
    i, j, k = np.indices(correct.shape)
    assert s[i, j, k, correct].min() >= 0.07
    misses = (s.argmax(-1) != correct).sum(axis=(1, 2))
    print(
        "Item-only errors out of 2880:",
        misses.sum(),
        "range per rack:",
        misses.min(),
        misses.max(),
    )
    assert misses.sum() == 928 and misses.min() == 2
    pair = s[:, :, [1, 2, 0]] - s[:, :, [2, 0, 1]]
    nearest = np.square(pair).sum(3).argmin(2)
    misleading = (nearest != slot).sum(1)
    print(
        "Nearest-pair errors out of 960:",
        misleading.sum(),
        "minimum per rack:",
        misleading.min(),
    )
    assert misleading.sum() == 434
    home = s.sum(axis=2).argmax(-1)
    weak = np.take_along_axis(s, home[:, :, None, None], axis=-1)[:, :, :, 0].argmin(2)
    caterr = CODES[home] != category
    poserr = weak != slot
    print(
        "Independent-bin errors in category / position / either out of 960:",
        caterr.sum(),
        poserr.sum(),
        (caterr | poserr).sum(),
    )
    assert (caterr | poserr).sum() == 359
    a, b = np.indices((240, 4))
    c = np.searchsorted(CODES, category)
    d = c[a, origin]
    gains = s[a, b, :, d] - s[a, b, :, c]
    assert np.array_equal(gains.argmax(-1), slot)
    ordered = np.sort(gains, axis=2)
    gap = ordered[:, :, 2] - ordered[:, :, 1]
    print("Minimum slot gap conditional on correct categories and origins:", gap.min())
    assert gap.min() >= 0.028 - 1e-10
    if len(sys.argv) > 2:
        with Path(sys.argv[2]).open("w", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(
                [
                    "rack",
                    "bin",
                    "category",
                    "other_class",
                    "slot",
                    "gain_0",
                    "gain_1",
                    "gain_2",
                    "gap",
                ]
            )
            for r, h in np.ndindex(240, 4):
                out.writerow(
                    [
                        r,
                        h,
                        category[r, h],
                        CODES[d[r, h]],
                        slot[r, h],
                        *gains[r, h],
                        gap[r, h],
                    ]
                )
    for config, z in enumerate(scores):
        for penalty in (0, 0.014, 0.052) if not config else (0, 0.008):
            test = z.copy()
            test[i, j, k, correct] -= penalty
            results = np.stack([assign(row) for row in test])
            exact = (truth == results).all(axis=(1, 2)).sum()
            print(
                "Kernel",
                CONFIGS[config],
                "correct-label penalty",
                penalty,
                "exact racks:",
                exact,
            )
            assert exact == (75 if penalty == 0.052 else 240)


if __name__ == "__main__":
    check()
