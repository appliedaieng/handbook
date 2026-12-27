#!/usr/bin/env bash
# Section 6: your first real scored run. 30 calls, about 3 minutes on a free tier.
#   export AAE_UPSTREAM_API_KEY=...            # your provider key (never in a file you commit)
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.5-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # free tier: stay under its per-minute limit
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
CH11=../1.1-first-eval-set
python3 -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief $CH11 --submission solutions/capped-output \
  --data $CH11/data/holdout30.jsonl --budget 0.05 \
  --json results/capped-output.holdout30.json --preds results/capped-output.holdout30.preds.jsonl
