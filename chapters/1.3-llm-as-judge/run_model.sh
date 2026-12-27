#!/usr/bin/env bash
# Steps 10, 11 and 20: the model judges. Needs a key and a model:
#   export AAE_UPSTREAM_API_KEY=...            # your provider key
#   export AAE_UPSTREAM_BASE_URL=...           # e.g. Google: https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-2.5-flash-lite     # any model in `python -m aae models`
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in 10-pass-fail 11-claims-first; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/replies.jsonl \
    --json "results/$s.json" --preds "results/$s.preds.jsonl" > /dev/null
done
python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief pairwise --submission pairwise/solutions/20-pairwise --data data/pairs.jsonl \
  --json results/20-pairwise.json --preds results/20-pairwise.preds.jsonl > /dev/null
python tools/table.py
