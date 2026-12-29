"""Measure apparent displacement at several supports and solve the packing LP."""

from pathlib import Path
import os
import json
import cv2
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack, hstack

cv2.setNumThreads(1)
BASE = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
ACTIVE = [i for i in range(13) if i not in (1, 9)]


def read(tag, count):
    return [cv2.imread(str(BASE / f"{tag}{i:03d}.jpg"), 0) for i in range(1, count + 1)]


def sample(im, center, n):
    return cv2.getRectSubPix(im, (n, n), tuple(center.astype("float32"))).astype(
        "float32"
    )


def patch(im, center, n):
    tile = sample(im, center, n)
    return (tile - tile.mean()) / (tile.std() + 0.1)


FIXED = (0, 2, 3, 5, 12)


def locate(images, refs, points, width, use_transcript=True):

    # Estimate each interior target with the same three supports.
    result = np.empty((len(images), len(ACTIVE), 2))
    for col, k in enumerate(ACTIVE):
        if k in FIXED:
            result[:, col] = 0
            continue
        center = points[:, k].mean(axis=0)
        ref = np.mean([patch(im, p[k], width) for im, p in zip(refs, points)], axis=0)
        radius = 45
        y, x = np.mgrid[-radius : radius + 1, -radius : radius + 1]
        prior = 0.31 * (y * y + x * x) / radius**2
        for j, im in enumerate(images):
            tile = sample(im, center, width + 2 * radius)
            response = cv2.matchTemplate(tile, ref, cv2.TM_CCOEFF_NORMED)
            v, u = np.unravel_index((response - prior).argmax(), response.shape)
            result[j, col] = [u - radius, v - radius]
    if use_transcript:
        words = json.loads(Path(__file__).with_name("readings.json").read_text())
        for i, row in enumerate(words):
            for number, x, y in row:
                result[i, ACTIVE.index(number - 1)] = [x, y]
    return result


def discrepancy(q, records):
    # A constant reference bias cancels in the signed within-individual
    # displacement. Robust tails limit the effect of a bad vein localization.
    n, m = len(records), len(q)
    d = np.zeros((n, m, m))
    for column, k in enumerate(ACTIVE):
        delta = q[:, None, column] - q[None, :, column]
        distance = np.hypot(delta[:, :, 0], delta[:, :, 1])
        residual = distance[None] - records[:, None, None, k]
        d += np.log1p(residual**2 / (16 + 1 / 12))
    # Symmetry under exchange. Include one column per unordered pair.
    d[:, *np.tril_indices(m)] = np.inf
    return d


def incidence(choices):
    n, m, _ = choices.shape
    triples = np.stack(np.where(choices), axis=1)
    a = len(triples)
    rows = triples + [0, n, n]
    mat = coo_matrix(
        (np.ones(3 * a), (rows.ravel(), np.arange(a).repeat(3))), shape=(n + m, a)
    )
    return triples, mat.tocsr()


def residual(cost, dual):
    n = len(cost)
    return cost - dual[:n, None, None] - dual[None, n:, None] - dual[None, None, n:]


def solve(cost):
    # Each column covers a record and two distinct photos, in numeric order.
    n, m, _ = cost.shape
    pool = np.zeros_like(cost, bool)
    for axis, count in [(0, 80), (1, 30), (2, 30)]:
        block = cost.swapaxes(0, axis)
        flat = block.reshape(len(block), -1)
        idx = flat.argpartition(count, axis=1)[:, :count]
        v, w = np.unravel_index(idx, block.shape[1:])
        pool.swapaxes(0, axis)[np.arange(len(block))[:, None], v, w] = True
    pool &= np.isfinite(cost)
    for iteration in range(5):
        triples, A = incidence(pool)
        res = linprog(cost[pool], A_eq=A, b_eq=np.ones(n + m), method="highs-ds")
        assert res.success, res.message
        reduced = residual(cost, res.eqlin.marginals)
        if reduced.min() >= -1e-7:
            break
        pool |= reduced < -1e-7
    assert np.max(abs(res.x - np.rint(res.x))) < 1e-6
    t = triples[res.x > 0.5]
    assert np.array_equal(t[:, 0], np.arange(n))
    assert np.array_equal(np.sort(t[:, 1:].ravel()), np.arange(m))
    return t, pool


def certificate(cost, chosen, pool):
    # Construct a strict lower bound for *every* competing triple. A
    # solution using a different triple then has strictly larger total cost.
    n, m, _ = cost.shape
    selected = tuple(chosen.T)
    pool[selected] = False
    active = np.zeros_like(pool)
    active[selected] = True
    _, eq = incidence(active)
    eq = hstack([eq.T, np.zeros((n, 1))])
    for iteration in range(80):
        _, A = incidence(pool)
        le = hstack([A.T, np.ones((A.shape[1], 1))])
        lp = linprog(
            np.r_[np.zeros(n + m), -1],
            A_ub=le,
            b_ub=cost[pool],
            A_eq=eq,
            b_eq=cost[selected],
            bounds=[(None, None)] * (n + m) + [(0, 1)],
        )
        assert lp.success, lp.message
        rc = residual(cost, lp.x[:-1])
        assert abs(rc[selected]).max() < 1e-6
        rc[selected] = np.inf
        if rc.min() > 1e-6:
            print(
                "Minimum unused reduced cost", rc.min(), "total", cost[selected].sum()
            )
            return
        pool |= rc < lp.x[-1] - 1.0e-7
    raise RuntimeError("uncertified assignment")


def transform(ab):
    a, b = ab
    dx, dy = b - a
    r = np.array([[dx, dy], [-dy, dx]]) * 480 / (dx * dx + dy * dy)
    return np.c_[r, [510, 100] - r @ a]


def align(photos, anchors):
    for i, im in enumerate(photos):
        photos[i] = cv2.warpAffine(
            im,
            transform(anchors[i]),
            (1088, 480),
            flags=cv2.INTER_CUBIC,
            borderValue=255,
        )
    return photos


def register(markers, n, a=None):
    # Two pose readings per survey frame. Their reported displacements are zero.
    if a is None:
        a = np.array(json.loads(Path(__file__).with_name("anchors.json").read_text()))
    ab = markers[:, [1, 9]]
    refs = align(read("ref", len(ab)), ab)
    poses = np.array([transform(p) for p in ab])
    landmarks = np.einsum(
        "ijk,ilk->ilj",
        poses,
        np.concatenate([markers, np.ones((*markers.shape[:2], 1))], axis=2),
    )
    return refs, align(read("w", n), a), landmarks


def main():
    book = json.loads((BASE / "records.json").read_text())
    markers = np.array(book["calibration"])
    delta = np.array(book["differences"])
    refs, images, markers = register(markers, 2 * len(delta))
    scores = []
    for size in (49, 75, 99):
        q = locate(images, refs, markers, size)
        scores.append(discrepancy(q, delta))
    cost = np.mean(scores, axis=0)
    choice, pool = solve(cost)
    certificate(cost, choice, pool)
    (BASE / "answer.json").write_text(
        json.dumps({"pairs": (choice[:, 1:] + 1).tolist()}) + "\n"
    )


if __name__ == "__main__":
    main()
