# Independent blind evaluations

Each model started in a fresh context. Its only task inputs were the prompt and public assets, checked against the input manifest inside a separate Docker container with no network or host mounts. Both agents had shell, Python, image inspection and up to 90 minutes. Web search was disabled. Each provided a single final submission and received no grading feedback. The host copied and graded each file without edits. Both saved answers reproduced their reports byte for byte on replay.

Docker requested two CPUs and 6 GiB per trial. The command wrapper also set two-CPU affinity and a 6 GiB address-space limit per process. The nested Docker runtime did not establish an independent aggregate memory bound. [Run metadata](trials.json) records the first and last command dispatch, the two file manifests, answer digests and software versions in Python, OpenCV, NumPy, SciPy and Pillow order.

## Replay both answers

Run in this task directory with the environment dependencies installed.

```sh
set -eu
sha256sum -c authoring/blind/inputs.sha256
sha256sum -c authoring/blind/grading.sha256
for run in authoring/blind/gpt-*; do
  work=$(mktemp -d)
  cp "$run/answer.json" "$work/"
  VLE_WORKSPACE_DIR="$work" VLE_LOG_DIR="$work" bash tests/test.sh
  cmp "$run/report.json" "$work/report.json"
done
```

## Results on the distance-only version

The grader accepts either order within each pair. Both answers contain 90 pairs using each of the 180 image numbers once. Both received reward 0. The table partitions all records by the original specimen of each submitted photograph.

| Outcome | Astra xhigh | Sol high |
|---|---:|---:|
| Correct record and pair | 61 | 18 |
| Pair intact, wrong record | 23 | 13 |
| One correct photograph | 1 | 2 |
| Two different individuals, neither belongs to this record | 5 | 57 |
| Total records | 90 | 90 |

All point numbers and record numbers below are one-based. Distances are measured in registered pixels, with landmark 2 at the origin and 10 at (480, 0). The two anchor distances are always zero. A mismatch means that the new distance computed on the **deposited source coordinates** of the proposed photographs rounds to a different integer from the public record. The verifier scores only identity.

### Astra

GPT-6.3 Astra xhigh reported using calibrated point matching, outlines, vein appearance and joint optimization. The submitted register has **61/90** correct records and 123/180 photos on the correct record. Of the 29 incorrect records, 23 received a complete pair belonging to another specimen. One retained a single correct photo, and five used two unrelated photos from other records. Ignoring record identity would raise the count to **84/90** intact pairs. This shows how much of the error comes from linking the photos to the measurements.

* **Record 77.** Astra used w023 and w080, the two wings of individual 002-M-09 from record 66. The source is individual 003-M-06, w120 and w065. Follow the terminal vein to the outer margin at point 1. In the registered views of w120 and w065 the ends lie on opposite sides of the reference line, at x = −386.08 and −413.92. Their distance is 27.86, rounding to the filed value 28. Both submitted ends lie near the line, giving 4.94. All eleven non-anchor distances disagree after rounding.
* **Record 29.** Here w042 and w130 come from two different specimens in records 14 and 79. The source pair is w114 and w030. At point 3, trace the lower edge of the thickened patch to the thinner vein. The measured separation is 12.24 for the original, matching 12, and 19.32 for the proposed pair. In w114 the transition is diffuse and the source reading should be checked against the calibration views. Ten of the eleven distances disagree.
* **Records 76 and 78.** An isolated exchange of whole pairs w017/w173 and w118/w140 preserves the bijection. At points 7, 8 and 13 both filed records say 2, 2 and 11. At 3 and 11 the source readings are 5.88 and 2.12 for 76 versus 0.11 and 6.34 for 78. These resolve the exchange under the investigator's readings.

Across all 29 wrong records, the median count of mismatching rounded distances was ten of eleven. The largest residual was at point 1 in 13 records and at point 3 in seven. These numbers use the original coordinates after scoring. They do not estimate the solver's own point locations or prove what caused its decisions.

[Individual links](gpt-6.3-astra-xhigh/differences.csv) · [Largest discrepancies](gpt-6.3-astra-xhigh/landmark_residuals.csv)

### Sol

GPT-6.1 Sol high reported calibration-guided point transfer, local filters and joint assignment. It recovered **18/90** complete records and 38/180 photos on the correct record. It retained 31 actual pairs, 13 of them on other records. Of the 59 remaining records, two retained one correct photograph, in records 56 and 83. The other 57 combined two individuals from elsewhere.

* **Record 75.** The original specimen 005-M-05 has w089 and w097. Look inside the dark outline at point 1. In w097 the thin line crossing the margin is offset from the meeting of the vein and the margin. Both true junctions have registered x near −398, and their separation is 9.30 for a filed value of 9. Sol joined w066 from record 1 and w098 from record 63. Their junctions differ in both coordinates, giving 71.59. At point 13 near the trailing edge their separation is 46.82 against 13. Ten of eleven measurements disagree.
* **Record 21.** The true w021/w025 were replaced by w179/w014 from records 15 and 69. The submitted distance of 4.98 at point 3 matches the stored 5, and 19.67 at 13 matches 20. At the lower corner of the polygon, point 12, the submitted distance is 9.48 against a filed 5. The original pair gives 5.36. Nine measurements disagree in total.
* **Record 76.** Sol filed w140/w118 here, the same pair chosen by Astra in reverse order. At point 3 the two source locations of this submitted pair are almost identical, giving 0.11 against the filed 6. The original w017 and w173 give 5.88. Follow the lower boundary of the patch in w118 above the dark loop.

The median mismatch count was ten of eleven, and the largest residual occurred at point 1 in 25 cases, at point 3 in 15 and at points 12 and 13 in seven each.

[Individual links](gpt-6.1-sol-high/differences.csv) · [Largest discrepancies](gpt-6.1-sol-high/landmark_residuals.csv)

### Common errors and review

The two solvers erred on 28 of the same records. Only two of those received identical unordered pairs from both models. Record 23 received w091/w102 from 58, with 1.21 at landmark 3 against a filed 7. Record 76 received the pair from 78 described above. On the 26 remaining shared errors, the submitted pairs differ.

From the task root run `python authoring/inspect_errors.py /tmp/compare` to see the four registered comparisons, two for each solver. Yellow circles indicate the source readings after registration. The four images in one row share one frame and scale. The [audit subset](examples.json) contains only coordinates needed for these panels. Supply the camera-frame export from [the independent projection check](../README.md) as a second argument to verify those coordinates. The raw photos and the 28 calibration views should also be inspected without overlays. This comparison was prepared with source access after grading. It does not constitute independent human relabeling.
