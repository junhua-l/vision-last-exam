"""Rebuild with the four verified official files in the argument directory."""

import numpy as np
from pathlib import Path
import hashlib, cv2, os, json, sys

base = Path(__file__).resolve().parents[1]
dest = base / "environment/assets"
files = {
    "k49-test-labels.npz": "299be30ea32c2cc69318f5a5a579ffbffb0a6a1ccff134fb0ca834cd525ad6af",
    "k49-train-labels.npz": "fbfef4750ce9aa70b6072f0bca7daa9e80e2d79b379d5ae923265a63396260e4",
    "k49-test-imgs.npz": "1de2476bb29ed1a12a2424e6724349f7519f6f39d112848aea6aa9c21eeaf594",
    "k49-train-imgs.npz": "1c42adc463ed8efe598cf002f6ecafbca6d8c38f0551f7a35e0b23755fca1c8d",
}


def load(s):
    p = Path(sys.argv[1]) / s
    assert hashlib.sha256(p.read_bytes()).hexdigest() == files[s]
    return np.load(p)["arr_0"]


def write(name, image):
    assert cv2.imwrite(str(dest / name), image)


def tile(tiles):
    rows, cols = tiles.shape[:2]
    return tiles.transpose(0, 2, 1, 3).reshape(rows * 28, cols * 28)


def main():
    labels, classes, test, train = map(load, files)
    g = np.random.default_rng(24160318)
    refs = np.array([g.choice(np.where(classes == k)[0], 4, False) for k in range(49)])
    for j in range(7):
        write(
            f"atlas{j}.png",
            tile(train[refs[7 * j : 7 * j + 7]].reshape(7, 4, 28, 28)),
        )
    ids = np.array(json.loads((base / "authoring/sources.json").read_text()))
    b, n, h = ids.shape
    assert n == 26 and h == 2 and len(np.unique(ids)) == ids.size
    assert (
        len(
            set(
                x.tobytes()
                for x in np.concatenate([test[ids.ravel()], train[refs.ravel()]])
            )
        )
        == ids.size + refs.size
    )
    word = labels[ids]
    order = []
    for row in word:
        heads = {int(x[0]): i for i, x in enumerate(row)}
        assert len(heads) == n
        succ = [heads[int(x[1])] for x in row]
        chain = [0]
        for _ in range(n - 1):
            chain.append(succ[chain[-1]])
        assert set(chain) == set(range(n)) and succ[chain[-1]] == 0
        order.append(succ)
    # Rotate the entire card after assembling the two independent renditions.
    turn = np.random.default_rng(4310863).integers(0, 2, size=(b, n))
    displayed = test[ids].copy()
    use = turn.astype(bool)
    displayed[use] = displayed[use][:, ::-1, ::-1, ::-1]
    truth = dict(next=order, first=word[:, :, 0].tolist(), turn=turn.tolist())
    write(
        "excerpts.png",
        tile(displayed.transpose(0, 2, 1, 3, 4).reshape(b * h, n, 28, 28)),
    )
    (dest / "format.json").write_text(
        json.dumps(
            dict(
                size=28,
                classes=49,
                per_class=4,
                atlas_columns=4,
                rotations_degrees=[0, 180],
                columns=n,
                rows=b,
                depth=h,
            )
        )
        + "\n"
    )
    (base / "tests/gt.json").write_text(json.dumps(truth) + "\n")
    for file in dest.iterdir():
        file.chmod(0o644)
        os.utime(file, (946684800,) * 2)


if __name__ == "__main__":
    main()
