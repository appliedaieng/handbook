"""Write chapter 5.1's Colab notebook: chapters/5.1-price-before-you-ship/notebook.ipynb.

    python tools/notebook_5_1.py

Same helpers and cell style as make_notebooks.py. "The chapter says" numbers are read
from results/estimates.json (tools/compare.py), so rerun this after the sample run.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "5.1-price-before-you-ship", "5.1", "Price your AI feature before you ship it", "cost/price-before-you-ship"
MOCK = ('{"vendor_name": null, "invoice_number": null, "invoice_date": null, "due_date": null, "currency": null, '
        '"subtotal": null, "tax": null, "total": null, "buyer_name": null}')


def est():
    f = ROOT / "chapters" / CH / "results" / "estimates.json"
    return json.loads(f.read_text()) if f.exists() else {}


def cells():
    e = est().get("10-flash-lite-31", {})
    m = (e.get("measured") or {}).get("per_1k")
    nap = (e.get("estimates") or {}).get("e00_napkin", {}).get("per_1k")
    says = (f"The chapter's napkin says **${nap:.2f}** per 1,000 invoices for Gemini 3.1 Flash-Lite; the measured bill "
            f"on 150 test invoices was **${m:.2f}**." if m and nap else "The chapter's numbers go here once they're measured.")
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "The invoice extractor from chapter 2.2 works. Before it ships, finance wants to know what it costs.",
            "You'll price it three ways from 20 invoices, check each guess against a real bill, then build the pricing sheet a customer conversation needs.",
            "No key needed for most of it: the chapter's saved runs are in the repo.",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md(f'''
## 1. The napkin

The quickest estimate needs no model at all: build the exact prompt you'd send for one invoice, count its characters, divide by 4 for tokens, assume the reply is as long as `max_tokens` allows, and multiply by the listed price. {says}
'''),
        code('''
sys.path.insert(0, "tools")
from common import prompt_for, price, sample_docs
doc = sample_docs(1)[0]
prompt = prompt_for(doc, "full")
p = price("gemini-3.1-flash-lite")
tokens_in, tokens_out = len(prompt) / 4, 300
per_1k = (tokens_in * p["input"] + tokens_out * p["output"]) / 1e6 * 1000
print(f"Prompt: {len(prompt):,} characters, about {tokens_in:,.0f} tokens (the invoice itself is {len(doc):,} characters)")
print(f"Price: ${p['input']} in, ${p['output']} out per million tokens")
print(f"Napkin: ${per_1k:.3f} per 1,000 invoices, with the reply at its 300-token ceiling")
'''),
        seen("""Most of the prompt is the rules, not the invoice: every call pays for them again. The napkin's weak spot is the
             reply. 300 tokens is the ceiling we set, not what the model writes, and output costs six times as much as input here."""),
        md('''
## 2. Four estimates against the real bill

Each estimator in `estimators/` reads the same 20-invoice sample and guesses the cost per 1,000 invoices. The measured bill is chapter 2.2's run on its 150 test invoices. This uses the runs saved in the repo, so it needs no key.
'''),
        code('sh(sys.executable, "tools/compare.py")'),
        seen("""Read the error in brackets. The napkin is off because it guesses the reply length. Measuring tokens per call fixes
             that for one-call systems but not for the cascade, which sometimes calls a second, pricier model. Cost per item
             counts every call at its own model's price. The range says how far 20 invoices could be from the truth."""),
        md('''
## 3. Your own sample (optional, free key)

This runs Gemini 3.1 Flash-Lite on the first 10 dev invoices: 10 calls, under a minute. The gateway writes what each invoice's calls used into the predictions file.
'''),
        code(KEY.replace("MOCK_REPLY", repr(MOCK)).replace("gemini-3.5-flash-lite", "gemini-3.1-flash-lite")),
        code('''
if MODEL_ENV:
    r = run("10-flash-lite-31", "../2.2-cheap-model-wins/data/dev.jsonl", brief="../2.2-cheap-model-wins",
            solutions="../2.2-cheap-model-wins/solutions", env=MODEL_ENV, extra=MODEL_EXTRA + ("--limit", "10", "--budget", "0.05"))
    usage = [json.loads(l)["usage"] for l in open("my_results/10-flash-lite-31.dev.preds.jsonl")]
    calls = sum(u["calls"] for u in usage)
    print(f"{len(usage)} invoices, {calls} calls")
    print(f"Per call: {sum(u['prompt_tokens'] for u in usage) / calls:.0f} tokens in, {sum(u['completion_tokens'] for u in usage) / calls:.0f} out")
    print(f"Your estimate: ${1000 * sum(u['cost_usd'] for u in usage) / len(usage):.3f} per 1,000 invoices")
else:
    print("No key: section 2 used the chapter's saved sample.")
'''),
        seen("""Compare your per-call reply tokens with the napkin's 300. If your number of calls is above 10, the free tier
             turned some calls away and the client retried them; those retries cost nothing, because a refused call isn't billed."""),
        md('''
## 4. The pricing sheet

What each system costs a customer a month, at three sizes, and what to charge so the model bill stays a small share of the price. Change the numbers and rerun.
'''),
        code('''
VOLUMES = [300, 2000, 10000]   # invoices a month: a small, a typical and a large customer
MARGIN = 0.8                   # the model bill should be at most 20% of what you charge
HEADROOM = 1.5                 # room for retries, busy months and price rises
sh(sys.executable, "tools/sheet.py", "--volumes", *VOLUMES, "--margin", MARGIN, "--headroom", HEADROOM)
'''),
        seen("""The monthly column is the one a customer conversation uses. Headroom is there because the inputs move: Gemini 3.6
             Flash doubled in price on 1 January 2027, and a sheet priced the day before would be underwater on anything that uses it."""),
        md('''
## Your turn

Google raises a price again. Double the 3.1 Flash-Lite prices in `../../harness/aae/prices.json` (file panel, left), rerun section 4, and see which charge per 1,000 changes. Then put the file back.
'''),
        code('sh("git", "diff", "--stat", "../../harness/aae/prices.json")'),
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
