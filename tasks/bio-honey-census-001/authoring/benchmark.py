"""Image-free and texture controls for the whole census. Run at task root."""

from pathlib import Path
import json

import cv2
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from scipy.spatial.distance import cdist

cv2.setNumThreads(1)
assets = Path("environment/assets")
survey = json.loads((assets / "survey.json").read_text())
sites = np.asarray(survey["sites"])
ledger = np.asarray(survey["ledger"])
n, k = len(sites), len(ledger)


def make_model():
    # Directly optimize over anonymous ledger rows. Every site has one row.
    r, c, v, lower, upper = [], [], [], [], []

    def add(terms, lo, hi):
        for var, weight in terms:
            r.append(len(lower))
            c.append(var)
            v.append(weight)
        lower.append(lo)
        upper.append(hi)

    for i in range(n):
        add([(i * k + j, 1) for j in range(k)], 1, 1)
    field, x, y = sites.T
    bins = np.stack(
        [x // 320, 4 + y // 256, 8 + (field - 1) % 4, 12 + ((field - 1) // 4) % 4],
        axis=1,
    )
    for j, row in enumerate(ledger):
        for b, count in enumerate(row):
            hits = np.flatnonzero((bins == b).any(axis=1))
            add([(i * k + j, 1) for i in hits], count, count)
    size = n * k
    for f, peak in enumerate(survey["peak"], 1):
        group = np.flatnonzero(field == f)
        if len(group) == 1:
            continue
        # At least one category attains the maximum and none can exceed it.
        add([(size + j, 1) for j in range(k)], 1, 1)
        for j in range(k):
            mask = [(i * k + j, 1) for i in group]
            add(mask, 0, peak)
            add(mask + [(size + j, -peak)], 0, peak)
        size += k
    matrix = coo_matrix((v, (r, c)), shape=(len(lower), size)).tocsr()

    def fit(cost):
        objective = np.pad(cost.ravel(), (0, size - n * k))
        result = milp(
            objective,
            integrality=1,
            bounds=Bounds(0, 1),
            constraints=LinearConstraint(matrix, lower, upper),
            options={"time_limit": 15, "mip_rel_gap": 0},
        )
        # If no integer incumbent is found, produce a prediction by rounding
        # the LP relaxation independently at each site.
        if result.x is None:
            relaxed = milp(
                objective,
                integrality=0,
                bounds=Bounds(0, 1),
                constraints=LinearConstraint(matrix, lower, upper),
                options={"time_limit": 15},
            )
            if relaxed.x is None:
                return cost.argmin(axis=1) + 1, "no incumbent, no LP, site costs only"
            return relaxed.x[: n * k].reshape(n, k).argmax(
                axis=1
            ) + 1, "no incumbent, rounded LP"

        a = np.rint(result.x).astype(int)
        assert np.all((matrix @ a >= lower) & (matrix @ a <= upper))
        return a[: n * k].reshape(n, k).argmax(axis=1) + 1, (
            "MILP optimal" if result.success else "MILP incumbent only"
        )

    return fit


def features(tile):
    rgb = cv2.cvtColor(tile, cv2.COLOR_BGR2LAB).astype(float)
    gray = cv2.cvtColor(tile, cv2.COLOR_BGR2GRAY)
    y, x = np.indices(gray.shape)
    radius = np.hypot(y - 240, x - 240)
    edge = (
        cv2.Sobel(gray, cv2.CV_32F, 1, 0) ** 2 + cv2.Sobel(gray, cv2.CV_32F, 0, 1) ** 2
    )
    f = []
    for a in range(0, 180, 15):
        mask = (a <= radius) & (radius < a + 15)
        f.extend(rgb[mask].mean(axis=0))
        f.extend(rgb[mask].std(axis=0))
        f.append(np.sqrt(edge[mask].mean()))
    return np.asarray(f)


def visual_costs():
    # Favor the baseline by *giving it* the withheld sheet-to-row key.
    key = json.loads(Path("authoring/source_map.json").read_text())
    order = [key["guide_categories"].index(i) + 1 for i in key["ledger_categories"]]
    reference = []
    for g in order:
        sheet = cv2.imread(str(assets / f"g{g:02d}.jpg"))
        for v in (0, 480):
            for u in (0, 480, 960):
                reference.append(features(sheet[v : v + 480, u : u + 480]))
    obs = []
    for f, x, y in sites:
        pic = cv2.imread(str(assets / f"f{f:03d}.jpg"))
        obs.append(features(cv2.getRectSubPix(pic, (480, 480), (float(x), float(y)))))
    ref = np.asarray(reference)
    scale = ref.std(axis=0).clip(min=1.0e-6)
    dist = cdist(obs / scale, ref / scale).reshape(n, k, 6)
    for count in [1, 3, 6]:
        yield f"nearest_{count}", np.sort(dist, axis=2)[:, :, :count].mean(axis=2)


def run():
    fit = make_model()
    output = {}
    # The image-free controls use no withheld information.
    output["prompt"] = (np.ones(n, dtype=int), None)
    output["metadata"] = fit(np.zeros((n, k)))
    for name, cost in visual_costs():
        output[name + "_only"] = (np.argmin(cost, axis=1) + 1, None)
        output[name + "_constrained"] = fit(cost)
    truth = np.asarray(json.loads(Path("tests/gt.json").read_text())["rows"])
    for name, (pred, optimal) in output.items():
        print(
            name,
            int((pred == truth).sum()),
            "/",
            n,
            optimal or "unconstrained",
            flush=True,
        )
        if name in ("metadata", "prompt"):
            print(json.dumps({"rows": pred.tolist()}))


if __name__ == "__main__":
    run()
