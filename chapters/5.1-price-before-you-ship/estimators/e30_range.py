"""Estimate 3: estimate 2 with a range. 20 invoices is a small sample, so say how wrong it could be.

Bootstrap: draw 20 invoices from the sample with replacement, 10,000 times, and
take the middle 90% of the mean costs. The seed is fixed, so it prints the same range every run.
"""
import random
from statistics import mean

from e20_cost_per_item import estimate as point


def estimate(system: str, plan: dict, usage: list[dict], docs, price, prompt_for) -> dict:
    costs = [x["usage"]["cost_usd"] * 1000 for x in usage]
    rng = random.Random("handbook51:" + system)
    means = sorted(mean(rng.choices(costs, k=len(costs))) for _ in range(10_000))
    out = point(system, plan, usage, docs, price, prompt_for)
    out.update(low=means[500], high=means[9499])
    return out
