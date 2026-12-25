"""Baseline for Brief #0: keyword rules, no model calls.

Its score on the hidden set is the quality floor. Beat it to be ranked.
"""

KEYWORDS = [
    ("outage", ["down", "blank page", "nothing loads", "none of us", "stopped for all"]),
    ("billing", ["charged", "invoice", "billing", "payment", "refund", "seats"]),
    ("account_access", ["password", "locked out", "2fa", "admin", "sign in", "login"]),
    ("feature_request", ["would be great", "any plans", "feature idea"]),
    ("how_to", ["how do i", "where do i", "guide"]),
]


def solve(item: dict, llm) -> dict:
    text = (item["subject"] + " " + item["body"]).lower()
    category = "bug"
    for cat, words in KEYWORDS:
        if any(w in text for w in words):
            category = cat
            break
    priority = {"outage": "P1", "feature_request": "P4", "how_to": "P4"}.get(category, "P3")
    return {"category": category, "priority": priority}
