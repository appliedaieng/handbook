#!/usr/bin/env bash
# Steps 10 and 11: a model writes the answers. About 160 calls on dev and test.
#   export AAE_UPSTREAM_API_KEY=...            # your provider key
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # free tier: stay under its per-minute limit
#   export AAE_STEPS="10-answer-with-citations"   # optional: only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
mkdir -p results
for s in ${AAE_STEPS:-10-answer-with-citations 11-rewrite-the-search}; do
  for d in dev test; do
    python3 -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data "data/$d.jsonl" \
      --budget 0.30 --json "results/$s.$d.json" --preds "results/$s.$d.preds.jsonl" > /dev/null
  done
done
python3 tools/table.py
