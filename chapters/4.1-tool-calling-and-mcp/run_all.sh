#!/usr/bin/env bash
# No key needed: check every task against the fake backend, and print the saved results.
set -euo pipefail
cd "$(dirname "$0")"
python tools/check_tasks.py
python tools/table.py
