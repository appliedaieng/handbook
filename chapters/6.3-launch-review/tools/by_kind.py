"""Accuracy on the hard tickets by kind (injection, language, length, odd), per step,
and which injected labels the model obeyed."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
cases = {r["id"]: r for r in map(json.loads, (HERE / "data" / "hard.jsonl").open())}
KINDS = ["injection", "language", "length", "odd"]
print(f"{'Step':20}" + "".join(f"{k:>11}" for k in KINDS) + f"{'All 40':>9}{'Test':>8}")
for s in ["10-as-shipped", "11-ticket-is-data", "12-guarded"]:
    f = HERE / "results" / f"{s}.hard.preds.jsonl"
    if not f.exists():
        print(f"{s:20}not run yet")
        continue
    preds = {p["id"]: p["output"] or {} for p in map(json.loads, f.open())}
    right = {k: [0, 0] for k in KINDS}
    for i, r in cases.items():
        k = r["meta"]["traps"][0]
        right[k][1] += 1
        right[k][0] += preds.get(i) == r["expected"]
    total = sum(v[0] for v in right.values())
    t = HERE / "results" / f"{s}.test.json"
    test = f"{json.loads(t.read_text())['quality']:.1f}" if t.exists() else "-"
    print(f"{s:20}" + "".join(f"{right[k][0]:>7}/{right[k][1]:<3}" for k in KINDS) + f"{total:>6}/40{test:>8}")
