"""Every estimator against the measured bill, for every system.

    python tools/compare.py            # table, and results/estimates.json for the notebook

Estimates come from the 20-invoice sample (results/sample.*); the measured bill is
chapter 2.2's full test run. Error is (estimate - measured) / measured.
"""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "estimators"))
from common import HERE, NAMES, SYSTEMS, actual, money, price, prompt_for, sample, sample_docs  # noqa: E402

ESTIMATORS = [("e00_napkin", "Napkin"), ("e10_tokens_per_call", "Tokens per call"),
              ("e20_cost_per_item", "Cost per item"), ("e30_range", "With a range")]


def main() -> None:
    rows, out = [], {}
    for system, plan in SYSTEMS.items():
        usage = sample(system)
        act = actual(system)
        if not usage:
            print(f"{system}: no sample yet (run ./run_model.sh)")
            continue
        docs = sample_docs(len(usage))
        rec = {"name": NAMES[system], "measured": None, "estimates": {}}
        if act:
            rec["measured"] = {"per_1k": act["cost_per_1k_usd"], "items": act["items"],
                               "calls": act["model_calls"], "tokens": act["tokens"], "quality": act["quality"],
                               "note": act.get("note")}
        for mod, label in ESTIMATORS:
            e = importlib.import_module(mod).estimate(system, plan, usage, docs, price, prompt_for)
            if act:
                e["error_pct"] = 100 * (e["per_1k"] - act["cost_per_1k_usd"]) / act["cost_per_1k_usd"]
            rec["estimates"][mod] = e
        out[system] = rec
        rows.append(rec)

    cols = [label for _, label in ESTIMATORS[:3]]
    print(f"{'Cost per 1,000 invoices':28}{'Measured':>10}" + "".join(f"{c:>18}" for c in cols) + f"{'90% range':>20}")
    for r in rows:
        m = r["measured"]["per_1k"] if r["measured"] else None
        line = f"{r['name']:28}{money(m) if m else 'not run':>10}"
        for mod, _ in ESTIMATORS[:3]:
            e = r["estimates"][mod]
            err = f" ({e['error_pct']:+.0f}%)" if "error_pct" in e else ""
            line += f"{money(e['per_1k']) + err:>18}"
        rg = r["estimates"]["e30_range"]
        inside = "" if m is None else (" yes" if rg["low"] <= m <= rg["high"] else " NO")
        line += f"{money(rg['low']) + '-' + money(rg['high']) + inside:>20}"
        print(line)
    (HERE / "results" / "estimates.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
