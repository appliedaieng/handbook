# Scheduled runs

`.github/workflows/scheduled-runs.yml` runs every day at 08:20 UTC, just after
Gemini's free daily allowance resets, and does nothing unless this folder has a
plan for that date: `plan-YYYY-MM-DD.txt`, one `chapter | steps` line per chapter.
Results go to the branch `model-runs/<chapter>`, as with a manual model run.
