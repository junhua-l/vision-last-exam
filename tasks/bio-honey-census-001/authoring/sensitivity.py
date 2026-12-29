"""Allow any one fine visual cue to be replaced by its whole broad family."""

import json, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "solution"))
import reconcile as solver

assets = root / "environment/assets"
data = json.loads((assets / "survey.json").read_text())
sites = data["sites"]
words = solver.read_tags(sites)
normal = solver.alternatives(assets, sites, words)
family = {}
for coarse, fine in [
    ("beads", "fine spokes satin"),
    ("lobes", "clover scarlet round fans"),
    ("arches", "beak broad"),
    ("soft", "shield pearls rim"),
    ("seam", "halo"),
]:
    family.update({name: solver.KEY[coarse] for name in fine.split()})
loose = [
    sorted(set(opts).union(family.get(word, ()))) for word, opts in zip(words, normal)
]
print("Refinements", sum(w in family for w in words))
print("Sites with added options", sum(len(b) > len(a) for a, b in zip(normal, loose)))
recovered = solver.fit(data, normal, report=False)
assert recovered == solver.fit(data, loose, original=normal)
print("Allowing one exception keeps the unique assignment.")
