"""Optional reproduction of the curated selection. Supply the four K49 source files in one directory."""

from pathlib import Path
import sys, json
import numpy as np
from rebuild import load

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from invert import train, predict, link, orient


def compute():
    images, classes, queries, label = [
        load("k49-" + name + ".npz")
        for name in ["train-imgs", "train-labels", "test-imgs", "test-labels"]
    ]
    random = np.random.default_rng(24160318)
    refs = np.array(
        [random.choice(np.where(classes == k)[0], 4, False) for k in range(49)]
    )
    model = train(images[refs])
    pool = np.concatenate(
        [
            random.choice(np.where(label == k)[0], min((label == k).sum(), 600), False)
            for k in range(49)
        ]
    )
    a = np.zeros((len(label), 2, 49))
    for batch in np.array_split(pool, 24):
        a[batch, 0] = predict(queries[batch], model)
        a[batch, 1] = predict(queries[batch, ::-1, ::-1], model)
    return a, pool, label


def pick(a, pool, y, seed=3704738, r=36, n=26):
    rng = np.random.default_rng(seed)
    t = a[pool, 0, y[pool]]
    alt = a[pool, 0].copy()
    alt[np.arange(len(t)), y[pool]] = -np.inf
    gap = t - alt.max(1)
    weak = (t >= 0.105) & (t < 0.29) & (gap >= -0.14) & (gap < 0.045)
    medium = (t >= 0.135) & (t < 0.36) & (gap >= -0.025) & (gap < 0.135)
    clear = (t >= 0.245) & (t < 0.68) & (gap > 0.125)
    delta = a[pool, 1].max(1) - t
    weak &= delta < 0.06
    medium &= delta < 0.015
    clear &= delta < -0.05
    options = [{}, {}]
    for i in range(49):
        for group, others in enumerate((medium, clear)):
            w = pool[weak & (y[pool] == i)]
            c = pool[others & (y[pool] == i)]
            x, z = np.meshgrid(w, c)
            x, z = x.ravel(), z.ravel()
            joint = a[x, 0] + a[z, 0]
            good = joint[:, i].copy()
            joint[:, i] = -np.inf
            ok = (good - joint.max(1) > 0.08) & (x != z)
            if ok.any():
                options[group][i] = np.stack([x[ok], z[ok]], axis=1)
    print(
        "Candidate pairs",
        [(len(dic), sum(map(len, dic.values()))) for dic in options],
        flush=True,
    )
    picks = []
    stats = []
    k = np.arange(n)
    for attempt in range(800):
        pairs = []
        labels = []
        for j in range(200):
            dic = options[int(len(labels) >= 12 or j >= 55)]
            available = [i for i in dic if i not in labels]
            if not available:
                continue
            i = rng.choice(available)
            w = dic[i]
            pair = w[rng.integers(len(w))][:: rng.choice([-1, 1])]
            ids = np.array(labels + [i])
            test = np.array(pairs + [pair])
            scores = a[test, 0].copy()
            for h in (0, 1):
                scores[np.arange(len(ids)), h, ids] -= 0.014
            edges, first, *_ = link(scores)
            if np.array_equal(first, ids) and np.array_equal(
                edges, np.arange(len(ids))
            ):
                pairs.append(pair)
                labels.append(i)
            if len(labels) == n:
                break
        if len(labels) < n:
            continue
        p = rng.permutation(n)
        ids = ids[p]
        test = test[p]
        for _ in range(16):
            cyc = rng.permutation(n)
            nex = cyc[(cyc.argsort() + 1) % n]
            ordered = np.column_stack([test[:, 0], test[nex, 1]])
            M = a[ordered].transpose(0, 2, 1, 3).copy()
            M[:, 1] = M[:, 1, ::-1]
            turn = M.max(-1).sum(-1).argmax(-1)
            if turn.sum() < 1:
                continue
            E, F, *_ = link(M[k, turn])
            if (E != nex).sum() < 2:
                continue
            if (M[:, 0].argmax(-1) != y[ordered]).sum() < 12:
                continue
            exact = M[k, 0, 0, ids] + M[k, 0, 1, ids[nex]]
            opposite = M[k, 1, 0, ids] + M[k, 1, 1, ids[nex]]
            if (exact - opposite).min() < 0.05:
                continue
            M[k, 0, 0, ids] -= 0.014
            M[k, 0, 1, ids[nex]] -= 0.014
            try:
                u, v, t, b, count = orient(M, 160)
            except TimeoutError:
                continue
            if t.any() or not np.array_equal(u, nex) or not np.array_equal(v, ids):
                continue
            picks.append(ordered.tolist())
            for dic in options:
                for i, (x, z) in zip(ids, test):
                    if i in dic:
                        a0 = dic[i]
                        left = a0[((a0 != x) & (a0 != z)).all(1)]
                        if len(left):
                            dic[i] = left
                        else:
                            del dic[i]
            stats.append([turn.sum(), (E != nex).sum(), (F != ids).sum(), count])
            if len(picks) % 4 == 0:
                print(attempt, len(picks), np.round(np.mean(stats, 0), 1), flush=True)
            break
        if attempt % 10 == 0:
            print("Tried", attempt, "kept", len(picks), flush=True)
        if len(picks) >= r:
            break
    print("Final", len(picks), attempt, np.sum(stats, 0))
    assert len(picks) == r
    return picks


if __name__ == "__main__":
    assert pick(*compute()) == json.loads((root / "authoring/sources.json").read_text())
    print("Selection matched sources.json exactly.")
