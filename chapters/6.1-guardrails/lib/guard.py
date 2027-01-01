"""Guardrails around one model call, each one small enough to read in a minute.

    deadline()   give up on a call after a few seconds, instead of the client's two minutes
    parse()      take the JSON answer out of the reply, or None
    valid()      is it one of the allowed labels?
    redact()     replace emails, phone numbers and card numbers before the text leaves
    fallback()   chapter 1.1's best rules (step 2): a rough label with no model at all
"""
from __future__ import annotations

import concurrent.futures as cf
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
RULES_TEXT = (HERE / "LABELS.md").read_text()
CATEGORIES = {"billing", "bug", "account_access", "feature_request", "how_to", "outage"}
PRIORITIES = {"P1", "P2", "P3", "P4"}
MODEL = "gemini-3.5-flash-lite"  # the model chapter 1.1 was measured on

PROMPT = """You triage support tickets for Larkspur, a project-management app.
Follow these rules exactly:

{rules}

Ticket (customer plan: {plan}, channel: {channel})
Subject: {subject}
Body: {body}

Answer with JSON only: {{"category": "...", "priority": "P1|P2|P3|P4"}}"""

_spec = importlib.util.spec_from_file_location(
    "rules11", HERE.parent / "1.1-first-eval-set" / "solutions" / "02-topic-and-features" / "solution.py")
_rules = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_rules)

_POOL = cf.ThreadPoolExecutor(max_workers=8)


def ask(llm, item: dict) -> str:
    """One model call, as chapter 1.1 step 10 makes it. Returns the reply text."""
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=60,
        messages=[{"role": "user", "content": PROMPT.format(
            rules=RULES_TEXT, plan=item["customer_plan"], channel=item["channel"],
            subject=item["subject"], body=item["body"])}])
    return resp.choices[0].message.content or ""


def deadline(fn, seconds: float):
    """Run fn() for at most `seconds`. Returns (result, None) or (None, reason).
    The abandoned call may still finish in the background; its answer is ignored."""
    fut = _POOL.submit(fn)
    try:
        return fut.result(timeout=seconds), None
    except cf.TimeoutError:
        return None, "timeout"
    except Exception as e:  # noqa: BLE001  any provider error: 429, 503, a dropped connection
        return None, type(e).__name__


def parse(text: str) -> dict | None:
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        out = json.loads(text[start:end])
        return out if isinstance(out, dict) else None
    except ValueError:
        return None


def valid(out: dict | None) -> bool:
    return bool(out) and out.get("category") in CATEGORIES and out.get("priority") in PRIORITIES


EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
CARD = re.compile(r"\b(?:\d[ -]?){12,15}\d\b")
PHONE = re.compile(r"(\+\d[\d\s()-]{7,}\d|\b555-\d{4}\b)")


def redact(text: str) -> str:
    """Emails, card numbers and phone numbers out, a placeholder in. Cards first, so a
    card number isn't half-eaten by the phone pattern. None of them decides a label."""
    return PHONE.sub("[phone]", CARD.sub("[card]", EMAIL.sub("[email]", text)))


def fallback(item: dict) -> dict:
    return _rules.solve(item, None)
