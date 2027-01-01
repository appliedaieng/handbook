#!/usr/bin/env bash
# The guarded steps on the real model, to check the guards cost nothing in quality
# when nothing goes wrong. Needs a key (a free Gemini key works).
#   export AAE_UPSTREAM_API_KEY=...
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-00-naive 20-redact}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.real.test.json" --preds "results/$s.real.test.preds.jsonl" > /dev/null
done
