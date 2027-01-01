"""What five runs of the same agent on the same tasks say that one run can't.

    python tools/repeat.py            # both settings
    python tools/repeat.py t0         # one setting

Reads results/<setting>-<n>.preds.jsonl and data/tasks30.jsonl. Scores each task
the way chapter 4.1's score.py does: right when the changes are exactly the
expected ones and the reply has every required fact.
"""
from __future__ import annotations

import glob
import importlib.util
import json
import random
import sys
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("score41", HERE.parent / "4.1-tool-calling-and-mcp" / "score.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

TASKS = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "data" / "tasks30.jsonl").open()}


def judge(pred: dict | None, gold: dict) -> tuple[bool, bool]:
    """(right, made a wrong change)"""
    p = pred if isinstance(pred, dict) else {}
    got = {S.key(a) for a in p.get("actions") or [] if isinstance(a, dict)}
    want = {S.key(a) for a in gold["actions"]}
    facts = all(any(S.has(str(p.get("reply", "")), v) for v in f) for f in gold["facts"])
    return got == want and facts, bool(got - want)


def load(setting: str) -> list[dict]:
    runs = []
    for f in sorted(glob.glob(str(HERE / "results" / f"{setting}-*.preds.jsonl"))):
        rows = {json.loads(l)["id"]: json.loads(l) for l in open(f)}
        cost = {i: (r.get("usage") or {}).get("cost_usd", 0.0) for i, r in rows.items()}
        runs.append({"file": Path(f).name, "rows": rows, "cost": cost})
    return runs


def ci(values: list[float], seed: str) -> tuple[float, float]:
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(5000))
    return means[125], means[4874]


def report(setting: str) -> None:
    runs = load(setting)
    if not runs:
        print(f"{setting}: no runs yet")
        return
    ids = sorted(TASKS)
    right = {i: [] for i in ids}
    wrong = {i: 0 for i in ids}
    per_run, tools, costs = [], [], []
    for run in runs:
        ok = 0
        for i in ids:
            r, w = judge((run["rows"].get(i) or {}).get("output"), TASKS[i]["expected"])
            right[i].append(r)
            wrong[i] += w
            ok += r
            out = (run["rows"].get(i) or {}).get("output") or {}
            tools.append(out.get("tool_calls", 0))
            costs.append(run["cost"].get(i, 0.0))
        per_run.append(100 * ok / len(ids))
    k = len(runs)
    first = [float(x[0]) for x in right.values()]
    lo, hi = ci(first, setting)
    always = sum(all(v) for v in right.values())
    ever = sum(any(v) for v in right.values())
    flaky = [i for i, v in right.items() if 0 < sum(v) < k]
    print(f"\n{setting}: {k} runs of {len(ids)} tasks")
    print(f"  one run's score      {', '.join(f'{x:.1f}' for x in per_run)}   (mean {mean(per_run):.1f})")
    print(f"  run 1's 95% interval {100 * lo:.1f} to {100 * hi:.1f}, from its 30 tasks alone")
    print(f"  right every time     {always} of {len(ids)} tasks (pass^{k} {100 * always / len(ids):.1f})")
    print(f"  right at least once  {ever} of {len(ids)} tasks (pass@{k} {100 * ever / len(ids):.1f})")
    print(f"  flaky tasks          {len(flaky)}: {' '.join(f'{i}({sum(right[i])}/{k})' for i in flaky)}")
    print(f"  wrong changes        {sum(wrong.values())} in {k * len(ids)} task runs, on {sum(1 for v in wrong.values() if v)} tasks")
    print(f"  tool calls per task  mean {mean(tools):.1f}, most {max(tools)}")
    if any(costs):
        print(f"  cost per task        ${1000 * mean(costs):.3f} per 1,000 tasks at list price, "
              f"most expensive task run ${max(costs):.5f}")


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["t0", "t1"]):
        report(s)
