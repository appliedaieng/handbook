#!/usr/bin/env bash
# The model steps, on the test set. Each step names its own model (see its
# solution.py); AAE_MODEL only has to be one the gateway knows.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-flash-lite-31 12-flash-36"  # optional: run only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-10-flash-lite-31 11-flash-lite-35 12-flash-36 20-cascade 21-short-rules}; do
  # Gemini 3.6 Flash's free tier slowed to over two minutes a call when we sent one
  # every 4.5 s (1 Jan 2027), so its steps wait longer between invoices.
  gap="${AAE_MIN_INTERVAL_S:-0}"; [[ "$s" == 12-* || "$s" == 20-* ]] && gap="${AAE_MIN_INTERVAL_S_BIG:-12}"
  AAE_MIN_INTERVAL_S="$gap" python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null
done
python tools/table.py
