#!/usr/bin/env bash
# The steps, on the 60 test tasks, with gemini-3.1-flash-lite. Step 0 is one call
# a task; the tool steps take 3 to 6 calls a task, so about 1,500 calls in all.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-terse-tools"          # optional: run only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-00-no-tools 10-terse-tools 11-good-descriptions 12-error-messages 13-rules 20-mcp}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null
done
python tools/table.py
