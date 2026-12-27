#!/usr/bin/env bash
# Sections 3 and 4: read and group chapter 1.1 step 10's failures. No key, a few seconds.
set -euo pipefail
cd "$(dirname "$0")"
CH11=../1.1-first-eval-set
python3 tools/groups.py $CH11/data/test.jsonl $CH11/results/10-llm-prompt.test.preds.jsonl \
                        $CH11/data/first50.jsonl $CH11/results/10-llm-prompt.first50.preds.jsonl
mkdir -p my_results
python3 tools/failure_sheet.py $CH11/data/first50.jsonl $CH11/results/10-llm-prompt.first50.preds.jsonl my_results/first50_failures.csv
