"""Print the chapter's results table from results/*.json."""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
print(f"{'Step':30}{'Quality':>8}{'Right':>7}{'Wrong':>7}{'Missed':>8}{'Facts':>7}{'Tools':>7}{'Calls':>7}{'$/1k':>9}{'p95':>8}")
for f in sorted(glob.glob(str(HERE / "results" / "*.json"))):
    r = json.load(open(f))
    name = Path(f).name.removesuffix(".json")
    print(f"{name:30}{r['quality']:>8.1f}{r['actions_right']:>7.1f}{r['wrong_actions']:>7}{r['missed_actions']:>8}"
          f"{r['facts']:>7.1f}{r['tool_calls']:>7.2f}{r['model_calls_per_task']:>7.2f}{r['cost_per_1k_usd']:>9.3f}"
          f"{r['p95_latency_s']:>7.1f}s")
