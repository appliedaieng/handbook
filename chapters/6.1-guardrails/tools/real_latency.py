"""How often real calls were slow or failed, across the handbook's own model runs.

Reads the --preds files our scheduled runs wrote (one line per item, with its
latency and error) and counts items over 10 and 30 seconds. Steps with no model
call (every item under half a second) are skipped.

    python tools/real_latency.py path/to/*.preds.jsonl
    python tools/real_latency.py --save results/real-runs.json path/to/*.preds.jsonl
"""
import argparse
import collections
import json
from pathlib import Path


def summarise(paths):
    rows = []
    for path in paths:
        preds = [json.loads(line) for line in Path(path).open()]
        lat = sorted(p.get("latency_s") or 0 for p in preds)
        if not lat or lat[-1] < 0.5:
            continue
        errs = collections.Counter(str(p["error"]) for p in preds if p.get("error"))
        rows.append({"file": Path(path).name, "items": len(preds), "p50_s": round(lat[len(lat) // 2], 2),
                     "max_s": round(lat[-1], 1), "over_10s": sum(x > 10 for x in lat),
                     "over_30s": sum(x > 30 for x in lat), "errors": dict(errs)})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--save")
    a = ap.parse_args()
    rows = summarise(a.paths)
    total = {k: sum(r[k] for r in rows) for k in ("items", "over_10s", "over_30s")}
    for r in rows:
        print(f"{r['file'][:58]:58} {r['items']:>5} {r['p50_s']:>6}s {r['max_s']:>6}s {r['over_10s']:>4} {r['over_30s']:>4} {r['errors'] or ''}")
    print(f"{'total':58} {total['items']:>5} {'':>7} {'':>7} {total['over_10s']:>4} {total['over_30s']:>4}")
    if a.save:
        Path(a.save).write_text(json.dumps({"rows": rows, "total": total}, indent=1))


if __name__ == "__main__":
    main()
