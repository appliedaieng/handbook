"""Write chapter 3.1's Colab notebook: chapters/3.1-rag-with-citations/notebook.ipynb.

    python tools/notebook_3_1.py

Same helpers and cell style as make_notebooks.py. The model steps' "chapter says"
numbers are read from results/ (10-answer-with-citations.test.json and
11-rewrite-the-search.test.json), so rerun this after the chapter's model run.
"""
import json

from make_notebooks import REPO, ROOT, SETUP, KEY, FOOTER, SITE, code, header, md, seen

CH, NO, TITLE, SLUG = "3.1-rag-with-citations", "3.1", "RAG with citations, measured", "rag/rag-with-citations"


def result(name):
    f = ROOT / "chapters" / CH / "results" / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def cells():
    r10, r11 = result("10-answer-with-citations.test"), result("11-rewrite-the-search.test")
    says = (f"The chapter measured **{r10['quality']:.1f}** for step 10 and **{r11['quality']:.1f}** for step 11 on the same 40 questions."
            if r10 and r11 else "The chapter's numbers go here once they're measured.")
    return [
        header(NO, TITLE, CH, SLUG, 15, [
            "Larkspur's support team wants a help bot that answers customers from the help centre and links the articles it used, so an agent can check any answer in one click.",
            "RAG means search first, then let a model write the answer from what the search found. It can fail in three places: the search, the answer, and the links.",
            "Here you score each part on its own: try the search yourself, see what a plain search box scores, then let a model answer and cite.",
        ], ""),
        code(SETUP.format(chapter=CH, repo=REPO), fold="Setup: get the code and data (about 10 seconds)"),
        md('''
## 1. Try the search yourself

The help centre has 40 short articles; three are old versions marked "replaced". This is BM25, the keyword ranking behind most search boxes. Change the question and run it again.
'''),
        code('''
sys.path.insert(0, "lib")
from search import BM25, load
index = BM25(load(skip_replaced=True))
question = "Our card bounced. Will we lose our data?"   # try: "Can a contractor see our board without paying?"
for i, hit in enumerate(index.search(question, k=5), 1):
    print(f"{i}. {hit['id']:28} {hit['title']}")
'''),
        seen("""The article that answers this is "When a payment fails", and it isn't in the results at all: the customer
             said "card bounced", and keyword search only matches the words people use. Customers rarely use the help
             centre's own words, which is the problem the last step in this notebook tries to fix."""),
        md('''
## 2. What a search box scores today

Step 0 pastes the top article as the answer and cites it. Step 1 does the same with the replaced articles left out of the index. The chapter reports **65.0** and **67.5** on the 40 test questions.
'''),
        code('''
def n(x):
    return "    -" if x is None else f"{x:5.1f}"   # "-" when there's nothing to count, e.g. no citations at all

for step, chapter_says in [("00-paste-top-article", 65.0), ("01-skip-replaced", 67.5)]:
    r = run(step, "data/test.jsonl")
    print(f"{step:22} quality {n(r['quality'])}  recall@5 {n(r['recall_at_5'])}  facts {n(r['facts'])}  "
          f"citations right {n(r['citation_precision'])}  says 'not covered' {n(r['abstain'])}   (chapter: {chapter_says})")
'''),
        seen("""Recall at 5 is how often a supporting article is in the top 5 results: the most a model could ever cite.
             Facts is whether the answer contains what the question needs. A search box never says "I don't know", so it
             scores 0 on the 4 questions the help centre doesn't cover."""),
        md(f'''
## 3. A model answers and cites (optional, free key)

Step 10 sends the question and the top 5 articles, each with its id, and asks for a short answer that cites every article it used, or "The help centre doesn't cover that." Step 11 first asks the model for help-centre words for the question, then searches with them. Both on the 40 test questions: about 120 calls, about 10 minutes on the free tier. {says}
'''),
        code(KEY.replace("MOCK_REPLY", repr('{"answer": "The help centre doesn\'t cover that.", "sources": []}'))),
        code('''
STEPS = ["10-answer-with-citations", "11-rewrite-the-search"]
if MODEL_ENV:
    for step in STEPS:
        r = run(step, "data/test.jsonl", env=MODEL_ENV, extra=MODEL_EXTRA + ("--budget", "0.10"))
        print(f"{step:26} quality {n(r['quality'])}  recall@5 {n(r['recall_at_5'])}  facts {n(r['facts'])}  "
              f"citations right {n(r['citation_precision'])}  'not covered' {n(r['abstain'])}  ${r['cost_per_1k_usd']:.2f}/1,000")
else:
    for step in STEPS:
        p = Path(f"results/{step}.test.json")
        print(f"{step:26} chapter's saved run:", json.load(open(p))["quality"] if p.exists() else "not measured yet")
'''),
        seen("""Quality only counts an answer as right if it has the facts, cites at least one article, and every cited article
             really supports it, or if it correctly says the help centre doesn't cover the question. Step 11 should raise recall
             at 5: if the search finds more right articles, the model has more to answer from."""),
        md('''
## 4. Read three answers

Numbers hide what customers actually read. These are three of your step 10 answers, or step 1's if you ran no model.
'''),
        code('''
preds = Path("my_results/10-answer-with-citations.test.preds.jsonl")
if not preds.exists():
    preds = Path("my_results/01-skip-replaced.test.preds.jsonl")
questions = {r["id"]: r for r in map(json.loads, open("data/test.jsonl"))}
for p in list(map(json.loads, open(preds)))[:3]:
    q = questions[p["id"]]
    print("Q:", q["input"]["question"])
    print("A:", p["output"]["answer"][:300])
    print("cited:", p["output"]["sources"], "  should cite one of:", q["expected"]["sources"] or "nothing (not covered)", "\\n")
'''),
        seen("""Check each citation the way a support agent would: does the cited article really say what the answer says?
             A right answer with a wrong link can't be checked, and a wrong answer with the right link still misleads."""),
        md('''
## Your turn

Add five questions a real customer might ask, in their words, to a copy of `data/test.jsonl` with the articles that answer them, plus one the help centre can't answer. Run step 1 on them and look at recall at 5 before you write any prompt.
'''),
        md(f'''
This prepares you for **Brief #2: RAG with citations**, where citation precision is scored beside the answer.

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
