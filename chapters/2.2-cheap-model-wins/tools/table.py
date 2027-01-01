"""Print the chapter's results table from results/*.json."""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
for f in sorted(glob.glob(str(HERE / "results" / "*.json"))):
    r = json.load(open(f))
    name = Path(f).name.removesuffix(".json")
    print(f"{name:<34} quality {r['quality']:6.2f}  failed {r.get('failed_items', 0):3}  calls {r.get('model_calls', 0):4}  "
          f"${r['cost_per_1k_usd']:.4f}/1k  p95 {r['p95_latency_s']:.2f}s  {', '.join(r.get('models') or []) or 'no model'}")
