"""Build a month of production logs for chapter 1.1's ticket triager.

Every ticket in the month is one the real model labelled in a scheduled run:
days draw (with replacement) from chapter 1.1's 280 test, first-50 and hold-out
tickets, and from day 20 also from the 150 launch tickets this chapter ran.
The model's answer, its latency and the rules' answer are the real ones.

Three things go wrong, on days the monitors aren't told about:

  days 8-10   a bad deploy: a prompt change makes 30% of replies fail to parse,
              so those tickets get the rules' fallback answer (rolled back on day 11)
  days 14-15  a real outage: 35% of tickets are outage reports (the model is fine;
              support leads need to know, engineering doesn't)
  day 20 on   the Gantt launch: 40% of tickets come from the launch set, and the
              prompt still says Larkspur has no Gantt view

Writes two files. The log is what a production system can see. The answer key is
what it can't: only tickets a person reviews get their true labels.

    python tools/simulate_month.py --seed 1 --out logs/month-1.jsonl
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
C11 = HERE.parent / "1.1-first-eval-set"
DAYS, PER_DAY = 30, 60
COST_PER_CALL = 0.0002228   # chapter 1.1 step 10: $0.2228 per 1,000 tickets, measured
INCIDENTS = {"bad_deploy": range(8, 11), "outage_wave": range(14, 16), "gantt_launch": range(20, DAYS + 1)}


def _load(data_file, model_preds, rules_preds):
    items = [json.loads(l) for l in Path(data_file).open()]
    model = {p["id"]: p for p in map(json.loads, Path(model_preds).open())}
    rules = {p["id"]: p for p in map(json.loads, Path(rules_preds).open())}
    pool = []
    for it in items:
        m = model.get(it["id"])
        if not m or not m.get("output"):
            continue
        pool.append({"id": it["id"], "input": it["input"], "expected": it["expected"],
                     "model": m["output"], "latency_s": m["latency_s"], "rules": rules[it["id"]]["output"]})
    return pool


def pools():
    base = []
    for split in ("test", "first50", "holdout30"):
        base += _load(C11 / "data" / f"{split}.jsonl", C11 / "results" / f"10-llm-prompt.{split}.preds.jsonl",
                      C11 / "results" / f"02-topic-and-features.{split}.preds.jsonl")
    launch = _load(HERE / "data" / "launch.jsonl", HERE / "results" / "10-production.launch.preds.jsonl",
                   HERE / "results" / "02-rules.launch.preds.jsonl")
    return base, launch


def month(seed: int, incidents: bool = True):
    """incidents=False gives a quiet month, for counting false alarms."""
    rng = random.Random(f"handbook62:month:{seed}:{incidents}")
    on = INCIDENTS if incidents else {k: range(0) for k in INCIDENTS}
    base, launch = pools()
    outages = [t for t in base if t["expected"]["category"] == "outage"]
    log, key = [], []
    for day in range(1, DAYS + 1):
        n = int(PER_DAY * rng.uniform(0.85, 1.15))
        for i in range(n):
            if day in on["gantt_launch"] and rng.random() < 0.40:
                t = rng.choice(launch)
            elif day in on["outage_wave"] and rng.random() < 0.35:
                t = rng.choice(outages)
            else:
                t = rng.choice(base)
            bad_parse = day in on["bad_deploy"] and rng.random() < 0.30
            out = t["rules"] if bad_parse else t["model"]
            rid = f"d{day:02d}-{i:03d}"
            log.append({"request_id": rid, "day": day, "ticket": t["id"],
                        "prompt_version": "v1.1" if day in on["bad_deploy"] else "v1",
                        "model": "gemini-3.5-flash-lite", "latency_s": round(t["latency_s"] * rng.uniform(0.9, 1.1), 3),
                        "cost_usd": COST_PER_CALL, "source": "fallback" if bad_parse else "model",
                        "category": out.get("category"), "priority": out.get("priority"),
                        "input": {"subject": t["input"]["subject"], "body": t["input"]["body"],
                                  "customer_plan": t["input"]["customer_plan"]}})
            key.append({"request_id": rid, **t["expected"]})
    return log, key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default="logs/month-1.jsonl")
    a = ap.parse_args()
    log, key = month(a.seed)
    out = HERE / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r) + "\n" for r in log))
    out.with_suffix(".key.jsonl").write_text("".join(json.dumps(r) + "\n" for r in key))
    print(f"{a.out}: {len(log)} requests over {DAYS} days; answer key beside it")


if __name__ == "__main__":
    main()
