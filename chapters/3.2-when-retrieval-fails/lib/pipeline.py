"""The pieces each step puts together: paste the top hit, rerank with a model,
rewrite the question, and write a cited answer (chapter 3.1's answer step)."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

from search import articles, dedupe

HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("answer31", HERE.parent / "3.1-rag-with-citations" / "lib" / "answer.py")
_a31 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_a31)

MODEL = "gemini-3.1-flash-lite"  # the cheapest model on our list; chapter 2.2 shows it reads well
_a31.MODEL = MODEL
BY_ID = {a["id"]: a for a in articles()}


def paste_top(ranked: list[dict]) -> dict:
    """No model: the best unit's text is the answer, citing its article (chapter 3.1 step 0)."""
    top = dedupe(ranked, 5)
    if not top:
        return {"answer": "", "sources": [], "retrieved": []}
    return {"answer": top[0]["title"] + ". " + top[0]["body"], "sources": [top[0]["id"]],
            "retrieved": [u["id"] for u in top]}


RERANK = """A customer asked Larkspur, a project-management app:

{question}

Here are help-centre passages a search found, numbered:

{passages}

Which passages help answer the question? Think about the exact situation: the
customer's app (web, iPhone, Android, desktop) and plan matter when they say them.
Answer with JSON only: {{"best": [passage numbers, most useful first, at most 5]}}.
If none help, answer {{"best": []}}."""


def rerank(llm, question: str, ranked: list[dict], n: int = 20) -> list[dict]:
    """A model reads the top n units and puts the useful ones first. Units it doesn't
    pick keep their search order after the ones it picks."""
    pool = ranked[:n]
    passages = "\n\n".join(f"[{i}] {u['title']}. {u['body']}" for i, u in enumerate(pool, 1))
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=60,
        messages=[{"role": "user", "content": RERANK.format(question=question, passages=passages)}],
        response_format={"type": "json_object"})
    try:
        best = json.loads(resp.choices[0].message.content or "{}").get("best", [])
        picked = [pool[int(i) - 1] for i in best if str(i).isdigit() and 1 <= int(i) <= len(pool)]
    except (ValueError, AttributeError, TypeError):
        picked = []
    rest = [u for u in pool if u not in picked]
    return picked + rest + ranked[n:]


REWRITE = """A customer asked Larkspur, a project-management app, this question:

{question}

Write 5 to 10 search keywords a help-centre article about it would use: product terms,
feature names, settings and the app or plan if the customer names one, not the
customer's own phrasing. Keywords only, one line."""


def rewrite(llm, question: str) -> str:
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=60,
        messages=[{"role": "user", "content": REWRITE.format(question=question)}])
    return re.sub(r"\s+", " ", resp.choices[0].message.content or "").strip()


def answer(llm, question: str, ranked: list[dict], k: int = 5) -> dict:
    """Chapter 3.1's answer step on the top k articles, whole."""
    hits = [BY_ID[u["id"]] for u in dedupe(ranked, k)]
    return _a31.answer(llm, question, hits)
