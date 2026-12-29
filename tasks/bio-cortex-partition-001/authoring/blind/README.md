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

## Protocol and task name

The trial grade manifest referenced by the two entries in `trials.json` is [as-tested.sha256](as-tested.sha256). To avoid a collision with PR #300, the packaging step replaced the internal task name `bio-neurite-continuity-001` with `bio-cortex-partition-001`. This changed one name in `task.toml` only. [grading.sha256](grading.sha256) checks the final package. Neither solver received that metadata. The prompt, images, probes, key, verifier, environment and resource limits are unchanged. Each original answer was replayed against this package.

## Errors on the 111 reconstructed processes

Two IDs form a link if they are in the same group. A ten-probe group contributes 45 links, so the separate count for the 97 two-probe processes tests whether one large group accounts for the failures. The remaining 14 groups include multiple probes on at least one section.

| Trial | Exact groups | Probes in exact groups | Exact pairs among 97 two-probe groups | Larger groups exact | True links found | False joins | Missed links |
|---|---:|---:|---:|---:|---:|---:|---:|
| Astra xhigh | 82/111 | 164/252 | 82/97 | 0/14 | 141/211 | 52 | 70 |
| Sol high | 45/111 | 90/252 | 45/97 | 0/14 | 79/211 | 98 | 132 |

Astra xhigh separated probes 30 and 143, at (666, 138, 38) and (943, 596, 2) in (column, row, section) coordinates. Their projected separation is 535.3 pixels. The submission grouped the first with [199] and the second with [105, 217]. The ten connected tips were distributed over 4 predicted groups.

Sol high separated probes 174 and 211, at (32, 546, 38) and (566, 800, 2) in (column, row, section) coordinates. Their projected separation is 591.3 pixels. The submission grouped the first with [54, 74, 239] and the second with [114, 235]. The ten connected tips were distributed over 8 predicted groups.

Both runs missed 68 of the same true links and shared 8 incorrect joins. The ten-tip reference group contains [69, 78, 106, 110, 116, 118, 124, 145, 193, 235]. See [per-probe comparison](by-probe.tsv) for all 252 decisions, including the other members of every predicted group.

To inspect a common miss, use `python authoring/audit.py /path/to/snemi.zip --probe 30 --output ./inspect` from the task directory. Follow the core through intermediate sections to probe 143.
