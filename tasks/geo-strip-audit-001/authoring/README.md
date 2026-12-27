# Recovering split EuroSAT records

This task combines the [EuroSAT](https://github.com/phelber/EuroSAT) land-cover recognition problem with [jigsaw context recovery](https://github.com/MehdiNoroozi/JigsawPuzzleSolver) (Noroozi and Favaro, ECCV 2016). The jigsaw paper motivates learning about a scene from the relationships between parts. All imagery and source classes here come from the EuroSAT RGB archive. See [NOTICE](../NOTICE) for attribution, licensing and changes.

Each west half of a scene identifies one record. Its companion must be found among twenty east strips, in one of two vertical scan directions. The restored scene can reveal road continuity, riverbanks, parcel boundaries and buildups that are difficult to interpret from either side alone. Each answer specifies the mate, orientation and archive class. A row contains between five and ten distinct classes in this instance. None of the class totals are needed to solve the task.

The archive labels apply to full Sentinel-2 chips covering approximately 640 m by 640 m. A chip can contain several types of land cover. The goal is to recover the specific archive annotations. These are not pixel-level ground surveys. The independent shuffles and reversal flags simulate a damaged archive and make no claim about how Sentinel-2 reads out imagery. The exercise was created with AI assistance and awaits human review.

## Provenance and generation

The source is the [EuroSAT RGB archive on Zenodo](https://zenodo.org/records/7711810). The authoring programs check the SHA-256 of the entire archive. The generator sorts the member names in each of the ten classes, then samples 1,200 distinct images per class with a fixed random generator. The first 200 in each class form the public reference atlas. The next 200 are reserved for an independent training split used during curation. The remaining 800 are query candidates. All offsets in `selection.json` refer to the last group and are paired with the original class ID.

For each retained set of twenty scenes, a separate random stream draws two permutations and twenty binary direction flags. The key uses the source class and recorded permutations and flags. Predictions from the classifiers never replace source labels. The exact decoded pixel arrays of all 4,000 published chips are distinct. No assertion about disjoint geography is made. Only the ten PNG atlases, two strip mosaics and `classes.json` enter the image. The files are written in alphabetical order with uniform modes and modification times.

## Reference solution and selection

The solver compares the two sides of each potential seam in both directions. It normalizes their mean absolute color difference by the amount of within-strip variation near that seam. A maximum-weight assignment recovers a one-to-one set of pairs. The solver reverses east-strip rows when required and learns a classifier from the 2,000 labeled reference chips. It describes color differences and measures gradient magnitude, local contrast and orientation coherence at four scales. Kernel ridge regression combines color and texture similarities. Each chip is classified independently of the others.

We curated cases with a constructive solution. The following screening rules are reproduced in `screen.py`.

1. The archive class must have a kernel regression score above the next class by more than 0.12. Its score must also be below 0.805 to favor less obvious cases. Scores are decision values, not probabilities.
2. A support vector machine trained on the separate 2,000-chip split must agree with the archive class. This model uses the same family of visual features, different feature scaling and a single Gaussian kernel. Agreement is an empirical check and does not imply statistical independence.
3. Shuffle the 2,036 eligible chips. Keep chips whose correct scan direction beats its reverse on the true seam by more than 0.095. Group the survivors into complete batches of twenty.
4. Keep batches whose correct matching beats every other pairing by more than 0.30 in summed seam score. To find the runner-up, forbid each true edge in turn and take the highest alternative score. Every different matching omits at least one true edge.

The final 100 batches contain 2,000 scenes. The smallest observed advantages, rounded down, were 0.4366 for pairing, 0.1173 for direction and 0.1201 for class. These margins demonstrate separation under the described method. The selection deliberately favors this classifier, so this task cannot estimate its generalization to EuroSAT at large. The authoritative labels are those of the original dataset.

## Checks

Use a disposable task copy. Rebuilding replaces its public assets and key. Authoring used Linux x86-64, Python 3.12, NumPy 2.2.6, SciPy 1.15.3 and opencv-python-headless 4.12.0.88. Matching builds are useful for byte comparisons. Only authoring requires the source archive. The optional full selection audit is more expensive than solving the published instance.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
archive="$(mktemp)"
curl -fL https://zenodo.org/records/7711810/files/EuroSAT_RGB.zip -o "$archive"
python authoring/rebuild.py "$archive"
python authoring/check.py "$archive"
python authoring/screen.py "$archive"
work="$(mktemp -d)"
cp environment/assets/* "$work/"
VLE_WORKSPACE_DIR="$work" bash solution/solve.sh
cmp "$work/answer.json" tests/gt.json
```

The source checker rejoins every published pair using its key, checks the complete decoded array against the source member and verifies its archive label. All 2,000 queries and all 2,000 references matched. Assigning the label of the nearest reference chip by mean RGB recovered only 766 classes even with perfect joins. The public-image solution recovered all 6,000 requested values. With only the text and even with the classes given away, a uniform guess for the companions and directions would succeed with probability (20! × 2²⁰) to the power −100.
