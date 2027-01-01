#!/usr/bin/env bash
# The sample: chapter 2.2's five systems on the first 20 dev invoices, plus one
# setting change (systems/12-flash-36-default). About 130 model calls.
# The full test runs these estimates are checked against are chapter 2.2's own
# results (../2.2-cheap-model-wins/results/*.test.json); run that chapter first.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-flash-lite-31"        # optional: sample only some systems
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
C22=../2.2-cheap-model-wins
N="${AAE_LIMIT:-20}"
for s in ${AAE_STEPS:-10-flash-lite-31 11-flash-lite-35 12-flash-36 20-cascade 21-short-rules 12-flash-36-default}; do
  sub="$C22/solutions/$s"; [ -d "systems/$s" ] && sub="systems/$s"
  # Gemini 3.6 Flash's free tier slowed past two minutes a call at one call every 4.5 s.
  gap="${AAE_MIN_INTERVAL_S:-0}"; [[ "$s" == 12-* || "$s" == 20-* ]] && gap="${AAE_MIN_INTERVAL_S_BIG:-12}"
  AAE_MIN_INTERVAL_S="$gap" python -m aae run --limit "$N" --brief "$C22" --submission "$sub" --data "$C22/data/dev.jsonl" \
    --json "results/sample.$s.json" --preds "results/sample.$s.preds.jsonl" > /dev/null
done
python tools/compare.py
