# Auditing a misrouted clothing inventory

**Revision 0.4.1.** The [slot audit](slot-audit.md) compares racks 90, 94, 65 and similar cases, with before/after crops and an independent guide-only check. The [blind trial records](blind/README.md) identify the inputs for each run.

[Zalando Research's Fashion-MNIST](https://github.com/zalandoresearch/fashion-mnist) supplies the native product pixels and catalog category IDs. The two guides contain 80 training images. The inventory contains 2,880 distinct test images. We constructed the racks and simulated the sorting faults. See [NOTICE](../NOTICE) for the source and MIT terms. AI assistants helped with design, selection, programming, evaluation and writing. The authoring notes include the changes made during review.

## Source of the answer

The 240 racks have disjoint products. On each rack, four categories occur three times apiece. In each bin the majority label is the original category and the minority label identifies the unique misplaced position. Its category is the majority label of exactly one other bin, which fixes the source of that item. The result is unique given the catalog labels. In 52 racks the route is two separate swaps and in 188 it is a directed four-cycle. Some styles are visually similar at the native resolution. A source label need not coincide with everyone's visual impression of an individual garment.

## Reproduction

Run these commands from the root of a disposable task copy. The builder overwrites the PNGs and grading key. Authoring used Python 3.12, NumPy 2.2.6, SciPy 1.15.3 and opencv-python-headless 4.12.0.88 on Linux. Only the source downloads require a network connection.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
src=$(mktemp -d)
for f in train-images-idx3-ubyte train-labels-idx1-ubyte t10k-images-idx3-ubyte t10k-labels-idx1-ubyte
do
  curl -fsSL "https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/$f.gz" -o "$src/$f.gz"
done
python -B authoring/rebuild.py "$src"
python -B authoring/check.py "$src" "$src/slot_scores.csv"
python -B authoring/select_racks.py "$src"
python -B authoring/audit.py "$src"
```

The builder checks the four gzip hashes, reads the test indices in `sources.json` and derives the key from the original labels. The check script verifies all pixels, labels and joint score margins. The selection script reproduces the initial randomized instance and checks the explicit substitutions in [replacements.csv](replacements.csv), including both source labels. The audit compares both versions. Without arguments it only checks the revised inventory and needs no downloads.

To add the external training-split comparison, run `python -B authoring/auxiliary.py "$src" "$src/scores.npy"` in a separate Python 3.12 environment with NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0 and threadpoolctl. Then run `python -B authoring/audit.py "$src" "$src/scores.npy"` back in the authoring environment. The scores never enter the evaluation image.

## Visual solution

1. On each product, concatenate two normalized gradient descriptors and a reduced intensity image. Fit a Gaussian kernel ridge classifier to the 16 public examples per class. Use the five scores for each test image as additive evidence.
2. For any proposed bin category c and incoming category d, start with the sum of the three scores for c. Choosing a slot replaces its c score by its d score. The largest of these three gains gives the optimal slot for those two categories.
3. Enumerate the 120 ordered choices of four distinct categories and the nine permutations of source bins without fixed points. For each, the source category of each incoming product is known. Sum the four best bin scores in step 2 and select the highest total. This maximizes the score over all 120 × 9 × 81 = 87,480 legal answers per rack. A uniform random valid guess has probability 1 / 87,480 of matching one rack.

## Instance selection and limits

The following describes the original draw before the [review substitutions](slot-audit.md#selection-and-limits). We sampled 16 guide images per category without replacement. We drew candidates from test products whose source class scored at least 0.070 under the reference classifier. Each proposed rack used four random categories, three distinct products of each category, a random derangement and a random misplaced position in each bin. We retired every accepted product. Each rack had to have at least four errors when the classifier predicted individual product labels in isolation. In at least two bins per rack, grouping the pair of closest items in five-dimensional category score space would misidentify the odd item. We measured closeness by squared Euclidean distance.

As a conservative privacy precaution, we excluded three product IDs flagged in draft layouts. We also substituted three reserve racks for rows flagged by YuNet in a preliminary grid, before freezing the inputs. The IDs and replacements are explicit in the selection script. No pixels were edited.

During selection only, we subtracted 0.014 from each correct product score and required that the joint solution still match the source labels and routing. We also required success at penalty 0.008 with two other settings of the same classifier. Any competing valid solution must change at least one product label, so this test strictly favors competitors relative to the source assignment. We kept cases where the larger penalty of 0.052 changes the winner under the main classifier. The solution itself uses no labels for the inventory, no penalties and no external training data.

The revision retains the original categories, slots, routes and score protection at penalties 0.014 and 0.008. It prioritizes visible distinctions over the original per-rack difficulty filters. The minimum number of isolated errors per rack is now two, and the nearest-pair method can solve some racks. The larger 0.052 penalty now leaves 75 of 240 racks exact. It was only a selection filter for the initial draw.

Across the revised inventory the isolated classifier misses 928 of 2,880 labels. Inferring bins independently by the largest total category score and the weakest slot gives 320 category errors and 313 slot errors across 359 bins. The nearest-pair heuristic makes 434 slot errors. The joint solution gets all 960 bins right under all three kernel settings. Given the true categories and origins, the smallest default slot gap is about 0.05339. These are measurements on a curated instance.
