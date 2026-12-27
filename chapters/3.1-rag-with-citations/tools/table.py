"""Print every step's numbers on dev and test from results/*.json."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
COLS = [("quality", "quality"), ("recall_at_1", "recall@1"), ("recall_at_3", "recall@3"), ("recall_at_5", "recall@5"),
        ("facts", "facts"), ("citation_precision", "cite_prec"), ("abstain", "abstain"), ("stale_cited", "stale")]
W = 10
print(f"{'step':<28}{'set':<6}" + "".join(f"{label:>{W}}" for _, label in COLS) + f"{'$/1k':>8}{'p95 s':>7}")
for f in sorted(R.glob("*.json")):
    step, data = f.stem.rsplit(".", 1)
    r = json.loads(f.read_text())
    cells = "".join(f"{(r.get(k) if r.get(k) is not None else '-'):>{W}}" for k, _ in COLS)
    print(f"{step:<28}{data:<6}{cells}{r['cost_per_1k_usd']:>8.2f}{r['p95_latency_s']:>7.1f}")
