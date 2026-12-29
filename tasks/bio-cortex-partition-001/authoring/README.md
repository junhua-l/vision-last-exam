# Serial reconstruction in mouse cortex

## Solvability reason

In s02 and s38 the probes fall inside distinct membrane profiles, whose contours, enclosed organelles and neighboring profiles can be followed across consecutive sections. Reconstruct the membrane envelopes in three dimensions, joining branches through intervening sections and keeping adjacent processes separate where the envelopes touch. Every required connection survives a six-neighbor connectivity test on the expert delineations after removing the boundary and requiring five pixels of in-plane clearance throughout the route. Exactly 111 different expert IDs cover the 252 probes, each represented by just one connected core among those probes, so this partition needs neither an extrapolation beyond the stack nor a judgment about subpixel boundaries.

## Source and selection

[SNEMI3D](https://doi.org/10.5281/zenodo.7142003) credits Daniel R. Berger with the manual delineations. The original training TIFFs supply both the grayscale EM sections and independently recorded expert IDs. The images are the 41 central sections with zero-based indices 30 through 70. The public PNGs preserve all intensities. The central task is to reconstruct the topology of packed cell processes from successive physical cuts. Motion tracking, static segmentation of the two query planes and one-to-one matching each miss an aspect of this problem.

Remove background, frame pixels and any pixel with a different four-neighbor ID. Use Euclidean distance to the excluded pixels on each section. Retain a core at distances of at least five pixels, about the thickness of one section. Join neighboring core pixels in three dimensions across shared faces only when source IDs agree. On each query plane place one probe at the deepest pixel of each connected core profile reaching nine pixels of clearance, breaking ties in raster order. Retain every component with probes on both planes. Shuffle all probes together and derive the key directly from the source IDs at their locations. No image score, model run or solver error enters selection.

There are 97 two-probe groups, seven triples, three groups of four, three of five and one of ten. Even with all multi-probe groups given, a uniform bijection among the remaining two sets of 97 probes would have a 1/97! chance of success. The coordinates alone put a correct counterpart first for 22 of 126 probes from section 2 and 24 of 126 from section 38. The median rank is six in either direction. The median projected distances to a nearest correct counterpart are 121 and 133 pixels.

## Expert reference and checks

The reference uses private local annotations. It is an expert oracle, not an automatic segmenter. Each binary interior plane in the solution has lost all process IDs. The 651 barriers each flag one pair of projected profiles that overlap in adjacent sections but lie on opposite sides of a membrane according to the expert. No positive associations or probe groups are stored in the solution. The oracle builds its graph from overlapping interiors, removes these false contacts and groups public probes by graph connectivity. It uses the probe list and the private annotations. It does not read the answer key or need to segment raw images again.

The separate audit compares every public image to its source and independently checks all paths by direct morphological erosion and 3D connected components per ID. To check registration against the raw signal, it measures darkness at the one-pixel inner expert contours of each process on sections reached by its core. The score is the difference between Gaussian smoothings at five and one pixels divided by section standard deviation. On 110 of 111 processes the true contour scores higher than all eight translations by ten pixels along one or both axes. The mean across processes is 0.263 at the true contour and negative at each shifted position. This is evidence for alignment, not a proof of each local link.

The exception, probes 86 and 125, is particularly easy to see. In s02, s10, s20, s30 and s38 the light oval near the lower right is surrounded by a thick black sheath. The expert traced the inner edge, so a shifted contour can sample more of the dark material. The review command below renders every raw section beside its expert contour in yellow, connected core in blue and probes in magenta. Choose probe 69 to examine the most highly branched assignment.

## Reproduction

Use Python 3.11 or newer, the packages pinned by the Dockerfile and tifffile (tested with 2026.12.12). Download [snemi.zip](https://zenodo.org/records/7142003/files/snemi.zip) into a separate working directory. Both programs check the archive SHA-256. Run from the task directory, replacing the archive path.

```sh
archive=/path/to/snemi.zip
out=$(mktemp -d)
python -B authoring/rebuild.py "$archive" "$out"
diff -qr environment/assets "$out/environment/assets"
diff -qr solution/interiors "$out/solution/interiors"
cmp solution/barriers.json "$out/solution/barriers.json"
cmp tests/gt.json "$out/tests/gt.json"
python -B authoring/audit.py "$archive" --probe 86 --output "$out/review"
```

## Related SNEMI3D tasks

This instance uses the full 1,024 × 1,024 field at zero-based source planes 30–70 inclusive. The two probe planes are 32 and 68. There are 42,991,616 input pixels. The following comparisons concern source voxels before any recoding.

| Related work | Shared source voxels | Difference in the decision |
| --- | ---: | --- |
| [#4](https://github.com/vision-last-exam/vision-last-exam/pull/4) | 19 × 512 × 512, about 11.59% of this volume | The central crop (planes 40–58) overlaps. Neither probe plane overlaps. #4 maps middle landmarks to two independently labelled endpoint profiles. Here both ends are unlabelled and all probe memberships have to be inferred jointly. |
| [#229](https://github.com/vision-last-exam/vision-last-exam/pull/229) | 1 × 640 × 640, about 0.95% | Only context plane 30 overlaps. #229 asks for one seeded correction on plane 11. This task includes processes with several marked profiles at either end. |
| [#300](https://github.com/vision-last-exam/vision-last-exam/pull/300) | 0 | Its ten sections are from planes 0–9. It requests island contours for three seeded processes with a mask overlap threshold. |

A one-to-one permutation cannot describe the 14 multi-probe groups. In particular the ten-probe component contains three sites on one query plane and seven on the other. Swapping any two endpoints of distinct processes changes the labelled partition even when the individual outlines are unchanged. The additional decision is which distant profiles share one connected volume, including links between probes on the same plane. All four tasks share the underlying source dataset. The maintainers decide novelty and attribution.

## Coordinate controls

A legal answer based on probe order alone joins the first 111 IDs to the next 111 and assigns the remaining 30 in order to those first 30 groups. It recovers 1 of 111 groups. A spatial alternative pairs the two planes by minimizing total Euclidean distance, retains the 111 shortest pairs and attaches each of the remaining 30 probes to the group with the closest opposite-plane anchor. It recovers 14 of 111 groups and 25 of 211 true links. Squared distance recovers 14 groups and 24 links. None of these controls passes.

## Optical flow controls

Run `python -B authoring/controls.py` in this task directory. Track each endpoint forward or backward through every intervening plane with pyramidal Lucas–Kanade flow. Use the mean of forward and reverse endpoint discrepancy as the cost in the spatial assignment above. Compare windows of 15, 31 and 63 pixels both directly and with two-pixel Gaussian smoothing. These six controls recover 10–28 complete groups and 25–45 true links out of 211. The strongest by complete groups has 135 false joins. Following local image displacement still leaves the branching and merging of profiles unresolved.

## Inspecting a proposed link

Run `python -B authoring/routes.py /path/to/snemi.zip /tmp/paths.json` to generate one set of witnesses. Each record is indexed by the smallest probe number in its group. The script independently labels planar cores and connects profiles only across a shared pixel in successive sections of the same expert process. A crossing [x, y, z] stays inside the eroded process at the same column x and row y in both s(z) and s(z+1). Trace between these crossing points inside each connected planar profile. The union of the paths from the first probe to the others contains 4,324 crossings across all groups.

Increasing the required in-plane clearance from five pixels to six, seven, eight and nine leaves 111, 92, 78, 60 and 45 entire groups connected, respectively. This stress test holds all probe locations fixed. A group that fails a stronger erosion contains a real narrow passage in the annotation and deserves closer inspection. The five-pixel rule used in construction did not change.
