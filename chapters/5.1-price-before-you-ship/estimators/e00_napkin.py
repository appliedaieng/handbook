"""Estimate 0, the napkin: characters / 4 for the prompt, max_tokens for the reply,
one call per invoice, at the planned model's listed price.

This is chapter 0.1's estimate_cost.py method. It needs no model calls, only the
prompt you plan to send and a few real documents.
"""
from statistics import mean

MAX_TOKENS = 300  # what lib/extract.py asks for; the reply can't be longer


def estimate(system: str, plan: dict, usage: list[dict], docs: list[str], price, prompt_for) -> dict:
    p = price(plan["model"])
    prompt_tokens = mean(len(prompt_for(d, plan["rules"])) / 4 for d in docs)
    per_item = (prompt_tokens * p["input"] + MAX_TOKENS * p["output"]) / 1e6
    return {"per_1k": per_item * 1000, "prompt_tokens": prompt_tokens, "completion_tokens": MAX_TOKENS,
            "calls_per_item": 1.0}
