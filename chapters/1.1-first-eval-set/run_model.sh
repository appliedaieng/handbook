#!/usr/bin/env bash
# Step 10 only: the model step, on all three sets. Needs a key and a model:
#   export AAE_UPSTREAM_API_KEY=...            # your provider key
#   export AAE_UPSTREAM_BASE_URL=...           # e.g. Google: https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite     # any model in `python -m aae models`
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for d in test first50 holdout30; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission solutions/10-llm-prompt --data "data/$d.jsonl" \
    --json "results/10-llm-prompt.$d.json" --preds "results/10-llm-prompt.$d.preds.jsonl" > /dev/null
  python - "results/10-llm-prompt.$d.json" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
print(f"{sys.argv[1]:<44} quality {r['quality']:6.2f}  failed {r.get('failed_items', 0):3}  "
      f"${r['cost_per_1k_usd']:.4f}/1k  p95 {r['p95_latency_s']:.2f}s  models {r.get('models')}")
PY
done
