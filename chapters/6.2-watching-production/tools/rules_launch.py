"""The rules' answers for the launch tickets (what the fallback says), offline.

    python tools/rules_launch.py      # writes results/02-rules.launch.preds.jsonl
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "rules11", HERE.parent / "1.1-first-eval-set" / "solutions" / "02-topic-and-features" / "solution.py")
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)
with (HERE / "results" / "02-rules.launch.preds.jsonl").open("w") as f:
    for line in (HERE / "data" / "launch.jsonl").open():
        r = json.loads(line)
        f.write(json.dumps({"id": r["id"], "output": rules.solve(r["input"], None), "error": None, "latency_s": 0.0}) + "\n")
print("results/02-rules.launch.preds.jsonl written")
