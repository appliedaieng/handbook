#!/usr/bin/env bash
# Sections 3 to 5: everything that needs no key. About 20 seconds.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONPATH="${PYTHONPATH:-$(cd ../.. && pwd)/harness}"
CH11=../1.1-first-eval-set
python3 -c 'import sys; assert sys.version_info >= (3, 11), "Python 3.11 or newer, please"; print("Python", sys.version.split()[0], "OK")'
python3 -m aae models | grep -E "gemini-3.5-flash-lite|claude-haiku|gpt-5.4-nano"
# The wiring check: a fake model that always answers bug, P3
AAE_MODEL=gemini-3.5-flash-lite python3 -m aae run --brief $CH11 --submission $CH11/solutions/10-llm-prompt \
  --data $CH11/data/holdout30.jsonl --mock --mock-reply '{"category": "bug", "priority": "P3"}' \
  --json results/mock.holdout30.json | grep -E "quality |cost|calls"
python3 tools/budget_table.py
