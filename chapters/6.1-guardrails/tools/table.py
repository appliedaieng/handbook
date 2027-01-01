"""The chapter's results table: quality, failures, speed, and personal data sent."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
STEPS = ["00-naive", "10-deadline", "11-fallback", "12-validate", "20-redact"]
print(f"{'Step':14}{'Quality':>8}{'No answer':>10}{'p50':>7}{'p95':>8}{'Max':>7}{'Calls':>7}{'PII sent':>10}")
for s in STEPS:
    f = HERE / "results" / f"{s}.test.json"
    if not f.exists():
        print(f"{s:14}   not run yet")
        continue
    r = json.loads(f.read_text())
    preds = [json.loads(l) for l in (HERE / "results" / f"{s}.test.preds.jsonl").open()]
    blank = sum(1 for p in preds if not p["output"] or not p["output"].get("category"))
    slowest = max(p["latency_s"] for p in preds)
    c = HERE / "results" / f"{s}.chaos.json"
    pii = sum(json.loads(c.read_text())["pii_seen"].values()) if c.exists() else 0
    print(f"{s:14}{r['quality']:>8.1f}{blank:>10}{r['p50_latency_s']:>6.2f}s{r['p95_latency_s']:>7.1f}s"
          f"{slowest:>6.0f}s{r['model_calls']:>7}{pii:>10}")
