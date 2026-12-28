"""Read checksum-verified Fashion-MNIST and build all rack sheets and answer fields."""

import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "environment/assets"
files = {
    "t10k-images-idx3-ubyte.gz": "346e55b948d973a97e58d2351dde16a484bd415d4595297633bb08f03db6a073",
    "t10k-labels-idx1-ubyte.gz": "67da17c76eaffca5446c3361aaab5c3cd6d1c2608764d35dfb1850b086bf8dd5",
    "train-images-idx3-ubyte.gz": "3aede38d61863908ad78613f6a32ed271626dd12800ba2636569512369268a84",
    "train-labels-idx1-ubyte.gz": "a04f17134ac03560a47e3764e11b92fc97de4d1bfaf8ba1a3aa29af54cc90845",
}


def load(src):
    result = []
    for subset in ["train", "t10k"]:
        for part, offset in [("images-idx3", 16), ("labels-idx1", 8)]:
            name = f"{subset}-{part}-ubyte.gz"
            data = (Path(src) / name).read_bytes()
            assert hashlib.sha256(data).hexdigest() == files[name]
            a = np.frombuffer(gzip.decompress(data), dtype="u1", offset=offset)
            result.append(a.reshape(-1, 28, 28) if offset == 16 else a)
    return result


CODES = np.array([0, 2, 3, 4, 6])


def atlas(y):
    g = np.random.default_rng(71422903)
    return np.stack([g.choice(np.flatnonzero(y == i), 16, False) for i in CODES])


def infer(raw):
    freq = np.stack([(raw == k).sum(2) for k in CODES], axis=2)
    assert np.all(freq.max(2) == 2)
    category = CODES[freq.argmax(2)]
    assert all(len(set(row)) == 4 for row in category)
    slot = (category[:, :, None] != raw).argmax(2)
    i, j = np.indices(slot.shape)
    odd = raw[i, j, slot]
    origin = (odd[:, :, None] == category[:, None, :]).argmax(2)
    assert np.array_equal(category[i, origin], odd)
    assert (origin != j).all() and (np.sort(origin, axis=1) == np.arange(4)).all()
    return {
        "category": category.tolist(),
        "slot": slot.tolist(),
        "origin": origin.tolist(),
    }


def tile(name, crops):
    import cv2

    r, c = crops.shape[:2]
    file = assets / (name + ".png")
    assert cv2.imwrite(str(file), crops.transpose(0, 2, 1, 3).reshape(28 * r, 28 * c))
    file.chmod(0o644)
    os.utime(file, (946684800,) * 2)


def main():
    x, y, u, v = load(sys.argv[1])
    ids = np.array(json.loads((root / "authoring/sources.json").read_text()))
    assert ids.shape == (240, 4, 3) and len(np.unique(ids)) == ids.size
    ref = atlas(y)
    assert (
        len({i.tobytes() for i in [*x[ref.ravel()], *u[ids.ravel()]]})
        == ref.size + ids.size
    )
    key = infer(v[ids])
    for j in range(2):
        tile(f"guide{j}", x[ref[:, j * 8 : j * 8 + 8]])
    for j in range(3):
        tile(f"stock{j}", u[ids[j * 80 : (j + 1) * 80]].reshape(80, 12, 28, 28))
    (root / "tests/gt.json").write_text(json.dumps(key) + "\n")


if __name__ == "__main__":
    main()
