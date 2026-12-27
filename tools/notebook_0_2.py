"""Write chapter 0.2's Colab notebook: chapters/0.2-workbench/notebook.ipynb.

    python tools/notebook_0_2.py

Kept apart from make_notebooks.py so the two can change without stepping on each
other; it uses the same helpers and the same cell style. Section 6's "chapter says"
number is read from results/capped-output.holdout30.json, so rerun this after the
chapter's model run.
"""
import json
from pathlib import Path

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "0.2-workbench", "0.2", "Your workbench in 30 minutes", "start-here/workbench"


def measured():
    f = ROOT / "chapters" / CH / "results" / "capped-output.holdout30.json"
    if not f.exists():
        return None
    r = json.loads(f.read_text())
    return r["quality"], r["cost_per_1k_usd"], r["p95_latency_s"]


def cells():
    m = measured()
    says = (f"The chapter's run scored **{m[0]:.1f}**, at **${m[1]:.2f} per 1,000 tickets** at list price, p95 **{m[2]:.1f} s**."
            if m else "The chapter's number goes here once it's measured.")
    return [
        header(NO, TITLE, CH, SLUG, 10, [
            "Every chapter and every brief runs the same way: your code gets one item and a model client, and returns an answer that gets scored.",
            "Here you set that up with your own free key: check the wiring with a fake model, put a hard cap on what a run can cost, then score one real run.",
            "The example is Larkspur's support tickets from chapter 1.1: each one gets a category and a priority.",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md('''
## 1. Check the wiring for free

A fake model that always answers `bug, P3`, so your code runs end to end without a key or a cent. The chapter reports **28.0** on the 30-ticket holdout.
'''),
        code('''
CH11 = "../1.1-first-eval-set"
r = run("10-llm-prompt", f"{CH11}/data/holdout30.jsonl", brief=CH11, solutions=f"{CH11}/solutions",
        env={"AAE_MODEL": "gemini-3.5-flash-lite"},
        extra=("--mock", "--mock-reply", '{"category": "bug", "priority": "P3"}'))
print(f"quality {r['quality']:.1f}, {r['model_calls']} calls, ${r['cost_usd']:.4f} (fake model, nothing paid)   (chapter: 28.0)")
'''),
        seen("""Your code loaded, built a prompt for all 30 tickets and read 30 answers: the wiring works.
             28.0 is what always giving the same answer scores on this set, so a real system has to beat it by a wide margin."""),
        md('''
## 2. Put a hard cap on every run

Before each call, the harness sets aside the most that call could cost: the prompt plus the longest answer allowed, 4,096 tokens unless your code asks for less. A call that doesn't fit in what's left is refused, so a run never goes over its budget. The table runs chapter 1.1's prompt on 200 tickets with the fake model priced like Gemini 3.5 Flash-Lite, as written and with `max_tokens=64` added.
'''),
        code('sh(sys.executable, "tools/budget_table.py")'),
        seen("""With a one-cent budget the prompt as written made no calls at all: each call set aside about a cent for a
             4,096-token answer that is really about 17 tokens. Capped at 64 tokens, the same cent paid for 53 calls.
             Neither went over. The lesson: cap the answer length in every solution, then set the budget at what you're willing to lose."""),
        md(f'''
## 3. Your first real scored run (optional, free key)

The capped prompt on Gemini 3.5 Flash-Lite, on the 30-ticket holdout: 30 calls, about 3 minutes on the free tier, with a $0.05 cap. {says} Your number may differ by a point or two, because models change.
'''),
        code(KEY.replace("MOCK_REPLY", "'{\"category\": \"bug\", \"priority\": \"P3\"}'")),
        code('''
if MODEL_ENV:
    r = run("capped-output", f"{CH11}/data/holdout30.jsonl", brief=CH11, env=MODEL_ENV, extra=MODEL_EXTRA + ("--budget", "0.05"))
    print(f"Your run: quality {r['quality']:.1f}, ${r['cost_per_1k_usd']:.2f} per 1,000 tickets at list price, "
          f"p95 {r['p95_latency_s']:.1f} s, {r['model_calls']} calls")
else:
    print("No key, so here's the chapter's saved run:", json.load(open("results/capped-output.holdout30.json"))["quality"])
'''),
        seen("""Quality is out of 100 (60% category, 40% priority). The cost is what the run would cost at list price; on the free tier you paid nothing.
             p95 is how long the slowest calls took, ignoring the worst 5%. If p95 is tens of seconds, the free tier is slowing you
             down: stop, and try again after midnight Pacific time, when the daily allowance resets."""),
        md('''
## Your turn

Copy `solutions/capped-output` to `solutions/mine`, delete the labelling rules from the prompt so the model sees only the ticket, and score it below. How much of the score came from the written rules?
'''),
        code('''
import shutil
shutil.copytree("solutions/capped-output", "solutions/mine", dirs_exist_ok=True)
# Edit solutions/mine/solution.py in Colab's file panel (folder icon, left), then run:
if MODEL_ENV:
    r = run("mine", f"{CH11}/data/holdout30.jsonl", brief=CH11, env=MODEL_ENV, extra=MODEL_EXTRA + ("--budget", "0.02"))
    print(f"mine: quality {r['quality']:.1f}")
'''),
        md(f'''
This prepares you for **Brief #0: Support ticket triage**, where your code takes the same shape: `solve(item, llm)` returns the answer for one item.

Next: [1.1 Your first eval set in an afternoon](https://colab.research.google.com/github/{REPO}/blob/main/chapters/1.1-first-eval-set/notebook.ipynb).
'''),
        md(FOOTER.format(title=TITLE, no=NO, url=f"{SITE}/{SLUG}/")),
    ]


def main():
    nb = {"cells": cells(), "metadata": {"colab": {"provenance": []},
                                         "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                         "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 0}
    out = ROOT / "chapters" / CH / "notebook.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n")
    print(out.relative_to(ROOT), len(nb["cells"]), "cells")


if __name__ == "__main__":
    main()
