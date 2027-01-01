"""Make data/traffic.jsonl: chapter 2.2's 150 test invoices, plus 30 that arrive twice.

Suppliers resend invoices. A month of real traffic has repeats, and a repeat you
send to the model again is money spent twice for the same answer. The 30 resends
come in three kinds, 10 each:

  exact      the same text again (a retry, a second email with the same PDF)
  rescan     the same invoice scanned again: spacing and line endings differ
  banner     a resend with a stamp added at the top, "COPY - resent on ..."

Each resend keeps its original's answer, so scores don't change. 30 of 180 is our
assumption, not a measured rate: count the repeats in your own traffic.

    python generate_traffic.py
"""
import json
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "2.2-cheap-model-wins" / "data" / "test.jsonl"


def rescan(doc: str, rng: random.Random) -> str:
    lines = doc.split("\n")
    out = []
    for line in lines:
        line = re.sub(r" {2,}", lambda m: " " * rng.randint(1, len(m.group()) + 2), line)
        out.append(line + (" " * rng.randint(0, 3)))
    return "\r\n".join(out)


def banner(doc: str, rng: random.Random) -> str:
    day = rng.randint(2, 28)
    return f"COPY - resent on {day:02d}.01.2027\n\n" + doc


def main() -> None:
    rng = random.Random("handbook52:traffic")
    rows = [json.loads(line) for line in SRC.open()]
    picks = rng.sample(range(len(rows)), 30)
    kinds = ["exact"] * 10 + ["rescan"] * 10 + ["banner"] * 10
    out = [dict(r, id="t" + r["id"][1:], meta=dict(r["meta"], resend_of=None)) for r in rows]
    for n, (i, kind) in enumerate(zip(picks, kinds)):
        src = rows[i]
        doc = src["input"]["document"]
        doc = doc if kind == "exact" else rescan(doc, rng) if kind == "rescan" else banner(doc, rng)
        resend = {"id": f"r{n:04d}", "input": dict(src["input"], document=doc), "expected": src["expected"],
                  "meta": dict(src["meta"], resend_of="t" + src["id"][1:], kind=kind)}
        at = next(k for k, r in enumerate(out) if r["id"] == "t" + src["id"][1:])
        pos = rng.randint(at + 1, len(out))  # a resend always comes after its original
        out.insert(pos, resend)
    (HERE / "data").mkdir(exist_ok=True)
    with open(HERE / "data" / "traffic.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(out)} invoices, {sum(1 for r in out if r['meta'].get('resend_of'))} resends")


if __name__ == "__main__":
    main()
