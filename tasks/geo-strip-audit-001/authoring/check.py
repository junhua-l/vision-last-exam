"""Compare every published field with its archive source and measure seam uniqueness."""

from pathlib import Path
import hashlib, json, sys, zipfile
from rebuild import ASSETS, BASE, CLASSES, DIGEST, paths, decode
import numpy as np
from scipy.spatial.distance import cdist

sys.path.insert(0, str(BASE / "solution"))
from invert import read, assign, compare


def margin(s):
    vals = s.max(axis=2)
    optimum = np.trace(vals)
    diff = np.inf
    for i in range(len(s)):
        tmp = vals.copy()
        tmp[i, i] = -1e6
        diff = min(diff, optimum - tmp[np.arange(len(s)), assign(tmp)].sum())
    return diff


def main(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST
    z = zipfile.ZipFile(archive)
    files = paths(z)
    assert json.loads((ASSETS / "classes.json").read_text()) == CLASSES
    sel = json.loads((BASE / "authoring/selection.json").read_text())
    key = np.array(json.loads((BASE / "tests/gt.json").read_text())["strips"])
    assert key.shape == (100, 20, 3) and np.all(
        np.sort(key[:, :, 0], axis=1) == np.arange(20)
    )
    assert np.isin(key[:, :, 1], [0, 1]).all()
    refs = np.stack(
        [read(ASSETS, f"atlas{i}.png", 64).reshape(-1, 64, 64, 3) for i in range(10)]
    )
    for images, names in zip(refs, files):
        for image, name in zip(images, names):
            assert np.array_equal(image, decode(z, name))
    west = read(ASSETS, "west.png", 32)
    east = read(ASSETS, "east.png", 32)[np.arange(len(key))[:, None], key[:, :, 0]]
    flip = key[:, :, 1] == 1
    east[flip] = east[flip, ::-1]
    scenes = np.concatenate([west, east], axis=3)
    for group, indices, labels in zip(scenes, sel, key):
        sources = {decode(z, files[c, 400 + i]).tobytes(): c for c, i in indices}
        for pic, triple in zip(group, labels):
            # Exact byte match, followed by the archive class of that file.
            assert sources.pop(pic.tobytes()) == triple[2]
        assert not sources
    print(
        "Source matches",
        len(key) * 20,
        "queries and",
        refs.shape[0] * refs.shape[1],
        "references",
    )
    a = refs.mean((2, 3)).reshape(-1, 3)
    b = scenes.mean((2, 3)).reshape(-1, 3)
    nearest = cdist(b, a).argmin(1) // refs.shape[1]
    print("Nearest mean RGB correct", np.sum(nearest == key[:, :, 2].ravel()))
    scores = [compare(x, y) for x, y in zip(west, east)]
    orientation = min(np.min(np.diagonal(s[:, :, 0] - s[:, :, 1])) for s in scores)
    assignment = min(map(margin, scores))
    print("Minimum direction and matching advantages", orientation, assignment)
    assert orientation > 0.095 and assignment > 0.30


if __name__ == "__main__":
    main(Path(sys.argv[1]))
