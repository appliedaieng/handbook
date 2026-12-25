#!/usr/bin/env bash
# Rebuild every number in this chapter. Run from the chapter folder.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
for s in 00-keyword 01-priority-rules 02-topic-and-features; do
  for d in test first50 holdout30; do
    python -m aae run --brief . --submission "solutions/$s" --data "data/$d.jsonl" \
      --json "results/$s.$d.json" --preds "results/$s.$d.preds.jsonl" > /dev/null
  done
done
# Step 10 calls a model: see run_model.sh for the key and model settings.
if [ -n "${AAE_UPSTREAM_API_KEY:-}" ] && [ -n "${AAE_MODEL:-}" ]; then
  ./run_model.sh > /dev/null
fi
python - <<'PY'
import json, glob
for f in sorted(glob.glob("results/*.json")):
    r = json.load(open(f))
    print(f"{f:<48} quality {r['quality']:6.2f}  category F1 {r['category_macro_f1']:6.2f}  priority {r['priority_score']:6.2f}  ${r['cost_per_1k_usd']:.4f}/1k  p95 {r['p95_latency_s']:.3f}s")
PY
