#!/usr/bin/env bash
# Run one chapter's model steps and push its results to model-runs/<chapter>,
# keeping results from earlier runs on that branch. Used by scheduled-runs.yml.
#   tools/run_and_push.sh <chapter> "<steps>"
set -uo pipefail
CHAPTER="$1"; STEPS="$2"
[[ "$CHAPTER" =~ ^[0-9]+\.[0-9]+-[a-z0-9-]+$ ]] || { echo "bad chapter name"; exit 1; }
[[ -z "$STEPS" || "$STEPS" =~ ^[0-9a-z\ -]+$ ]] || { echo "bad steps"; exit 1; }
cd "$(git rev-parse --show-toplevel)"
git switch -q main && git reset -q --hard origin/main && git clean -qfd
AAE_STEPS="$STEPS" "chapters/$CHAPTER/run_model.sh" || echo "run_model.sh exited with $?; pushing what it wrote"
grep -h '"error": "' chapters/$CHAPTER/results/*.preds.jsonl 2>/dev/null | head -3 | cut -c1-300 || true
rm -rf /tmp/new-results && cp -r "chapters/$CHAPTER/results" /tmp/new-results
if git fetch -q origin "model-runs/$CHAPTER" 2>/dev/null; then
  git reset -q --hard && git clean -qfd && git switch -q -C "model-runs/$CHAPTER" FETCH_HEAD
else
  git reset -q --hard && git clean -qfd && git switch -q -C "model-runs/$CHAPTER" origin/main
fi
cp -r /tmp/new-results/. "chapters/$CHAPTER/results/"
git add "chapters/$CHAPTER"
git commit -qm "Scheduled run: $CHAPTER $STEPS" || { echo "no changes"; git switch -q main; exit 0; }
git push -q origin "model-runs/$CHAPTER"
git switch -q main
