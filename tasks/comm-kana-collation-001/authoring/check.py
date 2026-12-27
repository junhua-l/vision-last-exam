"""Re-evaluate the public-input solver, its ablations and joint-score margins."""

from pathlib import Path
import sys, json
import numpy as np

task = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(task / "solution"))
from invert import rate, orient, link

truth = json.loads((task / "tests/gt.json").read_text())
scores = rate(task / "environment/assets")
counts = []
for r, row in enumerate(scores):
    target = [np.array(truth[key][r]) for key in ("next", "first", "turn")]
    n, f, t = target
    j = np.arange(len(f))
    z = orient(row)
    assert all(np.array_equal(x, y) for x, y in zip(z, target))
    # Every changed orientation or class reduces this penalty by 0.014 per
    # replaced glyph assignment. An equally good different solution would win.
    perturbed = row.copy()
    perturbed[j, t, 0, f] -= 0.014
    perturbed[j, t, 1, f[n]] -= 0.014
    challenged = orient(perturbed)
    assert all(np.array_equal(x, y) for x, y in zip(challenged, target))
    greedy = row.max(-1).sum(-1).argmax(-1)
    succ, labels, *_ = link(row[j, greedy])
    counts.append(
        [
            np.sum(row[j, t].argmax(-1) != np.stack((f, f[n]), 1)),
            np.sum(t != greedy),
            np.sum(n != succ),
            np.sum(f != labels),
            z[-1],
        ]
    )
print(
    "Order: isolated glyph errors with orientation given, greedy turn errors, link errors and label errors after greedy turns, search nodes"
)
print(
    "Totals",
    np.sum(counts, 0),
    "row minima",
    np.min(counts, 0),
    "maxima",
    np.max(counts, 0),
)
print(
    "All",
    len(scores),
    "inventories recovered from pixels. All also passed the 0.014 per-glyph penalty check.",
)
