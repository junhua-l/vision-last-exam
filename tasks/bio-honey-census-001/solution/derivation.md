# Visual reading and reconstruction

The reference combines a visual reading of the fixed fields with measurements and an exact assignment. `observations.txt` records a short description for each centred object, in the order of the public sites. These are authored image observations. The executable uses these observations as input, so it does not claim automatic recognition on new images. Neither the observations nor the program contain the final ledger labels or the gallery-to-ledger permutation. The training and survey pixels used in the diameter calculation come from the public workspace.

The reference was developed with access to the source annotations. Review the readings independently using `python authoring/inspect_sites.py /tmp/honey-review`. The numbers below refer to **one-based site indices**. Camera pixels are useful within this survey, without assuming a conversion to micrometres.

## What to compare

| Reading | Visible cue and check sites | Candidate gallery sheets |
|---|---|---|
| giant | The spiny body covers most of the field, including a folded example at 6. Use the magnification correction on the gallery. | 05 |
| chambers | Rounded sacs share a common outline. Follow the interior dividing lines at 33 and 118. The number of lobes visible depends on focus. | 09 |
| crease | Incomplete central divisions at 117 or 133. Retain a creased single body as well as a cluster. | 07, 09, 13 |
| needle | Fine, long, well-separated pointed spines project beyond a near-circle at 4 and 103. | 16 |
| wedge | Stout triangular teeth and a wide sculpted outer band, sometimes folded. Compare 40 and 64. | 06, 16 |
| oval | Small, smooth, elliptical to nearly round, often with a double contour. Size calibration below. | 03, 07 |
| nick | A triangular body with nearly straight sides ending in distinct notches or pale corner openings. See 1, 28, 99 and 102. | 10 |
| soft, haze | Rounded or poorly resolved small triangle. Includes the faint object at 65, above and left of a large neighbour. | 08, 10, 17 |
| arches | Larger triangular body with bowed, thickened sides separated at the corners, as in the stronger examples 39 and 61. | 10, 12, 17 |
| ochre | Large, almost circular body with a dense granular interior and an uninterrupted long rim. Compare 2 and 12. Colour varies. | 01, 02, 13 |
| pore | Large pear-like or rounded granular body with one or more protrusions beyond the rim, conspicuous at 77 and 152. | 02, 12, 13 |
| seam | Smaller, usually rounded body with a smooth dark arc interrupted by a narrow seam or flap. Compare 68 and 95. | 12, 17 |
| beads | A small rounded body with a textured or bright border. Resolve individual beads where possible as in the fine examples 19 and 126. The weak band at 24 is kept open to a smooth-walled reading. | 04, 11, 12 |
| band | A broader dark annulus, often finely striated around its circumference. Compare 72 and 98. | 11, 12 |
| lobes | Short inward cuts between rounded wall segments. Compare 29, 69 and 106. Apparent lobe counts vary with tilt. | 13, 14 |
| plates, rays | A ring of ribs like detached plates at 10 and 67, or a stellate appearance with much deeper gaps at 63 and 91. | 14 or 15 for plates, 14 for rays |

## Resolving similar families

These finer readings refine 91 sites in the broad families above. They refer to the particular gallery appearances. Stain alone is unreliable. Compare the clefts, rim and native span together.

| Reading | Comparison on the supplied pixels | Sheets retained |
|---|---|---|
| fine | A regular ring of small, closely spaced beads. The annulus stays narrow at 19, 126 and 301. The folded wall at 489 has a row of beads along the lower edge. | 04 |
| spokes | A broader ring with deeper radial striations, often crossed by wide interruptions. Compare 261 and 349 with g11 tiles 1 and 3. At 278 the left side shows the striae and the lower right edge breaks. | 11 |
| satin, broad | An even rim at 24, or a larger outline with a broad arc at 75 and 105. Keep both smooth-walled families. | 12, 17 |
| shield, pearls | Blunt small shields, sometimes almost oval at 257 and 414. At 211 the small dark shield bears pale beads at the corners, similar to g08 tile 5. | 08 |
| rim | Angular outline with a second inner edge or a cleft at the tip. See the open right corner at 208 and the angular wall and deep right notch at 297. Compare g10 tile 5. | 10 |
| beak | Large triangular object with three comparatively long dark arcs ending at a split or flared corner. Compare 39, 61, 197 and 383 with g17 tile 2. | 17 |
| halo | A thin outer line separated from the broad inner wall by a pale space. At 252 it lifts on the left, at 324 on the upper left and at 480 below. Compare g12 tiles 3 and 4. | 12 |
| clover, round | Short cuts between lobes at 15, 76 and 267 or a compact, finely mottled disk at 391. Compare g13 tiles 4 through 6. | 13 |
| scarlet, fans | Large, smooth plate-like arcs with a saturated interior as at 456, or a fan of broad sectors at 428. Compare g14 tiles 2, 4 and 6. | 14 |

The pairs 211/297, 278/301 and 391/456 can each exchange their rows without changing a single aggregate. The visible contrasts in this table carry the decision. The sensitivity audit widens any one refined reading at a time.

## A one-sided check on the ovals

For each of 120 radial directions, look for the largest RGB change across a ten-pixel interval. Sum opposite radii and take the median of the 60 resulting diameters. At the six tile centres of g03 this gives 96–113 pixels. The six g07 values range from 132.5 to 146.5 pixels. Only objects reaching the smallest g07 reference value are anchored to that larger group. In this set their measured spans are 133–160 pixels. Short chords may reflect orientation or neighbours, so all smaller objects retain both possibilities. This is a cue for the oval family, with no universal diameter threshold for other taxa.

## Disambiguation

* Sites 3 and 235 are in different sheets but at the same filing position and with identical camera-strip indices. At 3 the broad, dark, striated band is interrupted at the right, with a concavity at lower left. At 235 the smaller, almost circular grain has a narrower textured rim. Compare the calibration tiles on g11 and g04. A simple exchange would pass all aggregate checks.
* The same metadata ambiguity arises at sites 184 and 370. The former has a four-lobed outline enclosing a cross, while the latter has a continuous round wall and granular interior. At 61 and 277, also interchangeable by metadata, the three arcs of 61 contrast with the large circular wall of 277.
* At 99 the two lower corners show pale openings separated by a straight basal wall. At 42 a continuous rounded edge sweeps through the corners. The faint triangle at 65 keeps all three triangular gallery choices. Use the spatial and filing totals to evaluate these alternatives together.
* Site 119 has a small oval with a neighbouring wall. Sites 137 and 138 occupy the same camera strips and filing position in a multi-target field. The candidate list retains both oval types for these uncertain reads. Field 31 contains five targets with peak five. A swap of sites 44 and 119 would break field 31's unanimity and raise the peak of field 75 from six to seven.

## Exact inference

The visual reading leaves 862 site-to-sheet possibilities for 489 sites. A total of 207 sites have a single candidate. Introduce one binary variable per possible site and sheet pair and a second binary matrix for the unknown permutation between sheets and ledger rows. Each site takes one sheet. Each sheet takes one row and vice versa. For each sheet and each of the 16 bins, sum the selected sites in the bin and equate that sum to the corresponding count in its selected ledger row. In each field, cap every population count by the peak and require one population to reach it.

After finding one solution, minimize agreement with that solution over the same constraints. Ignore ties in the choice of a peak witness. The minimum agreement is 506 of 506 decisions, covering 489 sites and 17 sheet assignments. This proves uniqueness **conditional on the documented visual alternatives**. The independent source category records determine the grading key. All 489 recovered rows agree with that key.
