"""Write chapter 1.2's Colab notebook: chapters/1.2-read-the-failures/notebook.ipynb.

    python tools/notebook_1_2.py

Same helpers and cell style as make_notebooks.py. The model step's "chapter says"
numbers are read from results/ (10-llm-prompt.fresh30.json, 11-decide-priority-in-code.fresh30.json),
so rerun this after the chapter's model run.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "1.2-read-the-failures", "1.2", "Read the failures first", "evals/read-the-failures"


def result(name):
    f = ROOT / "chapters" / CH / "results" / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def cells():
    r10, r11 = result("10-llm-prompt.fresh30"), result("11-decide-priority-in-code.fresh30")
    says = (f"On the same 30 tickets the chapter measured **{r10['quality']:.1f}** for step 10 and **{r11['quality']:.1f}** for step 11."
            if r10 and r11 else "The chapter's numbers go here once they're measured.")
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "Chapter 1.1 ended with one prompt that labels Larkspur's support tickets well, but still gets 40 of 250 wrong.",
            "Before changing anything, you read every wrong answer, write a note on each, and sort the notes into groups.",
            "Then you fix only the biggest group, and test the fix on 30 new tickets nobody has read.",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md('''
## 1. Read every failure, before you count anything

This writes chapter 1.1's 8 failures on its first 50 hand-written tickets to a spreadsheet, one row each, with empty "note" and "group" columns. Read the ticket, not just the two labels.
'''),
        code('''
import csv
CH11 = "../1.1-first-eval-set"
os.makedirs("my_results", exist_ok=True)
sh(sys.executable, "tools/failure_sheet.py", f"{CH11}/data/first50.jsonl",
   f"{CH11}/results/10-llm-prompt.first50.preds.jsonl", "my_results/first50_failures.csv")
for row in csv.DictReader(open("my_results/first50_failures.csv")):
    print(f"{row['id']:5} [{row['plan']:10}] {row['subject'][:22]:22} | {row['body'][:70]:70} | want {row['expected']:<16} got {row['got']}")
'''),
        seen("""Each line is one ticket the model got wrong. Most have the right category and a priority one level too high:
             a typo or a stuck counter treated as if it stopped someone working. Writing that down as a note, before
             naming a group, keeps you from squeezing every failure into the first explanation you thought of."""),
        md('''
## 2. Count the groups

The same failures, plus the 32 on chapter 1.1's 200 generated tickets, sorted by kind of mistake. The chapter reports 40 failures: **33** priority too high, **5** bug called an outage, and two single ones.
'''),
        code('''
sh(sys.executable, "tools/groups.py", f"{CH11}/data/test.jsonl", f"{CH11}/results/10-llm-prompt.test.preds.jsonl",
   f"{CH11}/data/first50.jsonl", f"{CH11}/results/10-llm-prompt.first50.preds.jsonl")
'''),
        seen("""One group holds 82% of the failures, so one fix could remove most of them. The 5 bug-or-outage cases are one
             ticket where the runbook's own rule is unclear: a better prompt can't fix that, a clearer rule can. Two groups of
             one ticket each aren't worth a change yet, because any prompt edit risks the other 248 tickets."""),
        md(f'''
## 3. The fix, on 30 tickets nobody has read (optional, free key)

Step 11 stops asking the model for a priority. The model gives the category and answers one question, "is this blocking?", and code applies the runbook's priority table exactly. This runs chapter 1.1's prompt (step 10) and step 11 on 30 fresh tickets: 60 calls, about 5 minutes on the free tier. {says} On 30 tickets, a few points either way can be chance.
'''),
        code(KEY.replace("MOCK_REPLY", repr('{"category": "bug", "blocking": false, "priority": "P3"}'))),
        code('''
STEPS = [("10-llm-prompt", f"{CH11}/solutions"), ("11-decide-priority-in-code", "solutions")]
if MODEL_ENV:
    for step, sols in STEPS:
        r = run(step, "data/fresh30.jsonl", brief=CH11, solutions=sols, env=MODEL_ENV, extra=MODEL_EXTRA + ("--budget", "0.05"))
        print(f"{step:28} quality {r['quality']:5.1f}, ${r['cost_per_1k_usd']:.2f} per 1,000 tickets, p95 {r['p95_latency_s']:.1f} s")
else:
    for step, _ in STEPS:
        p = Path(f"results/{step}.fresh30.json")
        print(f"{step:28} chapter's saved run:", json.load(open(p))["quality"] if p.exists() else "not measured yet")
'''),
        seen("""Quality is out of 100 (60% category, 40% priority). The fresh 30 are the honest test, because nobody looked at
             them while writing step 11. If step 11 is higher, moving the table into code fixed what the notes said was wrong.
             If p95 is tens of seconds, the free tier is slowing you down: try again after midnight Pacific time."""),
        md('''
## 4. Did the fix break something else?

Group step 11's failures the same way. "Priority too high" should shrink. Watch for a new group: "priority too low" would mean the model now says "not blocking" too often.
'''),
        code('''
preds = "my_results/11-decide-priority-in-code.fresh30.preds.jsonl"
if Path(preds).exists():
    sh(sys.executable, "tools/groups.py", "data/fresh30.jsonl", preds)
else:
    print("Run section 3 with a key first.")
'''),
        seen("""A fix is only a fix if the mistakes it removes outnumber the ones it adds. Reading the new failures tells you
             what to do next, the same way the first reading did."""),
        md('''
## Your turn

Open `my_results/first50_failures.csv` (folder icon, left, then download), write a note on each row before you fill in a group, then count. If your biggest group is more than half the failures, fix only that. If no group is bigger than a quarter, read more failures before changing anything.
'''),
        md(f'''
This prepares you for **every brief**, and for the write-up, where "what we got wrong and why" is a scored part.

Back to [the Handbook]({SITE}/).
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
