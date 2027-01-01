#!/usr/bin/env bash
# Every step against the stand-in provider (lib/chaos.py), which fails on purpose.
# No key, no cost; about 25 minutes, most of it step 0 waiting on hung calls.
#   AAE_STEPS="10-deadline 20-redact" ./run_all.sh     # only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
PORT="${CHAOS_PORT:-8808}"
export AAE_UPSTREAM_BASE_URL="http://127.0.0.1:$PORT/v1" AAE_UPSTREAM_API_KEY=stand-in AAE_MODEL=gemini-3.5-flash-lite
for s in ${AAE_STEPS:-00-naive 10-deadline 11-fallback 12-validate 20-redact}; do
  export CHAOS_STATS="results/$s.chaos.json"
  python lib/chaos.py --port "$PORT" & pid=$!    # a fresh provider per step: same faults every step
  sleep 1
  python -m aae run --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null || true
  kill "$pid"; wait "$pid" 2>/dev/null || true
done
python tools/table.py
