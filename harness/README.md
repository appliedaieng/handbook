# Harness (copy)

A copy of the `aae` harness from the briefs repo (`harness/` there), so the
chapters run with nothing else to clone. Same code that scores the briefs.
`VERSION` holds the briefs commit it was copied from.

Run a chapter from its folder: `./run_all.sh` sets `PYTHONPATH` to this folder.

Editors: to update the copy, run `tools/sync-harness.sh /path/to/briefs` and
commit. Don't edit files here directly; change them in the briefs repo.
