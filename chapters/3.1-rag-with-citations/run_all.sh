#!/usr/bin/env bash
# Steps 0 and 1: search only, no model, no key. A few seconds.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
mkdir -p results
for s in 00-paste-top-article 01-skip-replaced; do
  for d in dev test; do
    python3 -m aae run --brief . --submission "solutions/$s" --data "data/$d.jsonl" \
      --json "results/$s.$d.json" --preds "results/$s.$d.preds.jsonl" > /dev/null
  done
done
python3 tools/table.py
