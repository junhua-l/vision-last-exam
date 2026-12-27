"""Collate overlapping manuscript excerpts using the supplied reference forms."""

from pathlib import Path
import os, json, cv2
import numpy as np

from scipy.optimize import linear_sum_assignment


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


def train(ref):
    n, m = ref.shape[:2]
    a = features(ref.reshape(-1, 28, 28))
    dist = squared(a, a)
    k = np.exp(-dist / 1.25)
    k.flat[:: len(k) + 1] += 0.045
    from scipy.linalg import solve

    return a, solve(k, np.repeat(np.eye(n), m, axis=0), assume_a="pos")


def predict(images, model):
    a, v = model
    return np.exp(-squared(features(images), a) / 1.25) @ v


def link(scores):
    """Solve the coupled unknown-subset assignment given two score tables."""
    n, h, k = scores.shape
    weights = np.full((n + k, n + k), -np.inf)
    weights[:n, :k] = scores[:, 0]
    weights[n:, k:] = scores[:, 1].T
    weights[n + np.arange(k), np.arange(k)] = 0
    cols = linear_sum_assignment(-weights)[1]
    labels = cols[:n]
    prev = cols[n + labels] - k
    nxt = prev.argsort()
    value = weights[np.arange(n + k), cols].sum()
    return nxt, labels, weights, cols, value


def orient(scores, limit=None):
    """Branch on inconsistent orientations in a relaxed assignment bound."""
    n = len(scores)
    # scores[i,r,t,c] means card i turned by r half turns has class c in slot t.
    relaxed = scores.max(axis=1)
    best, result = -np.inf, None
    stack = [(relaxed, np.zeros(n, dtype=bool))]
    count = 0
    while stack:
        matrix, fixed = stack.pop()
        count += 1
        if limit is not None and count > limit:
            raise TimeoutError("selection search limit")
        nex, cls, _, _, upper = link(matrix)
        if upper <= best:
            continue
        idx = np.arange(n)
        chosen = scores[idx, :, 0, cls] + scores[idx, :, 1, cls[nex]]
        turn = chosen.argmax(1)
        score = chosen.max(1).sum()
        if score > best:
            result = (nex, cls, turn)
            best = score
        loss = matrix[idx, 0, cls] + matrix[idx, 1, cls[nex]] - chosen.max(1)
        loss[fixed] = -np.inf
        i = loss.argmax()
        if loss[i] <= 1e-9:
            continue
        for r in [1 - turn[i], turn[i]]:
            m = matrix.copy()
            m[i] = scores[i, r]
            new = fixed.copy()
            new[i] = True
            stack.append((m, new))
    return (*result, best, count)


def read(path):
    def cells(file):
        im = cv2.imread(str(path / file), 0)
        h, w = im.shape
        return im.reshape(h // 28, 28, w // 28, 28).transpose(0, 2, 1, 3)

    refs = np.concatenate(
        [cells(f"atlas{j}.png").reshape(7, 4, 28, 28) for j in range(7)]
    )
    cards = cells("excerpts.png").reshape(-1, 2, 26, 28, 28).transpose(0, 2, 1, 3, 4)
    return refs, cards


def rate(path):
    refs, cards = read(path)
    model = train(refs)
    x = np.stack([cards, cards[:, :, ::-1, ::-1, ::-1]], axis=2)
    return predict(x.reshape(-1, 28, 28), model).reshape(*x.shape[:4], 49)


def recover(path):
    out = [orient(s) for s in rate(path)]
    return {
        k: [v[j].tolist() for v in out] for j, k in enumerate(["next", "first", "turn"])
    }


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(json.dumps(recover(root)) + "\n")
