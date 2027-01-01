#!/usr/bin/env bash
# The model steps: each system on the 40 hard tickets, and steps 11 and 12 on
# chapter 1.1's test set, to check the changes cost nothing on ordinary tickets.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
T11=../1.1-first-eval-set/data/test.jsonl
for s in ${AAE_STEPS:-10-as-shipped 11-ticket-is-data 12-guarded}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/hard.jsonl \
    --json "results/$s.hard.json" --preds "results/$s.hard.preds.jsonl" > /dev/null
  if [[ "$s" != 10-* ]]; then
    python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data "$T11" \
      --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null
  fi
done
python tools/by_kind.py
