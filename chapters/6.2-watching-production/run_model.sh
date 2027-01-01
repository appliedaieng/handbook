#!/usr/bin/env bash
# The one model step: the production system (chapter 1.1's step 10) on the 150
# tickets from after the Gantt launch. Everything else in this chapter is offline.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-10-production}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/launch.jsonl \
    --json "results/$s.launch.json" --preds "results/$s.launch.preds.jsonl" > /dev/null
done
