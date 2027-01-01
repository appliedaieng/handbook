"""Estimate 1: measure tokens on a sample, still one call per invoice.

Average prompt and reply tokens per call over the sample, priced at the planned
model, times one call per invoice. Better numbers, same plan.
"""


def estimate(system: str, plan: dict, usage: list[dict], docs, price, prompt_for) -> dict:
    u = [x["usage"] for x in usage]
    calls = sum(x["calls"] - x["failed_calls"] for x in u) or 1
    pt = sum(x["prompt_tokens"] for x in u) / calls
    ct = sum(x["completion_tokens"] for x in u) / calls
    p = price(plan["model"])
    per_item = (pt * p["input"] + ct * p["output"]) / 1e6
    return {"per_1k": per_item * 1000, "prompt_tokens": pt, "completion_tokens": ct, "calls_per_item": 1.0}
