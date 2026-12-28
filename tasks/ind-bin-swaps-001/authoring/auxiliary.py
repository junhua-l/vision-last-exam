"""Optional external-data audit. Fit only on Fashion-MNIST training images outside the guides."""

import sys

import numpy as np
from rebuild import CODES, atlas, load
from scipy.ndimage import gaussian_filter
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits


def unit(x):
    x = x.reshape(len(x), -1)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-8)


def describe(block):
    """Contrast, outline, and polarity-sensitive edge orientation at 4x4 pixel cells."""
    x = block.astype("f") / 255
    cells = x.reshape(-1, 14, 2, 14, 2)
    appearance = cells.mean(axis=(2, 4))
    outline = (cells > 0.06).mean(axis=(2, 4), dtype="f")
    dy, dx = np.gradient(gaussian_filter(x, (0, 0.6, 0.6)), axis=(1, 2))
    scale = np.hypot(dy, dx)
    angle = np.arctan2(dy, dx) * (8 / (2 * np.pi))
    bins = []
    for j in range(8):
        val = scale * np.maximum(0, 1 - np.abs((angle - j + 4) % 8 - 4))
        bins.append(gaussian_filter(val, (0, 2.1, 2.1))[:, 2::4, 2::4])
    hist = np.stack(bins, axis=-1)
    hist = np.sqrt(hist / (0.025 + hist.sum(axis=-1, keepdims=True)))
    return np.concatenate(
        [unit(hist), 0.69 * unit(appearance), 0.46 * unit(outline)], axis=1
    )


def features(x):
    return np.concatenate([describe(x[i : i + 512]) for i in range(0, len(x), 512)])


def fit(images, labels):
    refs = atlas(labels)
    guide = {img.tobytes() for img in images[refs.ravel()]}
    idx = np.array(
        [
            i
            for i in np.flatnonzero(np.isin(labels, CODES))
            if images[i].tobytes() not in guide
        ]
    )
    base, cal = train_test_split(
        idx, test_size=0.1, random_state=614337, stratify=labels[idx]
    )
    assert not np.intersect1d(refs, np.r_[base, cal]).size
    print("Training and calibration sizes", len(base), len(cal), flush=True)
    project = PCA(n_components=176, svd_solver="covariance_eigh")
    x = project.fit_transform(features(images[base]))
    print("Fitting the RBF support-vector classifier.", flush=True)
    model = SVC(C=8, gamma="scale", decision_function_shape="ovo", cache_size=950).fit(
        x, labels[base]
    )

    def margins(raw):
        return model.decision_function(project.transform(features(raw)))

    print("Calibrating on reserved training rows.", flush=True)
    calibration = LogisticRegression(C=1.0, max_iter=700).fit(
        margins(images[cal]), labels[cal]
    )
    assert np.array_equal(calibration.classes_, CODES)

    def predict(raw):
        return calibration.predict_proba(margins(raw))

    return predict


if __name__ == "__main__":
    train, labels, test, _ = load(sys.argv[1])
    with threadpool_limits(limits=2):
        predict = fit(train, labels)
        np.save(sys.argv[2], predict(test).round(10))
