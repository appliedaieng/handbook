"""Scorer for Brief #1. The same code runs locally and on the hidden set.

Quality (0 to 100) = share of fields correct, across all documents and all
nine fields. A missing or invalid output scores 0 on every field.
"""
from __future__ import annotations

import re

FIELDS = ["vendor_name", "invoice_number", "invoice_date", "due_date", "currency",
          "subtotal", "tax", "total", "buyer_name"]
AMOUNTS = {"subtotal", "tax", "total"}


def _norm_text(v) -> str:
    s = re.sub(r"\s+", " ", str(v)).strip().lower()
    return s.lstrip("#").strip()


def field_correct(field: str, pred, gold) -> bool:
    if gold is None:
        return pred is None or pred == ""
    if pred is None:
        return False
    if field in AMOUNTS:
        try:
            return abs(float(pred) - float(gold)) <= 0.0100001
        except (TypeError, ValueError):
            return False
    if field in ("invoice_date", "due_date", "currency"):
        return str(pred).strip().upper() == str(gold).upper()
    return _norm_text(pred) == _norm_text(gold)


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    per_field = {f: 0 for f in FIELDS}
    for p, g in zip(preds, golds):
        if not isinstance(p, dict):
            continue  # missing or invalid output: every field wrong
        for f in FIELDS:
            if field_correct(f, p.get(f), g[f]):
                per_field[f] += 1
    n = len(golds)
    quality = 100 * sum(per_field.values()) / (n * len(FIELDS))
    out = {"quality": round(quality, 2)}
    out.update({f"{f}_acc": round(100 * c / n, 2) for f, c in per_field.items()})
    return out
