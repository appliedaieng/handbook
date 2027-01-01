#!/usr/bin/env bash
# Everything that needs no key: the cache keys on the traffic set, the batch and
# "when to stop" arithmetic, and the results table from the saved runs.
set -euo pipefail
cd "$(dirname "$0")"
python generate_traffic.py
python tools/cache_hits.py
echo
python tools/table.py
