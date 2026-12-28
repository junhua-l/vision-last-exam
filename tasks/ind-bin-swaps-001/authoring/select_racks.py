"""Reproduce the rack selection. Supply a directory with all four IDX gzip files."""

import csv
import json
import sys
from itertools import permutations

import numpy as np
from rebuild import CODES, atlas, load, root

sys.path.insert(0, str(root / "solution"))
from invert import assign, classify

CONFIGS = ((1.25, 0.045), (0.90, 0.025), (1.65, 0.065))


def select(s, y):
    g = np.random.default_rng(118408501)
    perm = np.array(
        [p for p in permutations(range(4)) if all(i != j for i, j in enumerate(p))]
    )
    pools = []
    for i, c in enumerate(CODES):
        good = (y == c) & (s[0, :, i] >= 0.07)
        good[[4878, 2062, 7881]] = False  # Exclude detector flags seen in draft sheets.
        pools.append(np.where(good)[0])
    result = []
    counters = np.zeros(5, int)
    a, b = np.indices((4, 3))
    for attempt in range(300000):
        classes = g.choice(5, 4, False)
        if min(len(pools[i]) for i in classes) < 3:
            continue
        orig = perm[g.integers(len(perm))]
        slot = g.integers(0, 3, 4)
        take = np.array([g.choice(pools[i], 3, False) for i in classes])
        rows = take.copy()
        rows[:, 0] = take[orig, 0]
        rows = rows[a, (b - slot[:, None]) % 3]
        ref = np.searchsorted(CODES, y[rows])
        if (s[0, rows].argmax(2) != ref).sum() < 4:
            continue
        z = s[0, rows]
        pair = z[:, [1, 2, 0]] - z[:, [2, 0, 1]]
        nearest = np.square(pair).sum(2).argmin(1)
        if (nearest != slot).sum() < 2:
            continue
        counters[0] += 1
        gt = np.stack([CODES[classes], slot, orig])
        for k, penalty in enumerate([0.014, 0.008, 0.008]):
            zz = s[k, rows].copy()
            zz[a, b, ref] -= penalty
            if not np.array_equal(assign(zz), gt):
                break
            counters[k + 1] += 1
        else:
            zz = s[0, rows].copy()
            zz[a, b, ref] -= 0.052
            if np.array_equal(assign(zz), gt):
                continue
            counters[4] += 1
            for i, choice in zip(classes, take):
                pools[i] = np.setdiff1d(pools[i], choice)
            result.append(rows.tolist())
            if len(result) % 20 == 0:
                print(len(result), attempt, counters, list(map(len, pools)), flush=True)
            if len(result) == 243:
                break
    assert len(result) == 243, (len(result), attempt, counters)
    # Three rows triggered a face-detector flag in the first proposed layout.
    # Substitute the reserve rows in their generation order, without reusing products.
    for j, r in enumerate([21, 70, 219]):
        result[r] = result[240 + j]
    return result[:240]


def previous(ids, labels):
    """Undo the explicit substitutions, checking both labels and locations."""
    before = ids.copy()
    seen = set()
    with (root / "authoring/replacements.csv").open() as f:
        for row in csv.DictReader(f):
            key = tuple(int(row[k]) for k in ("rack", "bin", "slot"))
            old, new = int(row["old_test_id"]), int(row["new_test_id"])
            assert key not in seen and before[key] == new and old != new
            assert labels[old] == labels[new] == int(row["class"])
            seen.add(key)
            before[key] = old
    assert len(seen) == 156
    assert np.unique(before).size == np.unique(ids).size == ids.size
    assert not np.isin(ids[ids != before], before).any()
    return before


if __name__ == "__main__":
    x, y, u, v = load(sys.argv[1])
    idx = np.where(np.isin(v, CODES))[0]
    s = np.zeros((3, len(v), 5))
    s[:, idx] = classify(x[atlas(y)], u[idx], CONFIGS)
    current = np.array(json.loads((root / "authoring/sources.json").read_text()))
    assert select(s, v) == previous(current, v).tolist()
    print("Reproduced all racks.")
