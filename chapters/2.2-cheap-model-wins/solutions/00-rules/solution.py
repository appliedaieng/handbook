"""Step 0: chapter 2.1's rules (regex lookups, formats fixed in code), unchanged.

No model, so it costs nothing. It shows how far rules get on the harder documents.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from checks import normalise  # noqa: E402

LABEL_RE = r"^\s*(?:{labels})[^:\n]*:\s*(.+)$"


def _after(labels, text):
    m = re.search(LABEL_RE.format(labels=labels), text, re.I | re.M)
    return m.group(1).strip() if m else None


def _symbol(text):
    for mark in ["US$", "CA$", "A$", "€", "£", "Rs ", "EUR", "GBP", "PKR", "CAD", "AUD", "USD", "$"]:
        if mark in text:
            return mark.strip()
    return None


def solve(item: dict, llm) -> dict:
    t = item["document"]
    first = t.splitlines()[0].strip()
    raw = {
        "vendor_name": _after("from", t) or first,
        "invoice_number": _after("invoice no|invoice #", t),
        "invoice_date": _after("date|invoice date", t),
        "due_date": _after("due date|payment due", t),
        "currency": _symbol(t),
        "subtotal": _after("subtotal", t),
        "tax": None,
        "total": _after("total", t),
        "buyer_name": _after("bill to|billed to|customer", t),
    }
    return normalise(raw, t)
