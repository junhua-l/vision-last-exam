# Honey census audit

## Source records

[SmartBeeKeep, Zenodo 10017809](https://doi.org/10.5281/zenodo.10017809) provides 85 validation fields and 1,404 training fields. The authors describe microscope identification against reference slides from the accredited Laboratory of Apiculture of Aristotle University of Thessaloniki. The unit here is the deposited taxonomic category, which can represent a family, genus or species. Every label uses the COCO annotation's `category_id`. The enclosing folder name is unreliable for individual grains in mixed fields.

The primary panel uses **all 153 annotations on all 85 validation fields**. The second panel adds **all 336 annotations on 256 held-out training fields**. These were sampled without replacement using a fixed seed from the training fields left after reserving the gallery images and requiring at least five pixels of clearance from the borders for each annotated box. This selection only uses image IDs and the deposited box geometry. Neither a solver nor a visual quality estimate selected the targets.

The pooled census contains 489 objects across 341 fields. Of the 81 multi-target fields, 15 include more than one annotated taxon. This is a census of the indexed targets only. The source also contains unmarked grains.

The gallery uses six training images per category. A fixed seed samples distinct field IDs whose first eligible object of that category has at least eight pixels of clearance from the border. The survey fields and gallery fields are disjoint. The original validation fields share no byte-identical files with the training set. The 358 selected training fields also have distinct file hashes. The source does not establish independence at the slide or honey-lot level.

## Rebuild

Download `Pollen_grains_in_honey_17_classes.zip` from the record above. The SHA-256 check in `rebuild.py` pins the original archive. With Python 3.12 and Pillow 11.3.0, run from the task root.

```sh
out=$(mktemp -d)
python authoring/rebuild.py /path/to/Pollen_grains_in_honey_17_classes.zip "$out"
diff -qr environment/assets "$out/environment/assets"
diff tests/gt.json "$out/tests/gt.json"
diff authoring/source_map.json "$out/authoring/source_map.json"
```

The rebuild shuffles the validation fields and the eligible training fields separately, then appends the training extension. Within each field it sorts sites by rounded centre y, then x. It recompresses survey fields at JPEG quality 90 while retaining the native resolution and stores the gallery sheets at quality 95. It uses separate random streams for field order, gallery order and ledger order. The anonymous rows and peak counts are deterministic summaries of the original annotation categories. The file `source_map.json` links the sites to the original image and annotation IDs, the gallery tiles to their training records and the ledger rows to their deposited categories. This file stays outside the image.

Earlier pilots used only the validation set. They showed that two position marginals alone do not resolve some similar grains, and that a frontier model recovered almost the entire smaller survey. This version pools distributions across both panels. Four strips per camera axis preserve coarse stage position. An intermediate 12 × 12 filing grid allowed GPT-6.3 Astra xhigh to recover 489/489. The final 4 × 4 grid pools more views per bin, keeping the photographs, order, categories and three other inputs (camera strips, sites and peaks) unchanged. These counts cover the whole survey without revealing the joint location or the contact sheet of any taxon. Each field also records its largest within-field count. This common rule allows checks of weak single-grain reads against counts elsewhere in the collection.

## Review aids

Run `python authoring/inspect_sites.py /tmp/honey-review` with Pillow, NumPy and SciPy. The 31 numbered review pages cover every site in input order. Extra panels in `ties.jpg` and `exchange.jpg` show tally-preserving alternatives and a blind failure. Yellow edge marks identify the centre without covering the object. `similar.jpg` groups difficult cases. The code reads the public pixels, the public register and the visual transcript under `solution/`. The [derivation](../solution/derivation.md) explains the interpretation and the conditional uniqueness test.

In this task the necessary visual operation is grouping objects in real mixed fields while **simultaneously recovering the correspondence between an anonymous calibration bank and unlabelled census rows**. No sheet gives a row label. The spatial and filing distributions can resolve an uncertain field using observations from other fields. This differs from single-grain classification against named exemplars, including the POLEN23E task in [PR 315](https://github.com/vision-last-exam/vision-last-exam/pull/315). The source, target and inference chain differ.

## Shortcut checks

Hold every multi-target field fixed. Among the 260 single-target fields, exchange assignments only between fields sharing exactly the same vertical strip, horizontal strip, filing column and filing row. This preserves all tallies and every field maximum. The product of the within-bin multinomial coefficients is approximately **4.05 × 10⁵⁸**. This lower bound counts compatible assignments even with every multi-target field supplied free. It is a combinatorial check. It makes no assumption about the natural distribution of pollen in honey.

The independent `authoring/benchmark.py` optimizes the metadata constraints directly and also runs colour, radial texture and gradient baselines with the hidden sheet-to-row correspondence supplied to the visual controls. Run from the task root with the container libraries. The controls allow each integer program 15 seconds. When no integer incumbent is available, the script solves a linear relaxation for up to 15 seconds and takes the largest weight at each site. Such a vector may violate the tallies. If the relaxation is unavailable, the script falls back to the lowest-cost row at each site. The script reports these cases separately. Differences in wall time and solver version can affect these controls.

One local run of the controls produced the following site counts. All eight outputs scored zero under the exact rule.

| Predictor | Correct sites out of 489 | Optimization status |
|---|---:|---|
| Constant row | 25 | No optimization |
| Metadata only | 73 | Integer optimum |
| Closest reference | 307 | Independent |
| Closest reference with tallies | 369 | No integer incumbent, rounded LP |
| Closest three per guide | 303 | Independent |
| Closest three with tallies | 378 | No integer incumbent, rounded LP |
| All six per guide | 267 | Independent |
| All six with tallies | 367 | No integer incumbent, rounded LP |

These visual controls have the withheld correspondence. The constrained visual runs reached their time limit without an integer solution. The rounded results describe that limited baseline only. The metadata run optimized a zero objective and returned one feasible assignment.

## Dependence on the visual reading

The observations were prepared with source access. A coarse family-level pass was insufficient after the filing grid changed. A second pass compared the disputed families to the public sheets, retaining multiple candidates wherever practical. The 91 more detailed readings and the supporting examples appear in the [derivation](../solution/derivation.md). The choice of alternatives is an author judgment. The independent expert categories alone supply the key.

Run `python authoring/sensitivity.py`. It expands each of those 91 readings back to a broad family, with a budget allowing **any one** of them to take an additional option. This leaves 1,013 potential edges. Under this budget, minimizing agreement still returns 506/506. This check does not establish robustness to two simultaneous mistakes. For example, reassigning sites 208, 263, 294 and 386 from g10, g08, g08 and g10 to the opposite sheets passes the counts if the rim at 208 and the rounded outline at 294 are both ignored. Inspect the cleft on the right of 208 and the smooth, blunt corners of 294.

The visual transcript is a worked reading of this fixed collection. Blind evaluation uses only the public materials. A reviewer should examine it against the gallery before accepting the uniqueness claim.
