#!/usr/bin/env bash
# Steps 10 to 13: the model steps, on the test set. Needs a key and a model:
#   export AAE_UPSTREAM_API_KEY=...            # your provider key
#   export AAE_UPSTREAM_BASE_URL=...           # e.g. Google: https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite     # any model in `python -m aae models`
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-prompt 12-normalise"  # optional: run only some steps (each step writes its own results)
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-10-prompt 11-structured-output 12-normalise 13-validate-and-retry}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null
done
python tools/table.py
