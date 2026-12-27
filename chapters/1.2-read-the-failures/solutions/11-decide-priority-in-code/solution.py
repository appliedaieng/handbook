"""Step 11: the model answers two questions, code applies the priority table.

Error analysis showed 39 of the 48 failures of chapter 1.1's step 10 were the same
mistake: a priority one level too high, because the model treated a small problem
as blocking. Here the model no longer picks a priority. It gives the category and
answers one yes-or-no question, "is it blocking?", with the runbook's own
definition. The priority table in LABELS.md is then applied in code, exactly.
"""
import json
import os
from pathlib import Path

MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (Path(__file__).resolve().parents[3] / "1.1-first-eval-set" / "LABELS.md").read_text()

PROMPT = """You triage support tickets for Larkspur, a project-management app.
Use these rules for the category:

{rules}

Ticket (customer plan: {plan}, channel: {channel})
Subject: {subject}
Body: {body}

Answer two questions:
1. category: one of outage, bug, billing, account_access, how_to, feature_request.
2. blocking: true only if the customer or their team can't work, lost data, was charged
   wrongly, or is about to be locked out. A question, a request, a slow or cosmetic
   problem, or an angry message about any of these is NOT blocking.

Answer with JSON only: {{"category": "...", "blocking": true|false}}"""

CATEGORIES = {"outage", "bug", "billing", "account_access", "how_to", "feature_request"}


def priority(category: str, blocking: bool, plan: str) -> str:
    """The priority table from LABELS.md, in code."""
    if category == "outage":
        return "P1"
    if category == "feature_request":
        return "P4"
    if category == "how_to":
        return "P3" if plan == "enterprise" else "P4"
    if blocking:  # bug, billing, account_access
        return "P1" if plan == "enterprise" else "P2"
    return "P3"


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT.format(
            rules=RULES, plan=item["customer_plan"], channel=item["channel"],
            subject=item["subject"], body=item["body"])}],
        temperature=0,
        max_tokens=64,
    )
    text = resp.choices[0].message.content or ""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        ans = json.loads(text[start:end])
    except ValueError:
        ans = {}
    category = ans.get("category") if ans.get("category") in CATEGORIES else "bug"
    blocking = ans.get("blocking") is True
    return {"category": category, "priority": priority(category, blocking, item["customer_plan"])}
