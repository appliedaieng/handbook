"""Scorer for chapter 1.3: how well does a judge agree with the human labels?

quality      = share of replies where the judge's verdict matches the label (0 to 100)
catch_rate   = share of failing replies the judge fails (what a judge is for)
false_pass   = share of failing replies the judge passes (what reaches customers)
kappa        = Cohen's kappa: agreement above what guessing at the judge's own
               pass rate would give. 0 means no better than chance.
"""
from __future__ import annotations


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    n = len(golds)
    got = [(p or {}).get("verdict") if isinstance(p, dict) else None for p in preds]
    want = [g["verdict"] for g in golds]
    agree = sum(a == b for a, b in zip(got, want))
    fails = [i for i, w in enumerate(want) if w == "fail"]
    caught = sum(got[i] == "fail" for i in fails)
    flagged = sum(g == "fail" for g in got)
    # Cohen's kappa on two labels; a missing verdict counts as "pass" (it wouldn't block a reply).
    j = ["fail" if g == "fail" else "pass" for g in got]
    po = sum(a == b for a, b in zip(j, want)) / n
    pj, pw = sum(x == "pass" for x in j) / n, sum(x == "pass" for x in want) / n
    pe = pj * pw + (1 - pj) * (1 - pw)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 0.0
    return {
        "quality": round(100 * agree / n, 2),
        "catch_rate": round(100 * caught / len(fails), 2) if fails else None,
        "false_pass": round(100 * (len(fails) - caught) / len(fails), 2) if fails else None,
        "fail_precision": round(100 * caught / flagged, 2) if flagged else None,
        "kappa": round(kappa, 3),
    }
