#!/usr/bin/env bash
# Rebuild every number in this chapter. Run from the chapter folder.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
python generate.py --seed dev1 --n 120 --out data/dev.jsonl > /dev/null
python generate.py --seed test22 --n 150 --out data/test.jsonl > /dev/null
for d in dev test; do
  python -m aae run --brief . --submission solutions/00-rules --data "data/$d.jsonl" \
    --json "results/00-rules.$d.json" --preds "results/00-rules.$d.preds.jsonl" > /dev/null
done
# The model steps call a model: see run_model.sh for the key and model settings.
if [ -n "${AAE_UPSTREAM_API_KEY:-}" ] && [ -n "${AAE_MODEL:-}" ]; then
  ./run_model.sh > /dev/null
fi
python tools/table.py
