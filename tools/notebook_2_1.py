"""Write chapter 2.1's Colab notebook: chapters/2.1-structured-extraction/notebook.ipynb.

    python tools/notebook_2_1.py

Same helpers and cell style as make_notebooks.py. The model step's "chapter says"
numbers are read from results/ (13-validate-and-retry.test.json and the steps before
it), so rerun this after the chapter's model run.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "2.1-structured-extraction", "2.1", "Structured extraction that holds up", "extraction/structured-extraction"
MOCK = ('{"vendor_name": null, "invoice_number": null, "invoice_date": null, "due_date": null, "currency": null, '
        '"subtotal": null, "tax": null, "total": null, "buyer_name": null}')


def result(step):
    f = ROOT / "chapters" / CH / "results" / f"{step}.test.json"
    return json.loads(f.read_text()) if f.exists() else None


def cells():
    r13 = result("13-validate-and-retry")
    says = (f"On all 200 test invoices the chapter's step 13 scored **{r13['quality']:.1f}**, at "
            f"**${r13['cost_per_1k_usd']:.2f} per 1,000 invoices** at list price."
            if r13 else "The chapter's model numbers go here once they're measured.")
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "A small distributor types nine fields from every supplier invoice into its books: who sent it, the number, the dates, the currency, subtotal, tax, total and who it's billed to.",
            "The invoices come as scanned text, in four languages, in any layout. Some have discounts, some are part paid, some write €4.995,67 for 4,995.67 euros.",
            "Here you score rules first, see why fixing formats in code is worth points, then let a model read the invoice and a check catch its wrong answers.",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md('''
## 1. Rules, no model

Step 0 finds a label like `Total:` and takes what follows. Step 1 reads the same text but passes every date, amount and currency through one careful `normalise()` function. The chapter reports **44.6** and **51.1** on the 200 test invoices: the share of the 1,800 fields that are right.
'''),
        code('''
for step, chapter_says in [("00-regex", 44.6), ("01-regex-normalised", 51.1)]:
    r = run(step, "data/test.jsonl")
    print(f"{step:22} quality {r['quality']:5.1f}   (chapter: {chapter_says})")
'''),
        seen("""Step 1 reads exactly the same text as step 0 and gains six and a half points only by turning dates and
             amounts into the right values. Parsing formats is code's job: it's free, exact and testable."""),
        md('''
## 2. Where the points are lost

Accuracy for each field, overall and for each kind of tricky invoice, for step 1.
'''),
        code('sh(sys.executable, "tools/fields.py", "data/test.jsonl", "my_results/01-regex-normalised.test.preds.jsonl")'),
        seen("""Read across a row to see which fields a kind of invoice breaks. Tax is 0 everywhere, because the rules never
             look for it. Buyer is 0 on the 31 invoices not in English: an English-only test set would have hidden that completely."""),
        md('''
## 3. How much could the score move by chance?
'''),
        code('sh(sys.executable, "tools/bootstrap.py", "data/test.jsonl", "my_results/01-regex-normalised.test.preds.jsonl")'),
        seen("""The interval is the range the score would likely land in on another 200 invoices like these. Step 1's gain
             over step 0 is bigger than the interval is wide, so it's a real gain, not luck."""),
        md(f'''
## 4. Let a model read the invoice (optional, free key)

Step 13 sends the invoice and the labelling rules to Gemini 3.5 Flash-Lite with a JSON schema, passes the answer through `normalise()`, then runs a check that needs no answer key: subtotal plus tax must equal the total, dates must be real, the due date can't come before the issue date. If the check fails, it asks the model once more. Here it runs on the first 30 test invoices: about 30 to 40 calls, about 4 minutes on the free tier. {says} Thirty invoices give a rougher number than 200.
'''),
        code(KEY.replace("MOCK_REPLY", repr(MOCK))),
        code('''
if MODEL_ENV:
    r = run("13-validate-and-retry", "data/test.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA + ("--limit", "30", "--budget", "0.10"))
    print(f"Your run on 30 invoices: quality {r['quality']:.1f}, {r['model_calls']} calls, "
          f"${r['cost_per_1k_usd']:.2f} per 1,000 invoices at list price, p95 {r['p95_latency_s']:.1f} s, failed docs {r['failed_items']}")
else:
    p = Path("results/13-validate-and-retry.test.json")
    print("No key, so here's the chapter's saved run:", json.load(open(p))["quality"] if p.exists() else "not measured yet")
'''),
        seen("""Quality counts fields, so a document whose answer breaks the schema scores zero on all nine. More calls than
             invoices means the check flagged some answers and the model was asked again. If p95 is tens of seconds, the free
             tier is slowing you down: try again after midnight Pacific time, when the daily allowance resets."""),
        md('''
## 5. How good is the check?

A retry can only fix what the check flags. Precision is how often a flag is a real error; recall is how many wrong answers it catches. This runs on your model answers if you have them, otherwise on step 1's.
'''),
        code('''
preds = "my_results/13-validate-and-retry.test.preds.jsonl"
if not Path(preds).exists():
    preds = "my_results/01-regex-normalised.test.preds.jsonl"
sh(sys.executable, "tools/checker.py", "data/test.jsonl", preds)
'''),
        seen("""The check flags none of the 200 correct answers, so a flag always means something is wrong. On step 1 it flags
             almost everything, because the rules never fill in tax: a check only helps against a system that is mostly right."""),
        md('''
## Your turn

Add one rule to `check()` in `lib/checks.py` that would catch a wrong value we don't catch yet (an idea: the invoice number shouldn't equal the total). Then rerun section 5 and see whether recall goes up while the correct answers still pass.
'''),
        code('''
# Edit lib/checks.py in Colab's file panel (folder icon, left), then rerun the cell in section 5.
sh(sys.executable, "-c", "import sys; sys.path.insert(0, 'lib'); import checks; print('check() loads fine')")
'''),
        md(f'''
This prepares you for **Brief #1: Invoice and receipt extraction**: the same nine fields and the same scorer, on a hidden set you never see.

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
