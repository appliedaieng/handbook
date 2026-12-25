"""Where does a judge go wrong? Pass rate by kind of draft, and for the pairwise
judge, position and length bias.

    python tools/bias.py data/replies.jsonl results/10-pass-fail.preds.jsonl
    python tools/bias.py data/pairs.jsonl results/20-pairwise.preds.jsonl
"""
import json
import sys
from collections import defaultdict

KINDS = {"A": "correct, short", "B": "correct, padded", "C": "one wrong fact",
         "D": "no answer or invented", "E": "padded, wrong fact buried"}


def replies(rows, preds):
    by = defaultdict(lambda: [0, 0])
    for r in rows:
        v = (preds.get(r["id"]) or {}).get("verdict")
        by[r["meta"]["kind"]][0] += v == "pass"
        by[r["meta"]["kind"]][1] += 1
    print(f"{'draft':<30}{'n':>4}{'passed':>9}")
    for k in sorted(by):
        p, n = by[k]
        print(f"{k} {KINDS[k]:<28}{n:>4}{100 * p / n:>8.0f}%")
    rate = {k: by[k][0] / by[k][1] for k in by}
    print(f"\nlength bias (padded minus short pass rate, both correct): {100 * (rate['B'] - rate['A']):+.0f} points")
    if "E" in rate:
        print(f"buried errors (pass rate, padded wrong minus short wrong): {100 * (rate['E'] - rate['C']):+.0f} points")


def pairs(rows, preds):
    groups = defaultdict(dict)
    for r in rows:
        groups[(r["meta"]["topic"], r["meta"]["pair"])][r["meta"]["order"]] = (r, (preds.get(r["id"]) or {}).get("better"))
    flips = longer = ties_total = 0
    for (topic, kind), both in groups.items():
        if len(both) < 2:
            continue
        (r1, a), (r2, b) = both["good_first"], both["good_second"]
        # Consistent = the same draft wins (or tie) whichever slot it's in.
        consistent = (a == "tie" and b == "tie") or (a == "1" and b == "2") or (a == "2" and b == "1")
        flips += not consistent
        if kind == "short_vs_padded":
            for r, v in ((r1, a), (r2, b)):
                ties_total += 1
                longer += v == r["meta"]["longer"]
    n = sum(1 for v in groups.values() if len(v) == 2)
    picks = [v for v in preds.values() if v and v.get("better") in ("1", "2")]
    print(f"pairs asked both ways: {n}")
    print(f"position flips (a different winner when the drafts swap places): {flips} of {n}")
    print(f"picked draft 1 when it picked one: {100 * sum(p['better'] == '1' for p in picks) / max(1, len(picks)):.0f}%")
    print(f"both correct, picked the padded one: {longer} of {ties_total} (right answer: tie)")


if __name__ == "__main__":
    rows = [json.loads(l) for l in open(sys.argv[1])]
    preds = {p["id"]: p["output"] for p in map(json.loads, open(sys.argv[2]))}
    (pairs if "reply_1" in rows[0]["input"] else replies)(rows, preds)
