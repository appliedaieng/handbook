"""Print every step's numbers on dev and test from results/*.json."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
KEYS = ["quality", "recall_at_1", "recall_at_3", "recall_at_5", "facts", "citation_precision", "abstain", "stale_cited"]
print(f"{'step':<28}{'set':<6}" + "".join(f"{k.replace('_at_', '@').replace('citation_', 'cite_'):>12}" for k in KEYS)
      + f"{'$/1k':>8}{'p95 s':>7}")
for f in sorted(R.glob("*.json")):
    step, data = f.stem.rsplit(".", 1)
    r = json.loads(f.read_text())
    cells = "".join(f"{(r.get(k) if r.get(k) is not None else '-'):>12}" for k in KEYS)
    print(f"{step:<28}{data:<6}{cells}{r['cost_per_1k_usd']:>8.2f}{r['p95_latency_s']:>7.1f}")
