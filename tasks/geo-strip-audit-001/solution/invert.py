"""Reassemble each split swath and infer its EuroSAT class from the reference mosaics."""

from pathlib import Path
import os, json, cv2
import numpy as np
from scipy.spatial.distance import cdist
from scipy.linalg import solve
from scipy.optimize import linear_sum_assignment

cv2.setNumThreads(1)


def features(images):
    # Distribution summaries preserve sub-tile heterogeneity.
    values = []

    def stats(x):
        a = x.reshape(len(x), -1)
        values.extend([a.mean(1), a.std(1)])
        values.extend(np.quantile(a, [0.01, 0.1, 0.5, 0.9, 0.99], axis=1))

    b, g, r = images.astype("f").transpose(3, 0, 1, 2)
    for c in [r, g, b, g - b, g - r, r - b, (g - r) / (g + r + 1)]:
        stats(c)
    color = np.asarray(values).T
    values = []
    gray = (r + 2 * g + b) * 0.25

    # Texture at several scale lengths. Directional coherence locates
    # narrow roads, aligned fields, roof grids and sustained contrasts.
    def blur(c, s):
        return np.stack([cv2.GaussianBlur(a, (0, 0), s) for a in c])

    for k in [0, 0.96, 2, 4]:
        layer = blur(gray, k) if k else gray
        dy, dx = np.gradient(layer, axis=(1, 2))
        norm = np.hypot(dx, dy)
        stats(norm)
        detail = layer - blur(layer, max(1, k))
        stats(detail)
        stats(np.abs(detail))
        phase = (dx + 1j * dy) ** 2 / (norm + 0.12)
        for i in [phase, phase**2 / (norm + 0.12)]:
            coh = abs(blur(i.real, 3) + 1j * blur(i.imag, 3)) / (blur(norm, 3) + 0.25)
            stats(coh[:, ::2, ::2])
            values.append(abs(i.mean((1, 2))) / (norm.mean((1, 2)) + 0.1))
    texture = np.asarray(values).T
    return color, texture


def blocks(images):
    return [
        np.concatenate(chunk)
        for chunk in zip(
            *(features(images[i : i + 64]) for i in range(0, len(images), 64))
        )
    ]


def infer(references, scenes):
    n, m = references.shape[:2]
    train = references.reshape(-1, 64, 64, 3)
    count = len(train)
    feat = blocks(np.concatenate([train, scenes]))
    distances = []
    for x in feat:
        y = x[:count]
        x = np.arcsinh((x - y.mean(0)) / (y.std(0) + 1.0e-5))
        distances.append(cdist(x, x[:count], "sqeuclidean") / x.shape[1])
    color, texture = distances
    kernel = (
        np.exp(-color - 1.8 * texture)
        + 0.6 * np.exp(-2.6 * texture)
        + 0.25 * np.exp(-3 * color)
    )
    kernel[:count].flat[:: count + 1] += 0.085
    weights = solve(kernel[:count], np.repeat(np.eye(n), m, axis=0), assume_a="pos")
    return kernel[count:] @ weights


def assign(score):
    return linear_sum_assignment(-score)[1]


def stitch(left, right):
    # Compare edge profiles. The scale of across-seam differences depends on
    # the amount of variation *within* a strip.
    a = left.astype(float)
    b = right.astype(float)
    noise = np.mean(abs(np.diff(a[:, :, -4:], axis=2)), axis=(1, 2, 3))
    noise2 = np.mean(abs(np.diff(b[:, :, :4], axis=2)), axis=(1, 2, 3))
    d = np.mean(abs(a[:, None, :, -1] - b[None, :, :, 0]), axis=(2, 3))
    return -np.log((d + 0.9) / (noise[:, None] + noise2[None, :] + 1.8))


def read(base, name, width):
    data = cv2.imread(str(base / name))
    h, w = data.shape[:2]
    return data.reshape(h // 64, 64, w // width, width, 3).transpose(0, 2, 1, 3, 4)


def compare(west, east):
    return np.stack([stitch(west, east), stitch(west, east[:, ::-1])], axis=-1)


def assemble(west, east):
    scores = compare(west, east)
    matches = assign(scores.max(2))
    reversed_rows = scores[np.arange(len(west)), matches].argmax(1)
    restored = east[matches].copy()
    restored[reversed_rows == 1] = restored[reversed_rows == 1, ::-1]
    return matches, reversed_rows, np.concatenate([west, restored], axis=2)


def recover(base):
    refs = np.stack(
        [read(base, f"atlas{i}.png", 64).reshape(-1, 64, 64, 3) for i in range(10)]
    )
    west = read(base, "west.png", 32)
    east = read(base, "east.png", 32)
    joined = [assemble(u, v) for u, v in zip(west, east)]
    matches, flips, scenes = map(np.stack, zip(*joined))
    predicted = (
        infer(refs, scenes.reshape(-1, 64, 64, 3)).argmax(1).reshape(matches.shape)
    )
    return dict(strips=np.stack([matches, flips, predicted], axis=-1).tolist())


if __name__ == "__main__":
    base = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (base / "answer.json").write_text(json.dumps(recover(base)) + "\n")
