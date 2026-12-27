#!/usr/bin/env bash
# Sections 5 and 6: step 10 on the fresh tickets, then step 11 on every set. About 280 calls.
#   export AAE_UPSTREAM_API_KEY=...            # your provider key
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # free tier: stay under its per-minute limit
#   export AAE_STEPS="11-decide-priority-in-code"   # optional: only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
CH11=../1.1-first-eval-set
mkdir -p results
for s in ${AAE_STEPS:-10-llm-prompt 11-decide-priority-in-code}; do
  if [ "$s" = 10-llm-prompt ]; then sol=$CH11/solutions/10-llm-prompt; sets="data/fresh30.jsonl"
  else sol=solutions/$s; sets="data/fresh30.jsonl $CH11/data/first50.jsonl $CH11/data/test.jsonl"; fi
  for d in $sets; do
    n=$(basename "$d" .jsonl)
    python3 -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief $CH11 --submission "$sol" --data "$d" --budget 0.30 \
      --json "results/$s.$n.json" --preds "results/$s.$n.preds.jsonl" > /dev/null
  done
done
for f in results/*.json; do python3 -c "import json,sys; r=json.load(open(sys.argv[1])); print(f\"{sys.argv[1]:<48} quality {r['quality']:5.1f}  failed {r['failed_items']}  \${r['cost_per_1k_usd']:.2f}/1k  p95 {r['p95_latency_s']:.1f}s\")" "$f"; done
