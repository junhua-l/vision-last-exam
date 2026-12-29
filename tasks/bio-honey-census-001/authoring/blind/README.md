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

## Results on the submitted files

Both solvers returned structurally valid, complete answers. Both matched all 17 × 16 counts and all field maxima. Each failure is a disagreement with expert identities. Astra used visual comparisons, outline measurements and integer optimization. Sol compared calibration appearances and performed constrained classification.

### Astra's four-site exchange

Astra classified 485/489 correctly, with reward 0. Its output satisfies every histogram count and all 341 maxima. Only two ledger rows differ. The correct row 12 is the category Paliurus, represented by g17. Row 3 is Cercis, represented by g12. Sheet numbers and ledger numbers are independent.

| Site | Photograph and centre | Source | True row | Submitted | Camera bins, filing bins (zero based) |
|---|---|---|---:|---:|---|
| 61 | f037 (722, 512) | validation annotation 40 | 12 | 3 | (2, 2), (0, 1) |
| 68 | f041 (698, 723) | validation annotation 8 | 3 | 12 | (2, 2), (0, 2) |
| 109 | f071 (238, 461) | validation annotation 7 | 3 | 12 | (0, 1), (2, 1) |
| 266 | f171 (183, 370) | training annotation 1293 | 12 | 3 | (0, 1), (2, 2) |

The first two sites share their camera strips and filing column, as do the last two. The opposite swaps cancel exactly across filing rows. All four fields have one indexed grain. The failure is thus a single, coupled choice between two visual interpretations. It is not four independent errors.

At 61, trace three separately dark arcs around the pale top and two lower gaps. At 266, distinct protrusions at upper left, lower left and right interrupt a rounded triangular wall. Compare g17 tiles 2 and 3. At 68, the rim is nearly continuous except for the leftmost, blurred side. Site 109 has an oval outline with a dark fold at lower left. The two rounder views alone are weak evidence, since some reference grains on g17 also appear nearly round. The reference leaves both sheets open at 68 and 109 and uses the more pronounced corners at 61 and 266. This attribution can be examined by running `authoring/inspect_sites.py` and opening `exchange.jpg`.

The result is close to saturation (99.18%). The recorded trial measures one blind attempt. There is no claim that four mistakes prove robust resistance to stronger visual inspection.

### Sol's 21 errors

Sol recovered 468/489 (95.71%). The 21 errors span 20 fields, with five errors on the validation panel and 16 on the training extension. They involve five true gallery groups. Seven Citrus sites, five Cercis, four Paliurus, three Brassicaceae and two Lavandula sites were reassigned. All 272 histogram entries and 341 maxima still match. The 21 sites below are grouped by their deposited categories. The [per-site differences](gpt-6.1-sol-high/differences.csv) give the submitted alternatives and the annotation IDs.

* **Citrus, g13.** At 15, 106, 267 and 451, trace the indentations separating rounded wall segments. At 336, 352 and 391, check the granular interior with the continuous or weakly indented rim. Compare g13 tiles 1, 5 and 6. Sol sent three of these to Paliurus, three to Brassicaceae and one to Cercis.
* **Cercis, g12.** At 365 and 366, both in f251, follow the thin secondary line at the top of each wall. Sol assigned both to Citrus. Reassigning both together preserves the field maximum. At 252 the apparent inner rim on the left is separated from a pale folded outer edge. At 441 the folded corner is on the left. Site 185 is a weaker triangular view, for which the worked reading explicitly kept both g12 and g17.
* **Paliurus, g17.** At 197 a separate object touches the upper right. Follow the three arcs of the central grain alone. At 232 the right edge has a folded interruption. Sol sent both to Citrus. At 266 and 350 the corners project beyond flatter walls, and Sol chose Cercis. Site **266** is the only error shared with Astra. Both returned row 3 where the deposit records row 12.
* **Brassicaceae, g11.** At 3, 32 and 72, follow the striated band around the perimeter. It is especially visible along the lower edge at 72. Sol used three different substitutes. At 3 the reference reading also keeps the submitted alternative, g12, until the joint fit.
* **Lavandula, g15.** Sites 322 and 328 are side views. Compare the elongated wall and thickened lateral edges with g15. They are weak for counting the separate plates. The reference retains g14 and g15, while Sol chose Citrus and Cercis, respectively.

The [Astra](gpt-6.3-astra-xhigh/readings.csv) and [Sol](gpt-6.1-sol-high/readings.csv) tables compare each submitted row with the source gallery permutation after scoring. Two of Astra's four wrong choices and two of Sol's 21 lie inside the local candidate lists. The other choices conflict with the worked visual reading. These are outcome comparisons. The solvers did not submit a gallery permutation, so the table does not distinguish a mistake about the grain from one about its gallery's ledger row.

To inspect the public pixels on the disputed cases, run `python authoring/inspect_sites.py /tmp/honey-review` from the task root. The exchange panel shows all four Astra errors. The two Sol panels show all 21 mistakes. The official grading key comes exclusively from the archived annotations. The visual reading is a separate explanatory aid.
