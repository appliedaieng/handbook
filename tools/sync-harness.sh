#!/usr/bin/env bash
# Copy the harness from a briefs repo checkout into harness/. Editors only.
set -euo pipefail
src="${1:?usage: tools/sync-harness.sh /path/to/briefs}"
cd "$(dirname "$0")/.."
rm -rf harness/aae
cp -r "$src/harness/aae" harness/aae
find harness -name __pycache__ -prune -exec rm -rf {} +
cp "$src/harness/pyproject.toml" harness/
git -C "$src" rev-parse --short HEAD > harness/VERSION
echo "harness/ now matches briefs $(cat harness/VERSION)"
