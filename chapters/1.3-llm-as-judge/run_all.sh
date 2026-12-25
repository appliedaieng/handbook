#!/usr/bin/env bash
# Rebuild every number in this chapter. Run from the chapter folder.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
python tools/source.py > /dev/null
for s in 00-always-pass 01-length 02-word-overlap; do
  python -m aae run --brief . --submission "solutions/$s" --data data/replies.jsonl \
    --json "results/$s.json" --preds "results/$s.preds.jsonl" > /dev/null
done
# Steps 10, 11 and 20 call a model: see run_model.sh for the key and model settings.
if [ -n "${AAE_UPSTREAM_API_KEY:-}" ] && [ -n "${AAE_MODEL:-}" ]; then
  ./run_model.sh > /dev/null
fi
python tools/table.py
