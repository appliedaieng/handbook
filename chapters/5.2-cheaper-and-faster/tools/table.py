"""The chapter's results table: chapter 2.2's step 10 as the starting point, then each step here.

    python tools/table.py

Tokens are per model call. "Cached" is the share of prompt tokens the provider
served from its cache (billed at the cached price).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
C22 = HERE.parent / "2.2-cheap-model-wins" / "results"
ROWS = [(C22 / "10-flash-lite-31.test.json", "Start: 2.2 step 10", "150 test"),
        (HERE / "results" / "10-values-only.test.json", "10 Values only", "150 test"),
        (HERE / "results" / "20-cache.traffic.json", "20 Cache", "180 traffic"),
        (HERE / "results" / "30-examples-prompt.test30.json", "30 Examples prompt", "30 test"),
        (HERE / "results" / "40-flex.test30.json", "40 Flex tier", "30 test")]

print(f"{'Step':22}{'Set':>13}{'Quality':>9}{'Calls':>7}{'In/call':>9}{'Out/call':>10}{'Cached':>8}"
      f"{'$ per 1k':>10}{'p95':>8}")
for f, name, data in ROWS:
    if not f.exists():
        print(f"{name:22}{data:>13}   not run yet")
        continue
    r = json.loads(f.read_text())
    t, ok = r["tokens"], max(1, r["model_calls"] - sum(r.get("errors", {}).values()))
    cached = t.get("cached", 0) / t["prompt"] if t["prompt"] else 0
    print(f"{name:22}{data:>13}{r['quality']:>9.2f}{r['model_calls']:>7}{t['prompt'] / ok:>9.0f}"
          f"{t['completion'] / ok:>10.0f}{cached:>8.0%}{r['cost_per_1k_usd']:>10.4f}{r['p95_latency_s']:>7.2f}s"
          + (f"  tiers {r['tiers']}" if r.get("tiers") else ""))
