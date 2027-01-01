"""How much could the quality score move by chance? A 95% bootstrap interval.

Resamples the eval set with replacement 2,000 times and rescores the same
predictions each time. Small sets give wide intervals.

    python tools/bootstrap.py data/first50.jsonl results/02-topic-and-features.first50.preds.jsonl
"""
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("score", HERE / "score.py")
score_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score_mod)


def interval(data_path, preds_path, n=2000, seed=0):
    rows = {r["id"]: r for r in map(json.loads, open(data_path))}
    pairs = [(p["output"], rows[p["id"]]["expected"]) for p in map(json.loads, open(preds_path))]
    point = score_mod.score([p for p, _ in pairs], [g for _, g in pairs])["quality"]
    rng = random.Random(seed)
    qs = []
    for _ in range(n):
        sample = [rng.choice(pairs) for _ in pairs]
        qs.append(score_mod.score([p for p, _ in sample], [g for _, g in sample])["quality"])
    qs.sort()
    return point, qs[int(0.025 * n)], qs[int(0.975 * n)]


if __name__ == "__main__":
    point, lo, hi = interval(*sys.argv[1:3])
    print(f"quality {point:.1f}, 95% interval {lo:.1f} to {hi:.1f} (width {hi - lo:.1f} points)")
