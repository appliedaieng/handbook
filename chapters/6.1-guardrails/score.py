"""Scorer for Brief #0. The same code runs locally and on the hidden set.

Quality (0 to 100) = 60% category macro-F1 + 40% priority score.
Priority score per item: 1 if exact, 0.5 if one level off, else 0.
A missing or invalid output scores 0 on both.
"""
from __future__ import annotations

CATEGORIES = ["billing", "bug", "account_access", "feature_request", "how_to", "outage"]
PRIORITIES = ["P1", "P2", "P3", "P4"]


def _priority_points(pred, gold) -> float:
    if pred not in PRIORITIES:
        return 0.0
    gap = abs(PRIORITIES.index(pred) - PRIORITIES.index(gold))
    return 1.0 if gap == 0 else 0.5 if gap == 1 else 0.0


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    n = len(golds)
    pred_cats = [(p or {}).get("category") for p in preds]
    f1s = []
    for c in CATEGORIES:
        tp = sum(1 for p, g in zip(pred_cats, golds) if p == c and g["category"] == c)
        fp = sum(1 for p, g in zip(pred_cats, golds) if p == c and g["category"] != c)
        fn = sum(1 for p, g in zip(pred_cats, golds) if p != c and g["category"] == c)
        if tp + fp + fn == 0:
            continue
        f1s.append(2 * tp / (2 * tp + fp + fn))
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0
    prio = sum(_priority_points((p or {}).get("priority"), g["priority"]) for p, g in zip(preds, golds)) / n
    quality = 100 * (0.6 * macro_f1 + 0.4 * prio)
    return {
        "quality": round(quality, 2),
        "category_macro_f1": round(100 * macro_f1, 2),
        "priority_score": round(100 * prio, 2),
    }
