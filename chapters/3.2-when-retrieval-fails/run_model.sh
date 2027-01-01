#!/usr/bin/env bash
# The model steps, on the test set: embeddings for steps 10 to 20, and
# gemini-3.1-flash-lite for reranking, rewriting and answers. About 400 calls.
#   export AAE_UPSTREAM_API_KEY=...            # a free Gemini key works
#   export AAE_UPSTREAM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
#   export AAE_MODEL=gemini-3.1-flash-lite
#   export AAE_MIN_INTERVAL_S=4.5              # optional: stay under a free tier's per-minute limit
#   export AAE_STEPS="10-embeddings"           # optional: run only some steps
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
: "${AAE_UPSTREAM_API_KEY:?set AAE_UPSTREAM_API_KEY}" "${AAE_MODEL:?set AAE_MODEL}"
for s in ${AAE_STEPS:-10-embeddings 11-hybrid 12-rerank 13-rewrite 20-answer}; do
  python -m aae run ${AAE_LIMIT:+--limit "$AAE_LIMIT"} --brief . --submission "solutions/$s" --data data/test.jsonl \
    --json "results/$s.test.json" --preds "results/$s.test.preds.jsonl" > /dev/null
done
python tools/table.py
