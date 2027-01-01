#!/usr/bin/env bash
# Chapter 4.1's step 13 agent, five runs at temperature 0 and five at 1, on the same
# 30 tasks (data/tasks30.jsonl, every kind of task in 4.1's test set but one).
# About 1,200 calls to gemini-3.1-flash-lite in all; spread over days on a free key.
#   export AAE_UPSTREAM_API_KEY=... AAE_UPSTREAM_BASE_URL=... AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_STEPS="t0-1 t0-2"    # optional: which runs (setting-runnumber)
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
C41=../4.1-tool-calling-and-mcp
for s in ${AAE_STEPS:-t0-1 t0-2 t0-3 t0-4 t0-5 t1-1 t1-2 t1-3 t1-4 t1-5}; do
  setting="${s%-*}"
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief "$C41" --submission "solutions/$setting" \
    --data data/tasks30.jsonl --json "results/$s.json" --preds "results/$s.preds.jsonl" > /dev/null
done
python tools/repeat.py
