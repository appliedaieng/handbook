"""Baseline for Brief #1: regular expressions, no model calls.

Its score on the hidden set is the quality floor. Beat it to be ranked.
"""
import re

LABEL_RE = r"^\s*(?:{labels})[^:\n]*:\s*(.+)$"


def _after(labels, text):
    m = re.search(LABEL_RE.format(labels=labels), text, re.I | re.M)
    return m.group(1).strip() if m else None


def _num(s):
    if not s:
        return None
    s = re.sub(r"[^\d.,]", "", s)
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def _date(s):
    if not s:
        return None
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.search(r"(\d{2})[/.](\d{2})[/.](\d{4})", s)
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


def _currency(text):
    for code, marks in [("EUR", ["€", "EUR"]), ("GBP", ["£", "GBP"]), ("PKR", ["Rs ", "PKR"]),
                        ("CAD", ["CA$", "CAD"]), ("AUD", ["A$", "AUD"])]:
        if any(m in text for m in marks):
            return code
    return "USD"


def solve(item: dict, llm) -> dict:
    t = item["document"]
    first = t.splitlines()[0].strip()
    vendor = _after("from", t) or first
    return {
        "vendor_name": vendor,
        "invoice_number": _after("invoice no|invoice #", t),
        "invoice_date": _date(_after("date|invoice date", t)),
        "due_date": _date(_after("due date|payment due", t)),
        "currency": _currency(t),
        "subtotal": _num(_after("subtotal", t)),
        "tax": None,
        "total": _num(_after("total", t)),
        "buyer_name": _after("bill to|billed to|customer", t),
    }
