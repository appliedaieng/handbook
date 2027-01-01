"""The monitors, and a backtest that scores them on simulated months.

A monitor reads one day of the log (and, for the review monitor, the true labels
of the few tickets a person checked that day) and returns alerts. Days 1 to 7
are the baseline every monitor compares against; alerts start on day 8.

    python tools/monitors.py                 # table: every monitor, 50 months each
    python tools/monitors.py --month 1       # one month, day by day
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate_month import DAYS, INCIDENTS, month  # noqa: E402

CATS = ["billing", "bug", "account_access", "feature_request", "how_to", "outage"]
BASELINE = range(1, 8)
REVIEW_PER_DAY = 20


def by_day(log):
    days = collections.defaultdict(list)
    for r in log:
        days[r["day"]].append(r)
    return days


def mix(rows):
    c = collections.Counter(r["category"] for r in rows)
    n = sum(c.values()) or 1
    return {k: c[k] / n for k in CATS}


def psi(p, q):
    """Population stability index: how far today's label mix is from the baseline's."""
    eps = 1e-3
    return sum((max(p[k], eps) - max(q[k], eps)) * math.log(max(p[k], eps) / max(q[k], eps)) for k in CATS)


def p95(xs):
    xs = sorted(xs)
    return xs[int(0.95 * (len(xs) - 1))]


def wilson_low(k, n, z=1.96):
    if n == 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


class Context:
    """What the monitors can see: the log, and the labels of reviewed tickets only."""

    def __init__(self, log, key, seed, per_day=REVIEW_PER_DAY):
        self.per_day = per_day
        self.days = by_day(log)
        self.key = {k["request_id"]: k for k in key}
        rng = random.Random(f"review:{seed}")
        self.reviewed = {d: rng.sample(rows, min(per_day, len(rows))) for d, rows in self.days.items()}
        base = [r for d in BASELINE for r in self.days[d]]
        self.base_words, self.base_n = words(base), len(base)
        self.base_mix = mix(base)
        self.base_p95 = p95([r["latency_s"] for r in base])
        self.base_fallback = sum(r["source"] == "fallback" for r in base) / len(base)
        rv = [r for d in BASELINE for r in self.reviewed[d]]
        self.base_acc = sum(self.right(r) for r in rv) / len(rv)

    def right(self, r):
        k = self.key[r["request_id"]]
        return r["category"] == k["category"] and r["priority"] == k["priority"]

    def review_acc(self, day, window=3):
        rows = [r for d in range(max(8, day - window + 1), day + 1) for r in self.reviewed[d]]
        return sum(self.right(r) for r in rows), len(rows)


def window_mix(c, day, width=2):
    return mix([r for d in range(max(8, day - width + 1), day + 1) for r in c.days[d]])


_CAL = {}


def calibrated():
    """Thresholds set on 20 quiet months (seeds 1001 to 1020, never used in the
    backtest): the level a quiet day passes 99 times in 100."""
    if not _CAL:
        psis, drops = [], {20: [], 50: []}
        for seed in range(1001, 1021):
            log, key = month(seed, incidents=False)
            for n in drops:
                c = Context(log, key, seed, per_day=n)
                for d in range(8, DAYS + 1):
                    k, m = c.review_acc(d)
                    drops[n].append(k / m - c.base_acc)
                    if n == 20:
                        psis.append(psi(window_mix(c, d), c.base_mix))
        psis.sort()
        _CAL["psi"] = psis[int(0.99 * (len(psis) - 1))]
        for n, xs in drops.items():
            xs.sort()
            _CAL[f"drop{n}"] = xs[int(0.01 * (len(xs) - 1))]
    return _CAL


# Each monitor: (context, day) -> list of (signal, who it goes to)
def m00_nothing(c, day):
    return []


def m10_health(c, day):
    rows, out = c.days[day], []
    fb = sum(r["source"] == "fallback" for r in rows) / len(rows)
    if fb > max(0.05, 3 * c.base_fallback):
        out.append(("fallbacks", "engineering"))
    if p95([r["latency_s"] for r in rows]) > 2 * c.base_p95:
        out.append(("latency", "engineering"))
    return out


def m11_mix_untuned(c, day):
    """A threshold from a blog post (0.1), on one day of tickets."""
    return [("label mix", "support leads")] if psi(mix(c.days[day]), c.base_mix) > 0.10 else []


def m12_mix_tuned(c, day):
    """Two days of tickets, threshold from quiet months."""
    return [("label mix", "support leads")] if psi(window_mix(c, day), c.base_mix) > calibrated()["psi"] else []


def m13_review_20(c, day):
    k, n = c.review_acc(day)
    return [("reviewed quality", "engineering")] if k / n - c.base_acc < calibrated()["drop20"] else []


def m14_review_50(c, day):
    k, n = c.review_acc(day)
    return [("reviewed quality", "engineering")] if k / n - c.base_acc < calibrated()["drop50"] else []


WORD = __import__("re").compile(r"[a-z][a-z']{3,}")
STOP = set("this that with have from they what your when there their would about which just been were will".split())


def words(rows):
    c = collections.Counter()
    for r in rows:
        c.update(set(WORD.findall((r["input"]["subject"] + " " + r["input"]["body"]).lower())) - STOP)
    return c


def m15_word_jumps(c, day):
    """A word in at least 10% of the last two days' tickets, and at least 3 times as
    common as in the baseline. (One day and 8% gave 11 false alarms a month.)"""
    rows = [r for d in range(max(8, day - 1), day + 1) for r in c.days[d]]
    today, n = words(rows), len(rows)
    jumped = [w for w, k in today.items() if k / n >= 0.10 and k / n >= 3 * (c.base_words[w] + 1) / c.base_n]
    return [(f"new words: {', '.join(sorted(jumped)[:3])}", "product and support leads")] if jumped else []


def m20_all(c, day):
    return (m10_health(c, day) + m12_mix_tuned(c, day) + m14_review_50(c, day) + m15_word_jumps(c, day))


MONITORS = {"00-nothing": (m00_nothing, 20), "10-health": (m10_health, 20),
            "11-mix-untuned": (m11_mix_untuned, 20), "12-mix-tuned": (m12_mix_tuned, 20),
            "13-review-20": (m13_review_20, 20), "14-review-50": (m14_review_50, 50),
            "15-word-jumps": (m15_word_jumps, 20), "20-all-together": (m20_all, 50)}


def run(name, seed, incidents=True):
    monitor, per_day = MONITORS[name]
    log, key = month(seed, incidents)
    c = Context(log, key, seed, per_day)
    return {day: monitor(c, day) for day in range(8, DAYS + 1)}, c


def backtest(name, months=50):
    delay = {k: [] for k in INCIDENTS}
    false_alarms = []
    for seed in range(1, months + 1):
        alerts, _ = run(name, seed)
        for inc, days in INCIDENTS.items():
            hit = [d for d in days if alerts.get(d)]
            delay[inc].append(hit[0] - days[0] if hit else None)
        quiet, _ = run(name, seed, incidents=False)
        false_alarms.append(sum(1 for d, a in quiet.items() if a))
    return delay, false_alarms


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", type=int)
    ap.add_argument("--months", type=int, default=50)
    ap.add_argument("--save")
    a = ap.parse_args()
    if a.month:
        alerts, c = run("20-all-together", a.month)
        print(f"baseline: reviewed accuracy {c.base_acc:.0%}, p95 {c.base_p95:.2f}s, fallbacks {c.base_fallback:.1%}")
        for day in range(8, DAYS + 1):
            rows = c.days[day]
            k, n = c.review_acc(day)
            true_acc = sum(c.right(r) for r in rows) / len(rows)
            fb = sum(r["source"] == "fallback" for r in rows) / len(rows)
            print(f"day {day:2}  {len(rows):3} tickets  true {true_acc:4.0%}  reviewed(3d) {k / n:4.0%}  "
                  f"fallbacks {fb:4.0%}  mix {psi(mix(rows), c.base_mix):.2f}  {', '.join(s for s, _ in alerts[day])}")
        return
    results = {}
    print(f"thresholds from quiet months: {calibrated()}")
    print(f"{'Monitor':18}{'Bad deploy':>21}{'Outage wave':>21}{'Gantt launch':>21}{'False alarms':>14}")
    for name in MONITORS:
        delay, fa = backtest(name, a.months)
        cells = []
        for inc in INCIDENTS:
            got = [d for d in delay[inc] if d is not None]
            miss = len(delay[inc]) - len(got)
            cells.append("missed" if not got else (f"+{statistics.median(got):.0f} days" if statistics.median(got) else "same day") + (f", {miss} missed" if miss else ""))
        results[name] = {"delay": delay, "false_alarm_days_per_23": fa}
        print(f"{name:18}{cells[0]:>21}{cells[1]:>21}{cells[2]:>21}{statistics.mean(fa):>9.1f} days")
    if a.save:
        Path(a.save).write_text(json.dumps(results))


if __name__ == "__main__":
    main()
