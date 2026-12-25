"""Runs inside the sandbox. Reads one item at a time on stdin, calls the
build's solve(item, llm), writes one result line.

Protocol (one JSON object per line):
    in:  {"id": "...", "input": {...}}
    out: {"id": "...", "output": {...}}   or   {"id": "...", "error": "..."}

The build's own prints go to stderr, so they can't break the protocol. The
worker never sees expected answers: those stay with the runner.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import traceback
from pathlib import Path

from .llm import Client


def load_solve(submission: str):
    path = Path(submission)
    if path.is_dir():
        path = path / "solution.py"
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("solution", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "solve", None)):
        raise SystemExit(f"{path} has no solve(item, llm) function")
    return mod.solve


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--submission", required=True)
    args = ap.parse_args(argv)

    proto = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)            # anything the build prints goes to stderr
    sys.stdout = sys.stderr

    llm = Client(os.environ["AAE_GATEWAY_URL"], os.environ["AAE_RUN_TOKEN"])
    solve = load_solve(args.submission)
    proto.write(json.dumps({"ready": True}) + "\n")
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        try:
            out = solve(msg["input"], llm)
            json.dumps(out)  # must be JSON-serialisable
            proto.write(json.dumps({"id": msg["id"], "output": out}) + "\n")
        except Exception as e:  # noqa: BLE001 - a build's error is a result, not a crash
            traceback.print_exc(file=sys.stderr)
            proto.write(json.dumps({"id": msg["id"], "error": f"{type(e).__name__}: {e}"[:500]}) + "\n")


if __name__ == "__main__":
    main()
