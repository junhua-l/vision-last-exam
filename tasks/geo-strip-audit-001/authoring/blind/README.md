# Blind trial records

The [GPT-6.3 Astra xhigh trial](gpt-6.3-astra-xhigh/README.md) used the same inputs as the earlier GPT-6.3 Astra high and GPT-6.1 Sol high trials. Each trial started in a fresh Codex context. The agent could run shell commands, Python and image inspection inside a Docker workspace with a two-CPU quota, 6 GiB of memory and a 90-minute time limit. Only the task instructions and public assets were supplied. Network access was disabled and no host directories were mounted. Each response was scored unchanged outside the trial. The timestamps in `trials.json` are first and last tool dispatches. They do not measure total inference time.

To replay from the task root with Python 3 on Linux, run the following.

```sh
set -eu
sha256sum -c authoring/blind/inputs.sha256
for model in gpt-6.3-astra gpt-6.1-sol gpt-6.3-astra-xhigh
do
  src="$PWD/authoring/blind/$model"
  log=$(mktemp -d)
  VLE_WORKSPACE_DIR="$src" VLE_LOG_DIR="$log" bash tests/test.sh
  cmp "$src/report.json" "$log/report.json"
done
```

These local runs document errors on one curated instance. They do not estimate a repeat failure rate or represent official evaluations. The task Dockerfile copies only public assets and excludes these records.
