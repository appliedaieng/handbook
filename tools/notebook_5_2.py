"""Write chapter 5.2's Colab notebook: chapters/5.2-cheaper-and-faster/notebook.ipynb.

    python tools/notebook_5_2.py

Same helpers and cell style as make_notebooks.py. Saved numbers are read from the
chapter's results/ and chapter 2.2's, so rerun this after the model runs.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "5.2-cheaper-and-faster", "5.2", "Make it cheaper and faster", "cost/cheaper-and-faster"
MOCK = '{"v": [null, null, null, null, null, null, null, null, null]}'


def result(path):
    f = ROOT / "chapters" / path
    return json.loads(f.read_text()) if f.exists() else None


def cells():
    start = result("2.2-cheap-model-wins/results/10-flash-lite-31.test.json")
    short = result(f"{CH}/results/10-values-only.test.json")
    says = (f"In the chapter, the full reply averaged **{start['tokens']['completion'] / start['items']:.0f}** output tokens "
            f"per invoice and the values-only reply **{short['tokens']['completion'] / short['items']:.0f}**."
            if start and short else "The chapter's numbers go here once they're measured.")
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "The invoice extractor costs well under a dollar per 1,000 invoices. This chapter tries the usual ways to make it cheaper and faster, and measures each one.",
            "Some of them work, some don't apply to a prompt this short, and one question matters more than all of them: is it worth your time?",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md('''
## 1. Don't pay twice for the same invoice

Suppliers resend invoices. The traffic set is chapter 2.2's 150 test invoices plus 30 resends: 10 identical, 10 scanned again, 10 with a "COPY - resent" stamp. Each cache key in `lib/cache.py` decides which repeats it catches. No model, no key.
'''),
        code('sh(sys.executable, "tools/cache_hits.py")'),
        seen("""Each stricter-to-looser key catches more resends, and "wrong matches" stays 0: no key ever hands one invoice
             another invoice's answer. That column is the one to watch if you loosen a key further. 30 resends in 180 is our
             assumption; count the repeats in your own traffic before you build this."""),
        md('''
## 2. What each change did

Chapter 2.2's step 10 is the starting point. The table reads the chapter's saved runs.
'''),
        code('sh(sys.executable, "tools/table.py")'),
        seen("""Out per call is the reply length in tokens, and on this model output costs six times as much as input. Cached is
             the share of prompt tokens the provider served from its cache at a tenth of the price; it stays at zero unless
             the same long beginning repeats across calls."""),
        md(f'''
## 3. Shorter replies (optional, free key)

Ten dev invoices with the full JSON reply, then with nine values and no key names. {says}
'''),
        code(KEY.replace("MOCK_REPLY", repr(MOCK)).replace("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")),
        code('''
if MODEL_ENV:
    c22 = "../2.2-cheap-model-wins"
    a = run("10-flash-lite-31", f"{c22}/data/dev.jsonl", brief=c22, solutions=f"{c22}/solutions",
            env=MODEL_ENV, extra=MODEL_EXTRA + ("--limit", "10", "--budget", "0.05"))
    b = run("10-values-only", f"{c22}/data/dev.jsonl", brief=c22,
            env=MODEL_ENV, extra=MODEL_EXTRA + ("--limit", "10", "--budget", "0.05"))
    for name, r in [("Full JSON", a), ("Values only", b)]:
        print(f"{name:12} quality {r['quality']:5.1f}  out tokens per invoice {r['tokens']['completion'] / r['items']:5.0f}  "
              f"${r['cost_per_1k_usd']:.3f} per 1,000")
else:
    print("No key: section 2 shows the chapter's saved runs.")
'''),
        seen("""Fewer output tokens is only a saving if quality holds. On ten invoices a quality gap of a few points can be
             chance; the chapter's 150-invoice run is the number to trust."""),
        md('''
## 4. When to stop

Saving money is worth it only when it pays for the time it takes. Put in your own numbers.
'''),
        code('''
COST_PER_1K = 0.39          # dollars per 1,000 invoices now
SAVING = 0.25               # share of that a change would save
INVOICES_A_MONTH = 2000
HOURS_TO_BUILD = 4          # build, test, review, ship
HOURLY_COST = 50            # what an hour of your time costs the company
saved_a_month = COST_PER_1K / 1000 * INVOICES_A_MONTH * SAVING
cost_of_change = HOURS_TO_BUILD * HOURLY_COST
print(f"Saves ${saved_a_month:.2f} a month. Pays back in {cost_of_change / saved_a_month / 12:,.0f} years." if saved_a_month
      else "Saves nothing.")
'''),
        seen("""At these volumes no cost change pays back. Change INVOICES_A_MONTH to 5,000,000 and it does, in weeks. The
             same arithmetic also says where an hour is better spent: on the invoices the model gets wrong, each of which costs
             a person minutes to fix."""),
        md(f'''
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
