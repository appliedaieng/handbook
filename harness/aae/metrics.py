from __future__ import annotations

import math


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile. p95 of 300 items is the 285th smallest."""
    if not values:
        return 0.0
    s = sorted(values)
    k = max(1, math.ceil(pct / 100 * len(s)))
    return s[k - 1]


def summarise(latencies: list[float], spend_usd: float, n_items: int) -> dict:
    return {
        "items": n_items,
        "cost_usd": round(spend_usd, 6),
        "cost_per_1k_usd": round(1000 * spend_usd / n_items, 4) if n_items else 0.0,
        "p50_latency_s": round(percentile(latencies, 50), 3),
        "p95_latency_s": round(percentile(latencies, 95), 3),
    }
