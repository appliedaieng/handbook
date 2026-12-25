"""Field-level accuracy, overall and for each trap. Where is the score lost?

    python tools/fields.py data/test.jsonl results/00-regex.test.preds.jsonl
"""
import importlib.util
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("score", HERE / "score.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def table(data_path, preds_path):
    rows = {r["id"]: r for r in map(json.loads, open(data_path))}
    groups = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for p in map(json.loads, open(preds_path)):
        r = rows[p["id"]]
        out = p["output"] if isinstance(p["output"], dict) else {}
        for g in ["all"] + r["meta"]["traps"]:
            for f in S.FIELDS:
                ok = isinstance(p["output"], dict) and S.field_correct(f, out.get(f), r["expected"][f])
                groups[g][f][0] += ok
                groups[g][f][1] += 1
    return groups


if __name__ == "__main__":
    g = table(sys.argv[1], sys.argv[2])
    short = {"vendor_name": "vendor", "invoice_number": "number", "invoice_date": "date", "due_date": "due",
             "currency": "curr", "subtotal": "sub", "tax": "tax", "total": "total", "buyer_name": "buyer"}
    print(f"{'group':<20}{'docs':>5}  " + "".join(f"{short[f]:>7}" for f in S.FIELDS))
    for name in ["all"] + sorted(k for k in g if k != "all"):
        n = g[name][S.FIELDS[0]][1]
        print(f"{name:<20}{n:>5}  " + "".join(f"{100 * c / t:>7.0f}" for c, t in (g[name][f] for f in S.FIELDS)))
