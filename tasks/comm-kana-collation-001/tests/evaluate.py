from pathlib import Path
import json
import os
import stat
from decimal import Decimal

tests = Path(__file__).resolve().parent
wd = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
logs = Path(os.environ.get("VLE_LOG_DIR", "/logs/verifier"))


def fields(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate field")
        result[k] = v
    return result


def invalid(_):
    raise ValueError("nonfinite")


def validate(pred, ref):
    if type(ref) is list:
        if type(pred) is not list or len(ref) != len(pred):
            raise ValueError("list length or type")
        for x, y in zip(pred, ref):
            validate(x, y)
    elif type(ref) is dict:
        if type(pred) is not dict or pred.keys() != ref.keys():
            raise ValueError("key mismatch")
        for k in ref:
            validate(pred[k], ref[k])
    elif type(ref) is int:
        if type(pred) is not int:
            raise ValueError("integer expected")


def read_prediction():
    # Read only a regular submission in the shared workspace.
    path = wd / "answer.json"
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("regular file expected")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("regular file expected")
        src = f.read(65537)
    if len(src) > 65536:
        raise ValueError("too large")
    return json.loads(
        src.decode("utf8"),
        object_pairs_hook=fields,
        parse_constant=invalid,
        parse_float=Decimal,
    )


def matches(a, b):
    if type(a) is list:
        return sum(matches(x, y) for x, y in zip(a, b))
    return int(a == b)


def score(pred, gt):
    metrics = {k + "_correct": matches(pred[k], gt[k]) for k in gt}
    rows = [
        sum(all(pred[k][r][j] == gt[k][r][j] for k in gt) for j in range(len(row)))
        for r, row in enumerate(gt["first"])
    ]
    metrics["exact_cards"] = sum(rows)
    metrics["exact_inventories"] = sum(
        count == len(row) for row, count in zip(gt["first"], rows)
    )
    return pred == gt, metrics


def main():
    logs.mkdir(parents=True, exist_ok=True)
    truth = json.loads((tests / "gt.json").read_text(), parse_float=Decimal)
    try:
        obj = read_prediction()
        validate(obj, truth)
        ok, metrics = score(obj, truth)
    except (
        ArithmeticError,
        ValueError,
        TypeError,
        OSError,
        RecursionError,
        MemoryError,
    ) as exc:
        ok, metrics = False, {"error": type(exc).__name__}
    result = {"reward": int(ok), "metrics": metrics}
    (logs / "report.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    (logs / "reward.txt").write_text(str(int(ok)) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
