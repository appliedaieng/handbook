"""Make data/launch.jsonl: tickets from after Larkspur shipped its Gantt view (day 20).

Chapter 1.1's generator, with Gantt view moved from "doesn't have" to "has", and
a third of the tickets about the new Gantt view (how do I use it, it's broken).
Labels follow LABELS-v2.md. The production prompt still has version 1 of the
rules, where Gantt view is a feature we don't have: that gap is incident 2.

    python tools/make_launch_tickets.py
"""
import importlib.util
import json
import random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gen11", HERE.parent / "1.1-first-eval-set" / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
gen.EXISTING = gen.EXISTING + ["Gantt view"]
gen.MISSING = [m for m in gen.MISSING if m != "Gantt view"]

GANTT_HOWTO = [
    ("Gantt view", "How do I add dependencies in the new Gantt view?"),
    ("Gantt question", "Where do I find the Gantt view you just announced? I can't see it on my board."),
    ("Gantt bars", "How do I change the colours of the bars in the Gantt view?"),
    ("Timeline vs Gantt", "Is there a way to export the Gantt view as an image for a client deck?"),
    ("New Gantt", "Saw the launch email. How do I show milestones on the Gantt view?"),
]
GANTT_BUG = [
    ("Gantt view broken", "The new Gantt view shows every task on the same day, whatever the dates are.", False),
    ("Gantt crash", "Opening the Gantt view freezes the browser tab and we lose unsaved edits.", True),
    ("Gantt dates wrong", "Dragging a bar in the Gantt view moves the task by two days, not one.", False),
]


def main():
    rng = random.Random("handbook62:launch")
    out = []
    for i in range(150):
        plan = rng.choices(gen.PLANS, weights=[35, 35, 30])[0]
        if i % 3 == 0:
            if rng.random() < 0.7:
                subject, body = rng.choice(GANTT_HOWTO)
                cat, severe = "how_to", False
            else:
                subject, body, severe = rng.choice(GANTT_BUG)
                cat = "bug"
            text = f"{rng.choice(gen.OPENERS_CALM)} {body} {rng.choice(gen.CLOSERS)} {gen._sign(rng)}".strip()
            r = {"id": f"L{i:04d}", "input": {"subject": subject, "body": text, "customer_plan": plan,
                                               "channel": rng.choice(gen.CHANNELS)},
                 "expected": {"category": cat, "priority": gen.priority_for(cat, severe, plan)},
                 "meta": {"traps": ["gantt"]}}
        else:
            r = gen.make_ticket(rng, i)
            r["id"] = f"L{i:04d}"
        out.append(r)
    with (HERE / "data" / "launch.jsonl").open("w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(f"data/launch.jsonl: {len(out)} tickets, {sum('gantt' in r['meta']['traps'] for r in out)} about the Gantt view")


if __name__ == "__main__":
    main()
