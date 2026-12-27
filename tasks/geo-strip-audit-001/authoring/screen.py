"""Optional full selection audit of the 8,000 candidate scenes."""

from pathlib import Path
import hashlib, json, sys, zipfile
import cv2
import numpy as np
from rebuild import BASE, DIGEST, paths, decode
from check import margin
from invert import compare, blocks, infer


def corroborate(heldout, queries):
    # SVM uses disjoint training examples, different scaling and a single RBF
    # kernel. It shares the color and gradient statistics with the KRR model.
    cut = len(heldout)

    def scaled(u):
        M = u[:cut]
        H = np.clip((u - M.mean(0)) / (M.std(0) + 0.00001), -3, 3)
        return H / np.sqrt(u.shape[-1])

    Z = np.concatenate(
        [scaled(a) for a in blocks(np.concatenate([heldout, queries]))], axis=1
    ).astype("f")
    S = cv2.ml.SVM_create()
    S.setType(cv2.ml.SVM_C_SVC)
    S.setKernel(cv2.ml.SVM_RBF)
    S.setC(6.0)
    S.setGamma(0.26)
    S.train(Z[:cut], cv2.ml.ROW_SAMPLE, np.repeat(np.arange(10, dtype=np.int32), 200))
    return S.predict(Z[cut:])[1].reshape(10, 800).astype(int)


def main(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST
    z = zipfile.ZipFile(archive)
    names = paths(z)
    images = np.stack([decode(z, p) for p in names.ravel()]).reshape(
        10, 1200, 64, 64, 3
    )
    queries = images[:, 400:].reshape(-1, 64, 64, 3)
    S = infer(images[:, :200], queries).reshape(10, 800, 10)
    secondary = corroborate(images[:, 200:400].reshape(-1, 64, 64, 3), queries)
    truth = np.arange(10)
    m = S[truth, :, truth]
    runner = np.max(np.where(np.eye(10)[:, None, :], -np.inf, S), axis=-1)
    good = (secondary == truth[:, None]) & (m - runner > 0.12) & (m < 0.805)
    candidates = np.argwhere(good)
    g = np.random.default_rng(314159235)
    g.shuffle(candidates)
    batch = []
    selected = []
    valid = []
    for c, i in candidates:
        scene = images[c, i + 400]
        orientation = compare(scene[None, :, :32], scene[None, :, 32:])[0, 0]
        if orientation[0] - orientation[1] > 0.095:
            batch.append([int(c), int(i)])
            valid.append(scene)
        if len(valid) == 20:
            rows = np.stack(valid)
            gap = margin(compare(rows[:, :, :32], rows[:, :, 32:]))
            if gap > 0.30:
                selected.append(batch)
            batch = []
            valid = []
    assert selected == json.loads((BASE / "authoring/selection.json").read_text())
    c, i = np.array(selected).reshape(-1, 2).T
    print("Semantically eligible", len(candidates), "selected", len(c))
    print("Minimum class margin", (m - runner)[c, i].min())
    print("Secondary confirmations", int((secondary[c, i] == c).sum()))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
