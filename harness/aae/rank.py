"""Leaderboard ranking, as the brief format defines it.

1. Builds below the quality floor aren't ranked.
2. The rest are sorted into frontier layers on quality versus cost. Layer 1 is
   every build that no other build beats on both quality (higher) and cost
   (lower). Remove it; the next frontier is layer 2, and so on.
3. Inside a layer, higher quality ranks first. Quality within 0.5 points is a
   tie, broken by lower p95 latency.
"""
from __future__ import annotations

from functools import cmp_to_key

TIE = 0.5


def _dominates(a, b) -> bool:
    return (a["quality"] >= b["quality"] and a["cost_per_1k_usd"] <= b["cost_per_1k_usd"]
            and (a["quality"] > b["quality"] or a["cost_per_1k_usd"] < b["cost_per_1k_usd"]))


def rank(results: list[dict], floor: float) -> list[dict]:
    pool = [dict(r) for r in results if r["quality"] > floor]
    ranked, layer = [], 1
    while pool:
        front = [a for a in pool if not any(_dominates(b, a) for b in pool if b is not a)]

        def cmp(a, b):
            if abs(a["quality"] - b["quality"]) <= TIE:
                return (a["p95_latency_s"] > b["p95_latency_s"]) - (a["p95_latency_s"] < b["p95_latency_s"])
            return -1 if a["quality"] > b["quality"] else 1

        for r in sorted(front, key=cmp_to_key(cmp)):
            r["layer"] = layer
            ranked.append(r)
        pool = [a for a in pool if a not in front]
        layer += 1
    for i, r in enumerate(ranked, 1):
        r["rank"] = i
    return ranked
