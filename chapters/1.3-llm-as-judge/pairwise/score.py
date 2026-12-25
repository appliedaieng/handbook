"""Scorer for the pairwise judge: which of two drafts is better?

quality = share of pairs answered like the label (the right draft, or "tie"
when both drafts pass). tools/bias.py adds position and length bias.
"""
from __future__ import annotations


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    got = [(p or {}).get("better") if isinstance(p, dict) else None for p in preds]
    want = [g["better"] for g in golds]
    agree = sum(a == b for a, b in zip(got, want))
    picks = [g for g in got if g in ("1", "2")]
    return {"quality": round(100 * agree / len(want), 2),
            "picked_first": round(100 * sum(g == "1" for g in picks) / len(picks), 2) if picks else None}
