"""Group a triage run's failures by kind of mistake, and count them.

    python tools/groups.py DATA.jsonl PREDS.jsonl [DATA.jsonl PREDS.jsonl ...]

Groups: a wrong category (named, e.g. "bug -> outage"), or the right category with a
priority that is too high or too low. Biggest group first, with up to 3 examples
each. Standard library only.
"""
import json
import sys
from collections import defaultdict


def group(expected: dict, got: dict) -> str:
    if got.get("category") != expected["category"]:
        return f"category {expected['category']} -> {got.get('category')}"
    g, o = int(expected["priority"][1]), int(str(got.get("priority", "P9"))[1:] or 9)
    return "priority too high" if o < g else "priority too low"


def main(args):
    groups, total, wrong = defaultdict(list), 0, 0
    for data, preds in zip(args[::2], args[1::2]):
        gold = {d["id"]: d for d in map(json.loads, open(data))}
        for p in map(json.loads, open(preds)):
            total += 1
            d = gold[p["id"]]
            got = p.get("output") or {}
            if got == d["expected"]:
                continue
            wrong += 1
            groups[group(d["expected"], got)].append((d, got))
    print(f"{wrong} of {total} tickets wrong\n")
    for name, items in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        print(f"{len(items):>3}  {100 * len(items) / wrong:3.0f}%  {name}")
        for d, got in items[:3]:
            i = d["input"]
            print(f"       {d['id']} [{i['customer_plan']}] {i['body'][:90]!r} -> expected "
                  f"{d['expected']['category']} {d['expected']['priority']}, got {got.get('category')} {got.get('priority')}")
    return groups


if __name__ == "__main__":
    if len(sys.argv) < 3 or len(sys.argv) % 2 == 0:
        sys.exit(__doc__)
    main(sys.argv[1:])
