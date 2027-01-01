"""Print the chapter's results table from results/*.json."""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
print(f"{'Step':34}{'Quality':>8}{'R@1':>7}{'R@3':>7}{'R@5':>7}{'Facts':>7}{'Cite':>7}{'Calls':>7}{'$/1k':>9}{'p95':>8}")
for f in sorted(glob.glob(str(HERE / "results" / "*.json"))):
    r = json.load(open(f))
    name = Path(f).name.removesuffix(".json")
    cell = lambda k: "" if r.get(k) is None else f"{r[k]:.1f}"  # noqa: E731
    print(f"{name:34}{cell('quality'):>8}{cell('recall_at_1'):>7}{cell('recall_at_3'):>7}{cell('recall_at_5'):>7}"
          f"{cell('facts'):>7}{cell('citation_precision'):>7}{r.get('model_calls', 0):>7}"
          f"{r['cost_per_1k_usd']:>9.4f}{r['p95_latency_s']:>7.2f}s")
