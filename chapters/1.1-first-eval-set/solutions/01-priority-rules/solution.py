"""Step 1: same keyword categories, but priority follows the runbook.

The first eval set showed that v1 gives every bug, billing and access ticket P3,
so it never raises a P1 or P2 except for outages. The runbook (LABELS.md) says
priority depends on whether the customer is blocked and on their plan.
"""
KEYWORDS = [
    ("outage", ["down", "blank page", "nothing loads", "none of us", "stopped for all"]),
    ("billing", ["charged", "invoice", "billing", "payment", "refund", "seats"]),
    ("account_access", ["password", "locked out", "2fa", "admin", "sign in", "login"]),
    ("feature_request", ["would be great", "any plans", "feature idea"]),
    ("how_to", ["how do i", "where do i", "guide"]),
]

# Signs the customer can't work, lost data, was charged wrongly or is about to be locked out.
BLOCKING = ["can't work", "can't do any", "lost", "gone", "disappeared", "vanished", "reverted",
            "nobody", "stuck", "can't save", "won't save", "fails", "twice", "duplicate",
            "locked", "suspended", "can't add", "can't approve", "unusable", "empty file", "can't close"]


def solve(item: dict, llm) -> dict:
    text = (item["subject"] + " " + item["body"]).lower()
    category = "bug"
    for cat, words in KEYWORDS:
        if any(w in text for w in words):
            category = cat
            break
    plan = item["customer_plan"]
    if category == "outage":
        priority = "P1"
    elif category in ("bug", "billing", "account_access"):
        blocking = any(w in text for w in BLOCKING)
        priority = ("P1" if plan == "enterprise" else "P2") if blocking else "P3"
    elif category == "how_to":
        priority = "P3" if plan == "enterprise" else "P4"
    else:
        priority = "P4"
    return {"category": category, "priority": priority}
