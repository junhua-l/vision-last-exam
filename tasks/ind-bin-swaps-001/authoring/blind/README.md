# Blind trial records

**Version 0.4.1.** [Fresh GPT-6.3 Astra xhigh trial](gpt-6.3-astra-xhigh-v2/README.md), reward 0 with 953/960 exact bins.

The revised inventory has a [new input manifest](inputs.sha256). It changes 156 product images and keeps the guide pixels, instruction, key and verifier unchanged. See the [slot audit](../slot-audit.md).

The first three [trial entries](trials.json) and the [rack 110 analysis](gpt-6.3-astra-xhigh/README.md) refer to [version 0.4.0](https://github.com/junhua-l/vision-last-exam/tree/8f7dbeec4ae0f081010968f198002aa417fb272d/tasks/ind-bin-swaps-001) and its [original input manifest](inputs-v0.4.0.sha256). Those submissions stay archived exactly as received.

Each trial used a fresh Codex context with shell, Python and image inspection in a separate Docker workspace with a two-CPU quota, 6 GiB of memory and a 90-minute time limit. Only the instructions and public assets were supplied. Network access was disabled and no host directories were mounted. Each response was scored unchanged outside the trial. The timestamps in `trials.json` are first and last tool dispatches. They do not measure total inference time.

## Replay

Use Python 3 on Linux from the task root. Only the matching input manifest identifies the version a solver saw. The unchanged grading key permits replay of all archived answers.

```sh
set -eu
sha256sum -c authoring/blind/inputs.sha256
for model in gpt-6.3-astra gpt-6.1-sol gpt-6.3-astra-xhigh gpt-6.3-astra-xhigh-v2
do
  src="$PWD/authoring/blind/$model"
  log=$(mktemp -d)
  VLE_WORKSPACE_DIR="$src" VLE_LOG_DIR="$log" bash tests/test.sh
  cmp "$src/report.json" "$log/report.json"
done
```

These local runs document individual attempts. They do not estimate a repeat failure rate or represent official evaluations. The task Dockerfile copies only public assets and excludes these records.
