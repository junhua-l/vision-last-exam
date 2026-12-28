"""Check slots given routing, separately from solving all three fields."""

import json
import sys
from unittest.mock import patch

import cv2
import numpy as np
from rebuild import CODES, assets, atlas, infer, load, root
from select_racks import previous

sys.path.insert(0, str(root / "solution"))
from invert import assign, classify, read

CASES = [(90, 2), (94, 1), (65, 3), (98, 0), (191, 1), (206, 2), (227, 2)]


# Additional diagnostics for the fresh trial, after fixing the revised images.
MISSED = [(42, 1), (176, 1), (219, 1), (219, 2), (236, 0), (236, 1), (236, 3)]


def features(images):
    """Three 14 x 14 maps. No oriented gradients or kernel ridge model."""
    x = images.reshape(-1, 28, 28).astype("f") / 255
    smooth = np.stack([cv2.blur(a, (5, 5)) for a in x])
    chunks = []
    for a in (np.sqrt(x), np.minimum(1, x * 8), np.clip((x - smooth) * 4, -1, 1)):
        z = a.reshape(len(a), 14, 2, 14, 2).mean(axis=(2, 4)).reshape(len(a), -1)
        chunks.append(z / np.maximum(np.linalg.norm(z, axis=1, keepdims=True), 1e-6))
    return np.hstack(chunks)


def guide_scores(train, test, omit=None):
    """Fit five independent one-vs-rest classifiers on the two guides only."""
    classes = np.repeat(np.arange(5), 16)
    keep = np.arange(len(classes)) != omit if omit is not None else slice(None)
    scores = []
    for k in range(5):
        model = cv2.ml.SVM_create()
        model.setType(cv2.ml.SVM_C_SVC)
        model.setKernel(cv2.ml.SVM_LINEAR)
        model.setC(4.0)
        labels = np.where(classes[keep] == k, 1, -1).astype("i")
        model.train(train[keep], cv2.ml.ROW_SAMPLE, labels)
        # OpenCV orders the binary labels -1 then +1. Negate to favor +1.
        _, raw = model.predict(test, flags=cv2.ml.STAT_MODEL_RAW_OUTPUT)
        scores.append(-raw.ravel())
    return np.stack(scores, axis=1).astype(float)


def slot_gaps(scores, key):
    category, slot, origin = key.transpose(1, 0, 2)
    i, j = np.indices(slot.shape)
    home = np.searchsorted(CODES, category)
    incoming = home[i, origin]
    gain = scores[i, j, :, incoming] - scores[i, j, :, home]
    others = np.where(np.arange(3) == slot[:, :, None], -np.inf, gain)
    return gain[i, j, slot] - others.max(2)


def spans(bin_images):
    """Median horizontal foreground span at sleeves and lower torso."""
    cols = np.arange(28)
    mask = bin_images > 32
    width = (mask * cols).max(2) - np.where(mask, cols, 28).min(2) + 1
    width = np.maximum(width, 0)
    return [
        np.median(width[:, lo:hi], axis=1).tolist() for lo, hi in [(7, 11), (16, 22)]
    ]


def audit(source=None, extra=None):
    refs, stock = read(assets)
    gt = json.loads((root / "tests/gt.json").read_text())
    key = np.stack([gt[k] for k in ("category", "slot", "origin")], axis=1)
    versions = ["revised"]
    images = stock.reshape(-1, 28, 28)
    index = np.arange(len(images)).reshape(1, *stock.shape[:3])
    if source:
        train, labels, test, test_labels = load(source)
        ids = np.array(json.loads((root / "authoring/sources.json").read_text()))
        before = previous(ids, test_labels)
        assert np.array_equal(refs, train[atlas(labels)])
        assert np.array_equal(stock, test[ids])
        assert gt == infer(test_labels[ids]) == infer(test_labels[before])
        used, index = np.unique(np.stack([before, ids]), return_inverse=True)
        index = index.reshape(2, *ids.shape)
        images = test[used]
        versions.insert(0, "previous")
    features_ref, features_test = features(refs), features(images)

    def report(name, scores):
        for version, z in zip(versions, scores[index]):
            # Decode without the key first. Then isolate slots with categories and origins fixed.
            predicted = np.stack([assign(row) for row in z])
            exact = (predicted == key).all(axis=1)
            margin = slot_gaps(z, key)
            if version == "revised":
                assert np.all(margin > 0)
                if name != "Guide SVM":
                    assert exact.all()
            print(
                name,
                version,
                "exact bins",
                exact.sum(),
                "conditional slots",
                (margin > 0).sum(),
                "min gap",
                round(margin.min(), 5),
                "case gaps",
                [round(float(margin[p]), 4) for p in CASES + MISSED],
            )

    print("Cases in order", CASES + MISSED)
    for j in (0, 3, 4):
        upper, lower = spans(refs[j])
        print("Guide row", j, "upper minus lower", (np.array(upper) - lower).tolist())
    for version, z in zip(versions, images[index]):
        for r, b in CASES[:3]:
            print(version, r, b, "widths", spans(z[r, b]))
    report("Guide SVM", guide_scores(features_ref, features_test))

    # Sensitivity after freezing the substitutions. No example is omitted in the main check.
    counts = np.zeros((len(versions), 240, 4), int)
    for omit in range(len(features_ref)):
        for count, z in zip(
            counts, guide_scores(features_ref, features_test, omit)[index]
        ):
            count += slot_gaps(z, key) > 0
    for version, count in zip(versions, counts):
        if version == "revised":
            assert all(count[p] == 80 for p in CASES)
        print(
            version,
            "correct with all 80 omissions",
            (count == 80).sum(),
            "correct in majority",
            (count > 40).sum(),
            "case counts",
            [int(count[p]) for p in CASES + MISSED],
        )

    # Vary only the second pre-gradient blur, leaving the submitted solver untouched.
    blur = cv2.GaussianBlur
    for sigma in (1.0, 1.1, 1.15, 1.2, 1.25, 1.3):

        def variant(image, size, value, sigma=sigma):
            return blur(image, size, sigma if value == 1.2 else value)

        with patch.object(cv2, "GaussianBlur", variant):
            report(f"sigma={sigma}", classify(refs, images)[0])
    if extra:
        p = np.load(extra)
        assert p.shape == (10000, 5) and np.allclose(p.sum(1), 1)
        report("External SVM", np.log(np.maximum(p[used], 1e-12)))


if __name__ == "__main__":
    audit(*sys.argv[1:])
