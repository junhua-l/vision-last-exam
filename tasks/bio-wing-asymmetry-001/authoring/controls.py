"""Ablations. Run from the task root. Optional output is only for local audit."""

import json, sys, os
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
os.environ["VLE_WORKSPACE_DIR"] = str(root / "environment/assets")
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "solution"))
import pair


def greedy(d):
    n = len(d)
    p = np.full((n, 2), -1)
    free = np.ones(n * 2, bool)
    for row, l, r in zip(*np.unravel_index(d.ravel().argsort(), d.shape)):
        if p[row, 0] < 0 and free[l] and free[r] and l != r:
            free[l] = free[r] = False
            p[row] = [l, r]
            if not free.any():
                break
    return p


def report(name, cost, truth):
    n = len(cost)
    z = cost.reshape(n, -1)
    l, r = np.unravel_index(z.argmin(1), (2 * n, 2 * n))
    exact = ((np.c_[l, r] == truth).all(1)).sum()
    guess = greedy(cost)
    print(
        name,
        "independent",
        exact,
        "greedy",
        (guess == truth).all(1).sum(),
        "distinct photos",
        len(set(l) | set(r)),
    )


def main():
    book = json.loads((pair.BASE / "records.json").read_text())
    markers = np.array(book["calibration"])
    records = np.array(book["differences"])
    n = len(records)
    refs, photos, markers = pair.register(markers, 2 * n)
    natural = np.arange(2 * n).reshape(n, 2)
    metadata = np.empty_like(natural)
    metadata[np.argsort(np.linalg.norm(records, axis=1))] = natural
    # Only the metrics below use the key.
    truth = np.array(json.loads((root / "tests/gt.json").read_text())["pairs"]) - 1
    truth = np.sort(truth, axis=1)
    for name, p in [("prompt", natural), ("metadata", metadata)]:
        print(name, (p == truth).all(1).sum(), "of", n)
        if len(sys.argv) > 1:
            out = Path(sys.argv[1])
            out.mkdir(exist_ok=True, parents=True)
            (out / (name + ".json")).write_text(json.dumps({"pairs": (p + 1).tolist()}))
    costs = []
    for size in (25, 49, 75, 99):
        q = pair.locate(photos, refs, markers, size)
        c = pair.discrepancy(q, records)
        report(str(size), c, truth)
        if size != 25:
            costs.append(c)
    mean = np.mean(costs, axis=0)
    report("combined", mean, truth)
    cols = np.arange(n)
    rank = (mean < mean[cols, *truth.T][:, None, None]).sum(axis=(1, 2))
    print("Worst independent rank", rank.max() + 1, "record", 1 + int(rank.argmax()))
    if len(sys.argv) > 1:
        np.save(out / "cost.npy", mean)


if __name__ == "__main__":
    main()
