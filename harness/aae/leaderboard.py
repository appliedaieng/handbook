"""Build a brief's leaderboard from its scored submissions, for the website.

Input: JSON Lines, one scored submission per line:
    {"builder": "...", "league": "starter|pro", "model": "...", "quality": 81.2,
     "cost_per_1k_usd": 0.42, "p95_latency_s": 1.3, "submitted_at": "2027-02-14T10:00:00Z",
     "chosen": false, "writeup_score": null, "verified": false, "show_name": true}

Per builder, the ranked build is the one they chose for the final ranking, or
else their best. Each row also carries the builder's first and best quality in
this brief, so the page can show improvement. Builders who haven't opted in to
showing their name appear as "Builder <n>". Ranking is rank.py's.

    python -m aae leaderboard results/brief-1.jsonl --floor 47.2 --brief "Brief #1: Invoice extraction" \
        --status open --split public --out ../site/src/data/leaderboards/brief-1.json
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone

from .rank import rank

LEAGUES = ("starter", "pro")


def build(subs: list[dict], floor: float, brief: str, status: str, split: str) -> dict:
    by_builder = defaultdict(list)
    for s in subs:
        by_builder[(s["league"], s["builder"])].append(s)
    leagues = {lg: [] for lg in LEAGUES}
    anon = defaultdict(int)
    for (league, builder), items in sorted(by_builder.items()):
        items.sort(key=lambda s: s.get("submitted_at", ""))
        chosen = [s for s in items if s.get("chosen")]
        pick = chosen[-1] if chosen else max(items, key=lambda s: (s["quality"], -s["cost_per_1k_usd"]))
        if not pick.get("show_name"):
            anon[league] += 1
        leagues[league].append({
            "builder": builder if pick.get("show_name") else f"Builder {anon[league]}",
            "model": pick.get("model", ""),
            "quality": pick["quality"],
            "cost_per_1k_usd": pick["cost_per_1k_usd"],
            "p95_latency_s": pick["p95_latency_s"],
            "writeup_score": pick.get("writeup_score"),
            "verified": bool(pick.get("verified")),
            "first_quality": items[0]["quality"],
            "best_quality": max(s["quality"] for s in items),
            "improvement": round(max(s["quality"] for s in items) - items[0]["quality"], 2),
            "submissions": len(items),
        })
    out = {"brief": brief, "status": status, "split": split, "floor": floor,
           "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), "leagues": {}}
    for lg, rows in leagues.items():
        ranked = rank(rows, floor)
        below = sorted((r for r in rows if r["quality"] <= floor), key=lambda r: -r["quality"])
        out["leagues"][lg] = {"ranked": ranked, "below_floor": len(below)}
    return out
