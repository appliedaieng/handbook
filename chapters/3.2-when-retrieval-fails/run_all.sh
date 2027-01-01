#!/usr/bin/env bash
# Steps 0 and 1: keyword search, no key, a few seconds.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
for s in 00-keyword-articles 01-keyword-sections; do
  for d in dev test; do
    python -m aae run --brief . --submission "solutions/$s" --data "data/$d.jsonl" \
      --json "results/$s.$d.json" --preds "results/$s.$d.preds.jsonl" > /dev/null
  done
done
python tools/table.py
