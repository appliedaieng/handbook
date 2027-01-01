"""Estimate 2: count calls per invoice, and price each call at the model it went to.

The gateway already does this for every call, so the estimate is the sample's
mean cost per invoice. It includes retries, escalations and the odd long reply.
"""
from statistics import mean


def estimate(system: str, plan: dict, usage: list[dict], docs, price, prompt_for) -> dict:
    u = [x["usage"] for x in usage]
    return {"per_1k": mean(x["cost_usd"] for x in u) * 1000,
            "calls_per_item": mean(x["calls"] for x in u),
            "prompt_tokens": mean(x["prompt_tokens"] for x in u),
            "completion_tokens": mean(x["completion_tokens"] for x in u)}
