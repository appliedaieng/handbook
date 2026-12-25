"""Step 2: fix the category, using what the first eval set taught us.

Three changes, each tied to failures we read in the first 50 tickets:
- Only the first topic counts: cut the text at "also".
- "How do I ... <a feature we don't have>" is a feature request (LABELS.md list).
- Billing and sign-in questions stay billing and access, even when phrased "how do I".
Priority rules are unchanged from step 1.
"""
import re

MISSING = ["gantt", "time tracking", "timer", "timesheet", "hours per task", "dark mode", "dark theme",
           "night mode", "webhook", "offline", "without internet", "budget"]
EXISTING = ["recurring", "repeat", "every monday", "csv", "spreadsheet", "export", "calendar", "custom field",
            "column", "guest", "external client", "slack"]

OUTAGE = ["down", "blank page", "nothing loads", "spinner", "spin forever", "timeout", "unable to reach",
          "can't open anything", "cant open anything", "can't sync", "cant sync", "stopped for", "500 error",
          "none of us", "whole team", "entire office", "every user", "everyone"]
MANY = ["all", "every", "whole", "entire", "none of", "team", "colleagues", "office", "company", "staff"]
BILLING = ["charged", "invoice", "billing", "payment", "refund", "seats", "receipt", "vat", "discount",
           "upgrade", "purchase order", "non-payment", "pay for"]
ACCESS = ["password", "locked out", "2fa", "admin", "sign in", "sign out", "log in", "login", "sso",
          "authenticator", "account doesnt exist", "account doesn't exist", "workspace owner", "set up our workspace"]
FEATURE_ASK = ["would be great", "any plans", "feature idea", "any chance", "please add", "roadmap",
               "we need", "absolutely need"]
HOW_TO = ["how do i", "where do i", "where is", "guide", "possible", "can i", "can external", "is there a way",
          "do custom fields", "want task updates"]

BLOCKING = ["can't work", "can't do any", "lost", "gone", "disappeared", "vanished", "reverted",
            "nobody", "stuck", "can't save", "won't save", "fails", "twice", "duplicate", "copies",
            "locked", "suspended", "can't add", "can't approve", "unusable", "empty file", "can't close",
            "won't approve", "need to send", "doesnt exist", "doesn't exist", "can't log", "cant log"]


def first_topic(text: str) -> str:
    return re.split(r"\balso\b", text, maxsplit=1)[0]


def has(text, words):
    return any(w in text for w in words)


def category_of(text: str) -> str:
    t = first_topic(text)
    if has(t, OUTAGE) and has(t, MANY):
        return "outage"
    if has(t, BILLING):
        return "billing"
    if has(t, ACCESS):
        return "account_access"
    if has(t, MISSING):
        return "feature_request"
    if has(t, FEATURE_ASK):
        return "feature_request"
    if has(t, HOW_TO) or has(t, EXISTING) and "?" in t:
        return "how_to"
    return "bug"


def solve(item: dict, llm) -> dict:
    text = (item["subject"] + " " + item["body"]).lower().replace("’", "'")
    category = category_of(text)
    plan = item["customer_plan"]
    if category == "outage":
        priority = "P1"
    elif category in ("bug", "billing", "account_access"):
        blocking = has(first_topic(text), BLOCKING)
        priority = ("P1" if plan == "enterprise" else "P2") if blocking else "P3"
    elif category == "how_to":
        priority = "P3" if plan == "enterprise" else "P4"
    else:
        priority = "P4"
    return {"category": category, "priority": priority}
