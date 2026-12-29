"""Check the reference's dependence on digitization precision and image evidence.

Pass the optional camera-frame export from check.py. The set of sites with
manual readings stays fixed during all re-quantizations.
"""

import os
import json
import sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
os.environ["VLE_WORKSPACE_DIR"] = str(root / "environment/assets")
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "solution"))
import pair


def report(label, cost, key):
    closest = np.array(
        np.unravel_index(cost.reshape(len(key), -1).argmin(1), cost.shape[1:])
    ).T
    print(
        label, "independent", np.all(closest == key, axis=1).sum(), end=" ", flush=True
    )
    try:
        indices, _ = pair.solve(cost)
    except AssertionError:
        print("No integral assignment certificate")
        return
    print("global", int(np.all(indices[:, 1:] == key, axis=1).sum()))


def main():
    a = np.array(json.loads(Path(sys.argv[1]).read_text()))
    data = json.loads((pair.BASE / "records.json").read_text())
    records = np.asarray(data["differences"])
    readings = json.loads((root / "solution/readings.json").read_text())
    mask = np.zeros((len(a), len(pair.ACTIVE)), dtype=bool)
    for i, row in enumerate(readings):
        for k, x, y in row:
            mask[i, pair.ACTIVE.index(k - 1)] = True
    print(
        "Source readings excluding pose",
        mask.sum(),
        "Computed from photographs",
        (~mask).sum(),
    )
    key = np.sort(
        np.array(json.loads((root / "tests/gt.json").read_text())["pairs"]) - 1, axis=1
    )
    for step in (2, 1, 3, 4):
        ab = step * np.rint(a[:, [1, 9]] / step)
        refs, aligned, points = pair.register(
            np.asarray(data["calibration"]), len(a), ab
        )
        frames = np.array([pair.transform(p) for p in ab])
        xy = np.einsum(
            "ijk,ilk->ilj",
            frames,
            np.concatenate([a, np.ones((*a.shape[:2], 1))], axis=2),
        )
        off = (xy - points.mean(axis=0))[:, pair.ACTIVE]
        measured = step * np.rint(off / step)
        auto = np.stack(
            [pair.locate(aligned, refs, points, size, False) for size in (49, 75, 99)]
        )
        if step == 2:
            flagged = np.sqrt(auto.var(axis=0).sum(axis=2)) >= 2
            flagged[:, np.isin(pair.ACTIVE, pair.FIXED)] = True
            assert np.array_equal(mask, flagged)
            for i, row in enumerate(readings):
                for k, x, y in row:
                    assert np.array_equal(measured[i, pair.ACTIVE.index(k - 1)], [x, y])
            # A record with a missing point gets the mean calibration location there.
            blank = np.zeros_like(measured)
            blank[mask] = measured[mask]
            report("Transcript and mean fill", pair.discrepancy(blank, records), key)
            # Also check cost only at landmarks observed in both images.
            partial = np.zeros((len(records), len(a), len(a)))
            count = np.zeros((len(a), len(a)))
            for j, k in enumerate(pair.ACTIVE):
                ok = np.logical_and.outer(mask[:, j], mask[:, j])
                d = np.linalg.norm(measured[:, None, j] - measured[None, :, j], axis=2)
                partial += ok[None] * np.log1p(
                    (d[None] - records[:, None, None, k]) ** 2 / (16 + 1 / 12)
                )
                count += ok
            assert count.min() >= 5
            partial /= count[None]
            partial[:, *np.tril_indices(len(a))] = np.inf
            report("Common transcribed displacements only", partial, key)
        auto[:, mask] = measured[mask]
        costs = [pair.discrepancy(v, records) for v in auto]
        report(f"All readings on a {step} px grid", np.mean(costs, axis=0), key)


if __name__ == "__main__":
    main()
