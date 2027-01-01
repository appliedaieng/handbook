"""The pricing sheet: what each system costs a customer per month, and what to charge.

    python tools/sheet.py                       # markdown table, and results/pricing-sheet.csv
    python tools/sheet.py --margin 0.8          # price so model cost is 20% of the price
    python tools/sheet.py --volumes 300 2000 10000

Cost per invoice is chapter 2.2's measured full test run. Prices are the harness's
price list (harness/aae/prices.json), with the date they were last checked.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import HERE, NAMES, SYSTEMS, actual, money, prices  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--volumes", type=int, nargs="+", default=[300, 2000, 10000])
    ap.add_argument("--margin", type=float, default=0.8, help="gross margin on model cost alone")
    ap.add_argument("--headroom", type=float, default=1.5,
                    help="multiply cost by this before pricing: retries, traffic peaks, price changes")
    a = ap.parse_args()

    rows = []
    for system in SYSTEMS:
        r = actual(system)
        if not r:
            continue
        per_item = r["cost_per_1k_usd"] / 1000
        priced = per_item * a.headroom / (1 - a.margin)
        rows.append({"system": NAMES[system], "quality": r["quality"], "cost_per_1k": r["cost_per_1k_usd"],
                     **{f"month_{v}": per_item * v for v in a.volumes},
                     "price_per_1k": math.ceil(priced * 1000 * 100) / 100})

    head = ["System", "Quality", "Cost / 1,000"] + [f"{v:,} a month" for v in a.volumes] + ["Charge / 1,000"]
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        cells = [r["system"], f"{r['quality']:.1f}", money(r["cost_per_1k"])]
        cells += [money(r[f"month_{v}"]) for v in a.volumes] + [money(r["price_per_1k"])]
        print("| " + " | ".join(cells) + " |")
    used = sorted({m for s in SYSTEMS if actual(s) for m in actual(s).get("models", [])})
    checked = ", ".join(f"{m} {prices()['models'][m].get('checked', prices().get('last_checked'))}" for m in used)
    print(f"\nModel cost only. Charge = cost x {a.headroom} headroom / (1 - {a.margin}) margin. "
          f"Prices checked: {checked or 'n/a'}.")
    if rows:
        with open(HERE / "results" / "pricing-sheet.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
