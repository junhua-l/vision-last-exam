"""Rebuild a selected audit from the original public EuroSAT archive."""

from pathlib import Path
from zipfile import ZipFile
import hashlib, json, os, sys
import cv2
import numpy as np

BASE = Path(__file__).resolve().parents[1]
ASSETS = BASE / "environment/assets"
CLASSES = [
    "AnnualCrop",
    "Forest",
    "HerbaceousVegetation",
    "Highway",
    "Industrial",
    "Pasture",
    "PermanentCrop",
    "Residential",
    "River",
    "SeaLake",
]
DIGEST = "b4f5b234ecb7d7ff9c6cddb046543b4717c53fd6e9815be6c0e80cc614f51b90"


def paths(z):
    rng = np.random.default_rng(38109234)
    return np.stack(
        [
            rng.choice(
                sorted(
                    x
                    for x in z.namelist()
                    if x.endswith(".jpg") and x.split("/")[1] == cl
                ),
                1200,
                replace=False,
            )
            for cl in CLASSES
        ]
    )


def decode(z, path):
    pic = cv2.imdecode(np.frombuffer(z.read(path), np.uint8), cv2.IMREAD_COLOR)
    assert pic.shape == (64, 64, 3)
    return pic


def panel(x):
    h, w, a, b, c = x.shape
    return x.transpose(0, 2, 1, 3, 4).reshape(h * a, w * b, c)


def main(archive):
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == DIGEST
    z = ZipFile(archive)
    names = paths(z)
    selected = json.loads((BASE / "authoring/selection.json").read_text())
    rng = np.random.default_rng(7650193126)
    hashes = set()

    def tile(path):
        pic = decode(z, path)
        digest = hashlib.sha256(pic.tobytes()).digest()
        assert digest not in hashes
        hashes.add(digest)
        return pic

    assets = {}
    for k, row in enumerate(names):
        assets[f"atlas{k}.png"] = panel(
            np.stack([tile(p) for p in row[:200]]).reshape(10, 20, 64, 64, 3)
        )
    left, right, labels = [], [], []
    for batch in selected:
        classes, offsets = np.asarray(batch).T
        images = np.stack([tile(p) for p in names[classes, 400 + offsets]])
        # Shuffle each channel independently. Storage direction bits pertain
        # to east slots after shuffling. Labels are read back in west order.
        a, b = rng.permutation(20), rng.permutation(20)
        flips = rng.integers(0, 2, size=20)
        west, east = images[a, :, :32], images[b, :, 32:]
        east[flips == 1] = east[flips == 1, ::-1]
        left.append(west)
        right.append(east)
        matches = np.argsort(b)[a]
        labels.append(np.stack([matches, flips[matches], classes[a]], axis=1).tolist())
    assets["west.png"] = panel(np.stack(left))
    assets["east.png"] = panel(np.stack(right))
    assets["classes.json"] = json.dumps(CLASSES) + "\n"
    for key, value in sorted(assets.items()):
        out = ASSETS / key
        if isinstance(value, str):
            out.write_text(value)
        else:
            assert cv2.imwrite(str(out), value, [cv2.IMWRITE_PNG_COMPRESSION, 6])
        out.chmod(0o644)
        os.utime(out, (946684800, 946684800))
    (BASE / "tests/gt.json").write_text(json.dumps(dict(strips=labels)) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
