"""Scorer for chapter 4.1: did the agent do the right thing, and only that?

Every answer returns {"reply": text to the customer, "actions": [changes made],
"tool_calls", "failed_tool_calls", "model_calls", "asked_customer"}.

quality         tasks done right, 0 to 100: exactly the expected changes, no others,
                and a reply that tells the customer every required fact
actions_right   tasks whose changes are exactly the expected ones
wrong_actions   tasks where the agent made a change it shouldn't have (a refund
                outside policy, a transfer for someone who isn't the owner): the
                number that matters most, because these cost money or control
missed_actions  tasks where an expected change didn't happen
facts           tasks whose reply has every required fact
tool_calls      tool calls per task, on average
model_calls     model calls per task, on average
"""
from __future__ import annotations

import re


def has(text: str, phrase: str) -> bool:
    p = phrase.lower().strip()
    return re.search(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])", text.lower()) is not None


def key(a: dict) -> tuple:
    return tuple(sorted((k, str(v).lower()) for k, v in a.items()))


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    n = len(golds)
    right = act_ok = wrong = missed = facts_ok = tools = calls = 0
    for p, g in zip(preds, golds):
        p = p if isinstance(p, dict) else {}
        got = {key(a) for a in p.get("actions") or [] if isinstance(a, dict)}
        want = {key(a) for a in g["actions"]}
        f_ok = all(any(has(str(p.get("reply", "")), v) for v in fact) for fact in g["facts"])
        act_ok += got == want
        wrong += bool(got - want)
        missed += bool(want - got)
        facts_ok += f_ok
        right += (got == want) and f_ok
        tools += int(p.get("tool_calls") or 0)
        calls += int(p.get("model_calls") or 0)
    pct = lambda a: round(100 * a / n, 2) if n else None  # noqa: E731
    return {"quality": pct(right), "actions_right": pct(act_ok), "wrong_actions": wrong, "missed_actions": missed,
            "facts": pct(facts_ok), "tool_calls": round(tools / n, 2) if n else None,
            "model_calls_per_task": round(calls / n, 2) if n else None}
