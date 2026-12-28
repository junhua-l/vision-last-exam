# Can the pixels identify a slot when the route is fixed?

The earlier instance had weak comparisons. We reproduced the reported 959/960 result at a second smoothing sigma of 1.1. On rack 65, bin 3 the correct position lost to another by 0.0292 in the reference scoring units. On rack 90, bin 2 all three earlier blind answers put the coat on the left. Both the left and right choices give the same route. The source labels alone cannot explain how to choose between them.

The revision keeps all 2,880 category labels in their original positions. Every source bin, home category and misplaced slot is unchanged. All crops below are native Fashion-MNIST test images enlarged by nearest neighbor. Indices start at zero.

![Three previous and revised bins, with the recorded positions highlighted](slots.png)

## A check by eye and by pixel width

Look for the transition from projecting short sleeves to the narrower torso. On each pixel row, measure the distance from the first to last pixel above 32 on the 0–255 scale, inclusive. Subtract the median width on rows 16–21 from that on rows 7–10. A large positive difference marks a silhouette that narrows below the sleeves. All 16 coat examples in guide row 3 give differences between −5 and −1 pixels. The checked short-sleeve shirt in `guide0.png` row 4, column 0 gives +7. Long-sleeve shirts can resemble coats, so this cue is local to these comparisons.

| Rack, bin | Original spans, upper minus lower (px) | Revised (px) | Visible distinction in the new bin |
| --- | --- | --- | --- |
| 90, 2 | −2, −2, −2 | +7.5, +8.5, −2 | In `stock1.png` row 10, columns 6–8, the left and middle shirts now end their sleeves high. Only the right coat stays wide down both sides. Its pixels are unchanged. |
| 94, 1 | −14.5, −2.5, −3.5 | −14.5, −2.5, +8 | In row 14, columns 3–5, the hooded and quilted coats keep their long sleeves. The new checked shirt at right narrows sharply. |
| 65, 3 | +0.5, +8.5, 0 | −3, +11, 0 | In `stock0.png` row 65, columns 9–11, the middle graphic top has short sleeves between two long-sleeve shirts. |

## Checking the entire inventory

From the task root run `python -B authoring/audit.py` with the task's NumPy, SciPy and OpenCV dependencies. This checks the revised images offline. The [reproduction steps](README.md#reproduction) also reconstruct the previous version and the optional external comparison.

The **conditional** test fixes a bin's home and incoming categories. Score each tile for the incoming category minus its score for the home category. The gap is the recorded tile's gain minus the largest alternative gain. Only a positive gap counts. The **end-to-end** test withholds the whole key and solves the rack before comparing all three fields.

| Method | Previous conditional slots | Revised conditional slots | Previous exact bins | Revised exact bins |
| --- | ---: | ---: | ---: | ---: |
| Guide-only linear SVM | 851 | 960 | 490 | 561 |
| Reference, sigma 1.0 | 953 | 960 | 937 | 960 |
| Reference, sigma 1.1 | 959 | 960 | 959 | 960 |
| Reference, sigma 1.15 | 960 | 960 | 960 | 960 |
| Reference, sigma 1.2 (default) | 960 | 960 | 960 | 960 |
| Reference, sigma 1.25 | 960 | 960 | 960 | 960 |
| Reference, sigma 1.3 | 958 | 960 | 953 | 960 |
| External training split, optional | 950 | 960 | 930 | 960 |

The linear SVM uses only the 80 supplied guides for training. It pools brightness, foreground occupancy and local contrast into three 14 × 14 maps. Its visual scores are independent of the reference gradient descriptors and kernel ridge fit. The end-to-end column uses the same route constraints for each scorer. The linear SVM still makes category and routing errors.

**Sensitivity after the substitutions were fixed.** Omitting one guide at a time and refitting the linear SVM, all seven bins pictured here gave the right slot in all 80 runs. Previously, racks 90, 94 and 65 did so in 78, 0 and 0 runs respectively. Across all 960 revised bins, 855 were correct in every omission and 960 in a strict majority. The 1.15 and 1.25 blur settings were also checked after selection.

![The four other bins with wrong slots across the earlier blind trials](related.png)

All three earlier trials missed the slot in six bins, including 90/2 and 94/1. At 98/0 the left printed top now sits beside two long-sleeve shirts. At 191/1 the short-sleeve shirt contrasts with two long-sleeve pullovers. At 206/2 the left coat has a prominent full-length center closure. At 227/2 replacing the left pullover leaves the middle padded coat as the clear outlier.

## Selection and limits

The [replacement manifest](replacements.csv) names each test image before and after the change. We screened all 960 bins, flagging 165 by the union of these criteria. Flags can overlap.

| Flag | Basis | Bins |
| --- | --- | ---: |
| `guide` | Guide SVM conditional gap below 0.10 | 121 |
| `external` | External classifier conditional gap below 1.0 in log scores | 18 |
| `consensus` | Slot missed by all three previous trials | 6 |
| `sigma` | Any field disagreed at sigma 1.0, 1.1 or 1.3 | 30 |
| `joint` | External classifier disagreed on any field after joint decoding | 30 |

We replaced 155 tiles in 149 flagged bins. Sixteen additional flags cleared when other bins on the same rack changed. One extra substitution at 91/0 removed a print flagged by a face detector (`print`). Altogether 156 of 2,880 tiles changed. The 80 guides, solver, verifier and grading key are byte-identical to the [previous commit](https://github.com/junhua-l/vision-last-exam/tree/8f7dbeec4ae0f081010968f198002aa417fb272d/tasks/ind-bin-swaps-001).

Each replacement came from a previously unused test image of the same class. Screening favored larger slot gaps and agreement across scorers, including an external class score of at least 0.80 for replacements. The optional external SVM uses 26,928 training images and 2,992 calibration images, excluding all guides. It shares the source taxonomy and some features with the reference method. This external evidence is for curation only. The task solver and blind agent have no access to it.

The full-guide and external checks helped select the revision. Their revised scores describe a curated instance and cannot estimate performance on unseen racks. The source labels still determine the key. These tests cannot establish unanimous human judgments about every garment.
