#!/usr/bin/env bash
# Rebuild every number in this chapter. Run from the chapter folder.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
for s in 00-regex 01-regex-normalised; do
  for d in dev test; do
    python -m aae run --brief . --submission "solutions/$s" --data "data/$d.jsonl" \
      --json "results/$s.$d.json" --preds "results/$s.$d.preds.jsonl" > /dev/null
  done
done
# Steps 10 to 13 call a model: see run_model.sh for the key and model settings.
if [ -n "${AAE_UPSTREAM_API_KEY:-}" ] && [ -n "${AAE_MODEL:-}" ]; then
  ./run_model.sh > /dev/null
fi
python tools/table.py
