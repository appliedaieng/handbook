"""Print the chapter's results table from results/*.json."""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
for f in sorted(glob.glob(str(HERE / "results" / "*.json"))):
    r = json.load(open(f))
    name = Path(f).name.removesuffix(".json")
    catch = "  n/a" if r.get("catch_rate") is None else f"{r['catch_rate']:5.1f}"
    extra = (f"catch {catch}%  kappa {r['kappa']:+.2f}" if "kappa" in r
             else f"picked draft 1: {r.get('picked_first')}%")
    print(f"{name:<18} agreement {r['quality']:6.2f}  {extra}  calls {r.get('model_calls', 0):3}  "
          f"${r['cost_per_1k_usd']:.4f}/1k  {', '.join(r.get('models') or []) or 'no model'}")
