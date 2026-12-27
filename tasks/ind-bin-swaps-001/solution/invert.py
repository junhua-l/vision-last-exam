"""Solve a four-bin routing audit by scoring each catalog-consistent rack."""

import json
import os
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)


def features(batch):
    frames = [im.astype("f") / 255 for im in batch]
    all_desc = []
    for im in frames:
        grad = []
        for sigma, step, bins in [(0.55, 4, 8), (1.2, 5, 12)]:
            z = cv2.GaussianBlur(im, (0, 0), sigma)
            y, x = np.gradient(z)
            t = np.arctan2(y, x)[:, :, None] * (bins / (2 * np.pi))
            v = np.hypot(x, y)[:, :, None] * np.maximum(
                0, 1 - abs((t - np.arange(bins) + bins / 2) % bins - bins / 2)
            )
            h = cv2.GaussianBlur(v, (0, 0), step * 0.67)
            f = h[(28 % step + step) // 2 :: step, (28 % step + step) // 2 :: step]
            f = np.sqrt(f / (f.sum(2, keepdims=True) + 0.021))
            grad.append(f.ravel() / max(np.linalg.norm(f), 1e-9))
        dense = cv2.resize(im, (14, 14), interpolation=cv2.INTER_AREA)
        all_desc.append(
            np.r_[*grad, dense.ravel() * 0.65 / max(np.linalg.norm(dense), 1e-9)]
        )
    return np.array(all_desc)


def squared(a, b):
    return np.sum(a * a, 1)[:, None] + np.sum(b * b, 1) - 2 * (a @ b.T)


CODES = np.array([0, 2, 3, 4, 6])


def classify(ref, queries, configs=((1.25, 0.045),)):
    from scipy.linalg import solve

    a = features(ref.reshape(-1, 28, 28))
    x = features(queries.reshape(-1, 28, 28))
    gram = squared(a, a)
    cross = squared(x, a)
    response = np.eye(5).repeat(ref.shape[1], axis=0)
    out = []
    for width, reg in configs:
        k = np.exp(-gram / width)
        k.flat[:: len(k) + 1] += reg
        alpha = solve(k, response, assume_a="pos")
        out.append(np.exp(-cross / width) @ alpha)
    return np.stack(out)


@lru_cache(None)
def hypotheses():
    from itertools import permutations, product

    derangements = [
        p for p in permutations(range(4)) if all(i != j for i, j in enumerate(p))
    ]
    classes, origin = zip(*product(permutations(range(5), 4), derangements))
    classes = np.array(classes)
    origin = np.array(origin)
    other = np.take_along_axis(classes, origin, axis=1)
    return classes, origin, other


def assign(scores):
    c, p, d = hypotheses()
    diff = scores[:, :, None, :] - scores[:, :, :, None]
    pos = diff.argmax(1)
    weight = scores.sum(1)[:, :, None] + diff.max(1)
    ii = np.arange(4)
    win = weight[ii, c, d].sum(1).argmax()
    return np.stack([CODES[c[win]], pos[ii, c[win], d[win]], p[win]])


def read(root):
    def cells(file, h, w):
        return (
            cv2.imread(str(root / file), 0).reshape(h, 28, w, 28).transpose(0, 2, 1, 3)
        )

    ref = np.concatenate([cells(f"guide{j}.png", 5, 8) for j in range(2)], axis=1)
    q = np.concatenate([cells(f"stock{j}.png", 80, 12) for j in range(3)])
    return ref, q.reshape(240, 4, 3, 28, 28)


def recover(root):
    scores = classify(*read(root))[0].reshape(240, 4, 3, 5)
    ans = np.stack([assign(x) for x in scores])
    return {k: ans[:, i].tolist() for i, k in enumerate(["category", "slot", "origin"])}


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(json.dumps(recover(root)) + "\n")
