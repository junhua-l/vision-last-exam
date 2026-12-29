# Reuniting a bilateral collection

## Records and sample

[Adam Tofilski's collection](https://doi.org/10.5281/zenodo.23771396) has 699 photographs from 14 black garden ant colonies. Each source filename identifies colony, sex, individual within colony and side. The accompanying CSV records 13 homologous positions per wing. Those positions are also stored in the original image files. The public task uses decoded grey pixels only, resampled and written to fresh JPEGs, so none of the embedded marks survive.

Restrict the cohort to complete male pairs. All 14 pairs from colony 001 form the calibration set. All 90 pairs from colonies 002 through 006 form the survey, with 18, 19, 19, 16 and 18 pairs respectively. The choice of consecutive colonies keeps the compressed material small and the sex constant. No solver score or image-based quality screen selected specimens. A survey individual occurs in exactly two files. The two images of an individual and the measurement table are linked by the original identifiers. The grading key comes from these identifiers before any landmark matching.

Crops preserve tilt and acquisition scale. The midpoint between landmarks 2 and 10 is snapped to a 100-pixel grid only for framing. We retain a 2688 × 1728 window and downsample by two. Calibration points use this camera frame. The recorded differences use a separate frame in which the directed segment from landmark 2 to landmark 10 is horizontal and 480 pixels long. Each comparison keeps the Euclidean distance between the two registered positions, rounded to one pixel only after taking the norm. Exchanging the two photos leaves the entire record unchanged. The evaluator therefore accepts either internal order. The key retains the original left and right labels for provenance. Photograph order and record order are independently shuffled. Ordinary matching of similar wings gives no record index.

## Earlier pilots

The cohort is fixed across these pilots. GPT-6.3 Astra xhigh recovered 90/90 on a prealigned version with two-decimal measurements using traces of the native sampling lattice. We retained camera pose and changed to constant half-resolution scaling. With whole-pixel signed differences, Astra recovered 90/90 and GPT-6.1 Sol high recovered 73/90. With signed axial and absolute transverse displacements on a two-pixel grid, Astra recovered 90/90 and Sol recovered 55/90. These were ordered-pair tasks. A fourth pilot gave unsigned axial and transverse components on a two-pixel grid and ignored pair order. Astra recovered 90/90, Sol recovered 37/90. The present version supplies only the straight-line distance for each point. This is a scalar measure of asymmetry independent of the displacement direction. Only the final evaluation measures performance on these distance records. Its tests, reference and blind results are specific to that convention.

## Reproduction

The metadata and attribution are in [NOTICE](../NOTICE). Download the CSV and ZIP from Zenodo to a directory called `raw`. Run from the task root with Python 3.11 or 3.12, NumPy 2.2.6, OpenCV 4.12.0.88, SciPy 1.15.3 and Pillow 11.3.0. The first command verifies the archive and coordinate file against pinned checksums before building in an empty directory. The second script reads the original coordinates independently.

```sh
d=$(mktemp -d)
python authoring/rebuild.py raw "$d"
python authoring/check.py raw "$d/pixels.json"
diff -qr environment/assets "$d/environment/assets"
cmp solution/anchors.json "$d/solution/anchors.json"
cmp solution/readings.json "$d/solution/readings.json"
cmp tests/gt.json "$d/tests/gt.json"
cmp authoring/sources.json "$d/authoring/sources.json"
python authoring/controls.py
python authoring/photo_control.py "$d/pixels.json"
python authoring/sensitivity.py "$d/pixels.json"
```

The cross-check uses an explicit two-axis projection instead of complex division. It reconstructs all 90 links, checks all 28 calibrations and verifies 208 distinct image hashes. For each difference record it compares all 16,110 possible unordered pairs using the source coordinates. The largest correct residual in the 13-dimensional vector is 1.18809 pixels. The nearest wrong pair across all records is 3.32765 pixels away. These distances check the identities and rounding in the deposited measurements. They do not bound the error of an observer locating a faint vein.

## A worked visual solution

The executable combines a transcript of selected visual readings by the source investigator with runtime measurements from the photographic evidence. It was developed with access to the source. It does not contain a list of specimen identities, sides, record indices or mates. The task requires recovering those links. **The reference does not independently locate every point.** The following two files are outside the blind environment.

* `solution/anchors.json` contains the camera-frame readings for points 2 and 10, rounded to the nearest two displayed pixels. These are used to put each photograph in the measurement frame. The corresponding published distances are zero by construction.
* `solution/readings.json` records the source readings for a subset of the other landmarks. Each row corresponds to a single photograph and contains triples of landmark number and two offsets. Register the investigator's readings using the two rounded anchors, subtract the mean calibration position for the same landmark and round the two coordinates to a two-pixel grid in registered space. The 981 resulting readings do not include any distances between wings.

The five points 1, 3, 4, 6 and 13 are read explicitly on every photo. These include the distal and trailing margins, the end of the dark patch, the fine branch before 5 and the upper junction near the long vein. For points 5, 7, 8, 9, 11 and 12 the three independent window sizes give candidate readings on every photo. The root mean square displacement about the three estimates' mean determines which additional points to inspect. A spread of at least two registered pixels flags 81 locations across 55 photos. These use the same two-pixel visual transcript. The other 999 locations are measured from the JPEGs in the executable. The selection of readings uses image agreement, with no comparison to the pairing key or model predictions. The choice of estimator was developed on this cohort. No photo or record was removed to fit it.

Run `python authoring/inspect_anchors.py /tmp/wing-pages`. Files named `page_*.jpg` show both pose points next to calibration examples. Files named `readings_*.jpg` reverse the relative coordinates into the public camera frames and show all 981 other readings. Amber rings identify the five fixed readings and turquoise rings identify the extra observations. The optional `pixels.json` output from the cross-check contains all 13 marks for separate visual inspection.

Use the 28 example images to find these junctions. At point 2 the sloping vein from point 5 meets the edge of the dark patch near the upper margin. At point 10 the short vein to 11 leaves the much longer vein running toward the wing base. Follow the departing branch, especially where dirt creates a false dark point. In w080 look just above the dark speck near (601,350), where the thin slanted vein meets the broad grey patch. In w024 the branch toward point 11 leaves the long vein to the right of the apparent darkening near (1062,469).

The two fixed landmarks supply no recorded displacement. The other 11 have distinct roles. Inspect the distal termination at 1, the polygon with vertices 7, 8, 9 and 12, the short cross-vein ending at 11 and the turn in the hind margin at 13. Dirt and air bubbles can resemble a vein junction in a small window, and a wide window can respond to a neighboring structure.

The reference registers the photographs on the two anchors and estimates the six interior landmarks from the calibration photographs at three patch widths. Each measurement uses normalized cross-correlation around the calibration mean with a quadratic penalty on distance. A common bias in the target centre cancels when subtracting one wing from another. For each combination of a record and a candidate pair, the solver computes the norm of the displacement at each landmark. For a scalar distance error d, it accumulates log(1 + d²/(16 + 1/12)). The four-pixel scale limits the influence of a large error at a weak terminal. The small extra variance corresponds to a one-pixel rounding interval. It is a parameter of the estimator. Grading uses exact specimen identities only.

The optimization has one column for each possible triple. Each record must be used once. Each photograph must occur once across all pairs. The reference first solves over low-cost columns and adds alternatives with negative reduced cost. It then computes a price for each record and photograph such that their sum equals the cost of each selected triple and is strictly lower than the cost of every other triple. Every feasible assignment has the same total price. Any change incurs positive excess cost, proving uniqueness under this visual score. This check covers all 1,449,900 triples, including those omitted from the initial optimization. It does not assert that every visual estimator has the same optimum.

For example, record 66 reports a distance of 10 at landmark 7 and 6 at 12. Its independent minimum uses w087 and w090, which belong to records 27 and 48. w080 and w023 are the source pair for 66. Check the left wall of the central cell and its lower vertex. The reference ranks this pair 36th locally. Other records account for the alternatives.

## Ablations and limitations

A separate control in `authoring/photo_control.py` starts with the public photographs and 28 sets of calibration points. It searches for the two pose junctions at several orientations and scales, registers the wings and matches templates for the other 11 points at three widths. The median estimates in the original camera frames are within five pixels of 1,944 out of 2,340 source positions and within ten pixels of 2,241. Point 1 at the tip is the least stable at the 90th percentile, with a 33.75 pixel error. The independent and greedy comparisons each recover 4 of 90 exact pairs, with 95 distinct photos in the independent result. The key and original locations are used only after measurement to report accuracy. This is a simple baseline, without the source measurements. It gives no bound on the accuracy of more sophisticated estimators.

The following controls use the two pose points and 981 additional readings. Each independent minimum uses only one record. The greedy control processes triples in increasing cost order, skipping any used record or photograph. The last column counts how many distinct photographs appear in the independent choices.

| Patch width | Independent exact pairs | Greedy exact pairs | Distinct photos |
|---|---:|---:|---:|
| 25 | 48 | 61 | 120 |
| 49 | 72 | 74 | 154 |
| 75 | 71 | 79 | 150 |
| 99 | 60 | 64 | 134 |
| Mean cost over 49, 75, 99 | 74 | 74 | 156 |

With that same transcript the multiscale LP reaches 90/90 with total cost 162.1649. Its prices certify positive reduced cost for every unused triple. One run gave a minimum of 0.12587. Different valid prices may yield different positive bounds.

Two ablations remove all runtime photo estimates. Filling untranscribed locations with mean calibration positions yields only 13/90 independent minima. Comparing only the transcribed locations common to both candidates gives 38/90. Neither control produced an integral certificate. The independent key comes from the source filenames.

The sensitivity script also repeats image registration and measurement with the source readings snapped to one-, two-, three- and four-pixel grids. It keeps the list of transcribed sites fixed. The independent scores were respectively 79, 74, 56 and 38 out of 90. On the first two grids the assignment recovers all 90 pairs. On the last two grids the relaxation gives no integral certificate. This test measures the effect of re-quantizing the same readings. It does not model arbitrary annotation errors or establish repeatability across independent observers. A reviewer should inspect the calibration and transcribed points before relying on the assignment proof.

Both an answer using consecutive photo numbers and one assigning consecutive numbers to records sorted by displacement norm score 0/90. With uniformly shuffled labels, guessing even one unordered pair succeeds with probability 1/16,110.

[PR 7](https://github.com/vision-last-exam/vision-last-exam/pull/7) traces the vascular network in a leaf. This problem instead tests correspondence of homologous points across real individuals, bilateral differencing and simultaneous reconstruction of the specimen identities. No vein masks or branching graphs are graded.
