"""Show the items a solution got wrong, grouped by trap. Error analysis in one command.

    python tools/failures.py data/first50.jsonl results/02-topic-and-features.first50.preds.jsonl
"""
import json
import sys
from collections import defaultdict


def main(data_path, preds_path):
    rows = {r["id"]: r for r in map(json.loads, open(data_path))}
    groups = defaultdict(list)
    for p in map(json.loads, open(preds_path)):
        row = rows[p["id"]]
        exp, out = row["expected"], p["output"] or {}
        wrong = [k for k in exp if out.get(k) != exp[k]]
        if wrong:
            for trap in row.get("meta", {}).get("traps") or ["no trap"]:
                groups[trap].append((row, out, wrong))
    total = sum(1 for _ in open(data_path))
    n_wrong = len({r["id"] for g in groups.values() for r, _, _ in g})
    print(f"{n_wrong} of {total} items wrong\n")
    for trap, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"## {trap} ({len(items)})")
        for row, out, wrong in items:
            i = row["input"]
            print(f"- {row['id']} [{i['customer_plan']}] {i['subject']!r}: {i['body'][:90]!r}")
            for k in wrong:
                print(f"    {k}: got {out.get(k)!r}, expected {row['expected'][k]!r}")
        print()


if __name__ == "__main__":
    main(*sys.argv[1:3])
