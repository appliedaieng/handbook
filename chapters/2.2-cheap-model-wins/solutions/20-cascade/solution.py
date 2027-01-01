"""Step 20: the cheap model first; the big model only when the answer fails a check.

The check (lib/checks.py) needs no answer key: every required field present,
dates in YYYY-MM-DD, subtotal + tax = total, due date after the issue date,
vendor and buyer different. A failed check sends the document to the big model.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from checks import check  # noqa: E402
from extract import extract  # noqa: E402

CHEAP, BIG = "gemini-3.1-flash-lite", "gemini-3.6-flash"


def solve(item: dict, llm) -> dict:
    doc = item["document"]
    first = extract(llm, CHEAP, doc)
    if not check(first):
        return first
    second = extract(llm, BIG, doc)
    return second if len(check(second)) <= len(check(first)) else first
