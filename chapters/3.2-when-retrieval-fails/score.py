"""Scorer for chapter 3.2 (chapter 3.1's, with replaced articles found by their year suffix): retrieval, answers and citations, each measured on its own.

Every answer returns {"answer": text, "sources": [cited article ids], "retrieved": [ids
it looked at, best first]}.

quality            share of questions answered right, 0 to 100. Answerable: every fact
                   is in the answer, at least one article is cited, and every cited
                   article is one that supports the answer. Unanswerable: the answer
                   says the help centre doesn't cover it, and cites nothing.
recall_at_1/3/5    answerable questions where a supporting article is in the first
                   1, 3 or 5 retrieved (retrieval alone, before any answer is written)
facts              answerable questions whose answer contains every fact
citation_precision cited articles that support the answer, over all citations
citation_recall    answerable questions citing at least one supporting article
abstain            unanswerable questions where the answer says so and cites nothing
stale_cited        answers that cite a replaced article
"""
from __future__ import annotations

import re

NOT_COVERED = re.compile(r"(not (covered|in|mentioned|something)|doesn't (say|cover|mention)|does not (say|cover|mention)|"
                         r"no (article|information)|couldn't find|could not find|can't find|cannot find|"
                         r"don't (know|have)|isn't (covered|mentioned))", re.I)


def has(text: str, phrase: str) -> bool:
    """Phrase in text, case-insensitive, not inside a longer word ("no" doesn't match "know")."""
    return re.search(r"(?<![a-z0-9])" + re.escape(phrase.lower()) + r"(?![a-z0-9])", text.lower()) is not None


def score(preds: list[dict | None], golds: list[dict]) -> dict:
    right = facts_ok = cit_hits = cit_total = cit_any = abst = stale = 0
    hits = {1: 0, 3: 0, 5: 0}
    answerable = sum(g["answerable"] for g in golds)
    for p, g in zip(preds, golds):
        p = p if isinstance(p, dict) else {}
        answer, cited, seen = str(p.get("answer", "")), list(p.get("sources") or []), list(p.get("retrieved") or [])
        stale += any(re.search(r"-20\d\d$", c) for c in cited)
        if g["answerable"]:
            gold = set(g["sources"])
            for k in hits:
                hits[k] += bool(gold & set(seen[:k]))
            f_ok = all(any(has(answer, v) for v in fact) for fact in g["facts"])
            good = [c for c in cited if c in gold]
            facts_ok += f_ok
            cit_hits, cit_total, cit_any = cit_hits + len(good), cit_total + len(cited), cit_any + bool(good)
            right += f_ok and bool(cited) and len(good) == len(cited)
        else:
            ok = not cited and bool(NOT_COVERED.search(answer))
            abst += ok
            right += ok
    n, un = len(golds), len(golds) - answerable
    pct = lambda a, b: round(100 * a / b, 2) if b else None  # noqa: E731
    return {
        "quality": pct(right, n),
        "recall_at_1": pct(hits[1], answerable), "recall_at_3": pct(hits[3], answerable), "recall_at_5": pct(hits[5], answerable),
        "facts": pct(facts_ok, answerable),
        "citation_precision": pct(cit_hits, cit_total),
        "citation_recall": pct(cit_any, answerable),
        "abstain": pct(abst, un),
        "stale_cited": stale,
    }
