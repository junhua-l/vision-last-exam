# Collating historical kana on reversible cards

This exercise combines [Kuzushiji-49](https://github.com/rois-codh/kmnist) recognition and [document fragment reconstruction](https://github.com/thiagopx/deeprec-pr20). Each circular index has its own unknown vocabulary. Even after deciding that two strokes represent the same class, an archivist must decide which one starts a card. The two examples of each class come from different test images. A pixel seam cannot join them. The indices and the random half turns are constructed. They have no linguistic or historical ordering interpretation.

All 2,068 crops are distinct native 28 by 28 images. Training images supply the 196 examples on the plates. The other 1,872 images come from the official test set. Labels come from the published annotations. See [NOTICE](../NOTICE) for attribution, modifications and share-alike terms. AI assistants helped with design, programming, curation and evaluation. The results are computational. Independent human review is pending.

## Rebuild and verify

Use Python 3.12 with NumPy 2.2.6, SciPy 1.15.3 and opencv-python-headless 4.12.0.88 on Linux for the byte comparison. From a disposable copy of the task, run the following commands. Only the source downloads need network access.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
data=$(mktemp -d)
for part in train test; do
    for kind in imgs labels; do
        f=k49-$part-$kind.npz
        curl -fLsS "https://codh.rois.ac.jp/kmnist/dataset/k49/$f" -o "$data/$f"
    done
done
python authoring/rebuild.py "$data"
python authoring/check.py
python authoring/screen.py "$data"
```

The first script verifies the four SHA-256 values. It draws four training images per class, takes the pairs of test indices recorded in sources.json and retrieves the source labels for both slots. A card points to the only card in its row whose first class matches its second. The builder checks that every inventory induces one directed cycle. It then draws independent half turns, renders each complete card and writes the corresponding orientation bits to the key. It replaces the eight PNGs, format.json and tests/gt.json. Source indices, seed, answer key and curation scripts are absent from the solving environment. Under uniform shuffling, guessing a single directed cycle has probability 1/25! before classes or turns are considered.

## Instance selection

The optional screen.py script reproduces the selection. This is a curated challenge with a demonstrated solution. Its accuracy cannot be extrapolated to arbitrary Kuzushiji-49 samples.

The atlas contains four training examples per class. We sampled up to 600 test examples per class. For a given crop let s denote its upright score for the source class, m the difference between s and the highest other upright class score, and d the largest upside-down score minus s. We form pairs using the following pools.

| Pool | s | m | d |
| --- | --- | --- | --- |
| A | [0.105, 0.29) | [−0.14, 0.045) | < 0.06 |
| B | [0.135, 0.36) | [−0.025, 0.135) | < 0.015 |
| C | [0.245, 0.68) | > 0.125 | < −0.05 |

Pairs consist of different images of a single class. Summing the two upright score vectors must put the source class ahead of the runner-up by more than 0.08. Starting with A and B, we try adding one class at a time in random order, assigning the two examples randomly to their roles. After accepting 12 classes or making 55 attempts, remaining pairs are drawn from A and C. We keep an addition only when the coupled assignment with known orientations still matches all selected pairs under the penalty described below. A crop cannot reappear in another index.

We shuffle the 26 selected classes and try random cyclic orders. Each row must have at least 12 isolated glyph errors with known orientation, one or more local orientation errors and at least two link errors after fixing turns locally. The correct turn with the correct classes must beat the opposite turn applied to the same classes by at least 0.05 per card. We subtract 0.014 from the score of each correct oriented glyph. The joint search must still recover the answers within 160 search nodes. This search limit applies only to curation. The manifest fixes every crop independently of numerical variation on regeneration.

## Public-input solution

1. The solver builds two scales of normalized oriented gradient histograms and one lower-resolution intensity feature for each example. It fits a regularized Gaussian kernel classifier on the supplied atlas. For each card it computes a score for every slot and class under each possible turn.
2. For fixed turns, maximize the joint score of both slots with a square assignment. Rows represent card tops and classes. Columns represent classes and card bottoms. A top can take a class, and a class row can take a bottom. Connecting a class to its own copy at zero gain marks it unused. Thus active classes appear exactly once on each side. An assigned bottom points to the card with that assigned top class.
3. For undecided cards, taking the larger of the two turn scores separately for each slot and class gives an upper bound. Keeping the assignments and choosing the better whole-card turn for each card gives a feasible score for the assignment problem. Branch on the card with the largest inconsistency, fixing it to each possible turn. Prune when the upper bound cannot improve the incumbent. This search allows multiple cycles. On the selected data the optimum in every row already forms one cycle.
4. The solution reads only pixels. The independent diagnostic check.py uses the answer key afterward. Across 36 rows, isolated classification at known orientation makes 588 errors. Selecting turns locally gets 56 turns wrong. Even joint assignment at those turns misses 207 links and 124 first classes. Joint recovery finds all 936 cards. With the correct oriented glyph scores penalized as above, every row still recovers the original records. A competing assignment that changes m oriented slot labels would gain 0.014 m relative to the recorded solution under this perturbation. This is a stability check for the fitted score, not proof that all other recognizers or readers will agree.

The verifier requires the source class IDs, links and turns exactly. It also reports the number of complete cards and complete inventories. Reviewing all three counts helps distinguish an isolated transcription difference from widespread assembly errors.
