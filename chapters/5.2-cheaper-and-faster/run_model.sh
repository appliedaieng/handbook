#!/usr/bin/env bash
# The model steps. About 360 calls to gemini-3.1-flash-lite and 30 to gemini-3.6-flash.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-values-only"          # optional: run only some steps
# The starting point is chapter 2.2's step 10 (../2.2-cheap-model-wins/results).
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
C22=../2.2-cheap-model-wins
run() {  # step, data file, results name, limit
  # Gemini 3.6 Flash (step 30) gets more time between calls on the free tier.
  gap="${AAE_MIN_INTERVAL_S:-0}"; [[ "$1" == 30-* ]] && gap="${AAE_MIN_INTERVAL_S_BIG:-12}"
  AAE_MIN_INTERVAL_S="$gap" python -m aae run ${4:+--limit "$4"} ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief "$C22" --submission "solutions/$1" \
    --data "$2" --json "results/$1.$3.json" --preds "results/$1.$3.preds.jsonl" > /dev/null
}
for s in ${AAE_STEPS:-10-values-only 20-cache 30-examples-prompt 40-flex}; do
  case "$s" in
    10-values-only)     run "$s" "$C22/data/test.jsonl" test ;;
    20-cache)           run "$s" data/traffic.jsonl traffic ;;
    30-examples-prompt) run "$s" "$C22/data/test.jsonl" test30 30 ;;
    40-flex)            run "$s" "$C22/data/test.jsonl" test30 30 ;;
  esac
done
python tools/table.py
