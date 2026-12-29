"""Estimate every position from the public photos, including both pose points.

The template and registration code uses no survey coordinates or source links.
Optional input to main is a camera-frame export for a post-hoc error audit.
"""

import os
import sys
import json
from pathlib import Path
import cv2
import numpy as np

root = Path(__file__).resolve().parents[1]
os.environ["VLE_WORKSPACE_DIR"] = str(root / "environment/assets")
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "solution"))
import pair as q


def find_anchors(refs, images):
    # Main vein location across scales. Find candidate positions for both 2 and 10.
    def patch(im):
        return (im - im.mean()) / (im.std() + 0.1)

    template = np.stack(
        [
            np.mean(
                [patch(im[38:163, x - 62 : x + 63].astype("float32")) for im in refs],
                axis=0,
            )
            for x in (510, 990)
        ]
    )
    poses = []
    for angle in range(-4, 40, 4):
        for scale in [0.98, 1.10, 1.22]:
            M = cv2.getRotationMatrix2D((62, 62), -angle, scale)
            masks = [
                cv2.resize(
                    cv2.warpAffine(t, M, (125, 125)),
                    (42, 42),
                    interpolation=cv2.INTER_AREA,
                )
                for t in template
            ]
            poses.append((angle, scale, masks))
    approx = []
    for i, im in enumerate(images):
        rois = []
        for x, y in [(595, 325), (1105, 435)]:
            p = q.sample(im, np.array([x, y]), 360)
            u = cv2.resize(p, (120, 120), interpolation=cv2.INTER_AREA)
            rois.append((np.array([x, y]), u))
        best = None
        for ang, s, masks in poses:
            candidates = []
            for k, (xy, u) in enumerate(rois):
                response = cv2.matchTemplate(u, masks[k], cv2.TM_CCOEFF_NORMED)
                y, x = np.where(
                    response == cv2.dilate(response, np.ones((7, 7), np.uint8))
                )
                top = np.argsort(response[y, x])[-5:]
                x = x[top]
                y = y[top]
                candidates.append((xy + (np.c_[x, y] - 39) * 3, response[y, x]))
            aa, bb = candidates
            mid = (aa[0][:, None] + bb[0]) / 2
            expected = (
                np.array([np.cos(np.deg2rad(ang)), np.sin(np.deg2rad(ang))]) * s * 480
            )
            penalty = (np.maximum(abs(mid - [850, 380]) - 25, 0) ** 2).sum(2) / 500
            residual = bb[0] - aa[0][:, None] - expected
            scores = aa[1][:, None] + bb[1] - penalty - (residual**2).sum(2) / 33000
            l, r = np.unravel_index(scores.argmax(), scores.shape)
            rec = (scores[l, r], aa[0][l], bb[0][r])
            if best is None or best[0] < rec[0]:
                best = rec
        approx.append(best[1:])
    return np.array(approx)


def improve(a, images, refs):
    frames = np.array([[[510.0, 100.0], [990.0, 100.0]]] * len(refs))
    for w in [81, 47]:
        prior = []
        for k in [0, 1]:
            prior.append(
                np.mean([q.patch(im, p[k], w) for im, p in zip(refs, frames)], axis=0)
            )
        ends = []
        for ab, im in zip(a, images):
            moved = cv2.warpAffine(
                im, q.transform(ab), (1088, 480), flags=cv2.INTER_CUBIC, borderValue=255
            )
            positions = []
            for i, T in enumerate(prior):
                pos = frames[0, i]
                r = 16 if w == 81 else 10
                z = cv2.matchTemplate(
                    q.sample(moved, pos, 2 * r + w), T, cv2.TM_CCOEFF_NORMED
                )
                y, x = np.mgrid[-r : r + 1, -r : r + 1]
                z -= (x * x + y * y) * 0.0007
                u, v = np.unravel_index(z.argmax(), z.shape)
                positions.append(
                    cv2.invertAffineTransform(q.transform(ab))
                    @ np.array([pos[0] + v - r, pos[1] + u - r, 1])
                )
            ends.append(positions)
        a = np.array(ends)
    return a


def estimate():
    book = json.loads((q.BASE / "records.json").read_text())
    pts = np.array(book["calibration"])
    ref = q.align(q.read("ref", len(pts)), pts[:, [1, 9]])
    n = 2 * len(book["differences"])
    images = q.read("w", n)
    ab = improve(find_anchors(ref, images), images, ref)
    refs, imgs, marks = q.register(pts, n, ab)
    centers = marks.mean(0)
    # Measure the remaining points on registered wings. Include the endpoints
    # and the margin in this pass. All templates come from the calibrations.
    measurements = []
    for w in (49, 75, 99):
        z = np.tile(centers, (n, 1, 1))
        for k in q.ACTIVE:
            T = np.mean([q.patch(im, p[k], w) for im, p in zip(refs, marks)], axis=0)
            r = 60 if k == 0 else 45
            y, x = np.mgrid[-r : r + 1, -r : r + 1]
            prior = (x * x + y * y) * 0.31 / r**2
            for i, im in enumerate(imgs):
                patch = q.sample(im, centers[k], w + 2 * r)
                response = cv2.matchTemplate(patch, T, cv2.TM_CCOEFF_NORMED)
                v, u = np.unravel_index((response - prior).argmax(), response.shape)
                z[i, k] += [u - r, v - r]
        measurements.append(z)
    records = np.array(book["differences"])
    cost = np.mean(
        [q.discrepancy(p[:, q.ACTIVE], records) for p in measurements], axis=0
    )
    # Map positions back to original camera frames for independent review.
    U = np.array([cv2.invertAffineTransform(q.transform(p)) for p in ab])
    local = np.median(measurements, axis=0)
    cam = np.einsum(
        "ijk,ilk->ilj",
        U,
        np.concatenate([local, np.ones((*local.shape[:2], 1))], axis=2),
    )
    return cost, cam


def main():
    cost, cam = estimate()
    # No source readings or identities were used above this line.
    import controls

    key = np.sort(
        np.array(json.loads((root / "tests/gt.json").read_text())["pairs"]) - 1, axis=1
    )
    controls.report("Photographs alone", cost, key)
    if len(sys.argv) > 1:
        original = np.array(json.loads(Path(sys.argv[1]).read_text()))
        d = np.linalg.norm(cam - original, axis=-1)
        print("Point, median and 90th percentile Euclidean error in camera pixels")
        for j in range(d.shape[1]):
            print(j + 1, *np.percentile(d[:, j], [50, 90]).round(2))
        print("All points within 5 pixels", int((d <= 5).sum()), "/", d.size)
        print("All points within 10 pixels", int((d <= 10).sum()), "/", d.size)


if __name__ == "__main__":
    main()
