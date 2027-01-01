"""How many calls each cache key would save on the traffic set, and whether any key
ever matched two different invoices. No model, no key.

    python tools/cache_hits.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
from cache import KEYS  # noqa: E402

rows = [json.loads(line) for line in (HERE / "data" / "traffic.jsonl").open()]
print(f"{len(rows)} invoices, {sum(1 for r in rows if r['meta'].get('resend_of'))} of them resends\n")
print(f"{'Key':10}{'Model calls':>13}{'Saved':>8}   caught (exact / rescan / banner)   wrong matches")
for name, key in [("none", None)] + KEYS:
    seen, calls, caught, wrong = {}, 0, {"exact": 0, "rescan": 0, "banner": 0}, 0
    for r in rows:
        if key is None:
            calls += 1
            continue
        k = key(r["input"]["document"])
        if k in seen:
            if seen[k] != r["expected"]:
                wrong += 1  # the cache would return another invoice's answer
            kind = r["meta"].get("kind")
            if kind:
                caught[kind] += 1
        else:
            seen[k] = r["expected"]
            calls += 1
    saved = len(rows) - calls
    print(f"{name:10}{calls:>13}{saved:>8}   {caught['exact']:>6} / {caught['rescan']:>6} / {caught['banner']:>6}"
          f"{wrong:>23}")
