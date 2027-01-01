#!/usr/bin/env bash
# Everything that needs no key: the estimates against the measured bills, and the
# pricing sheet. Needs the sample (./run_model.sh) and chapter 2.2's results,
# both committed in this repo.
set -euo pipefail
cd "$(dirname "$0")"
python tools/compare.py
echo
python tools/sheet.py
