"""Write an answer from retrieved articles, with citations, using one model call."""
from __future__ import annotations

import json
import os

MODEL = os.environ.get("AAE_MODEL", "set-me")

PROMPT = """You answer customer questions for Larkspur, a project-management app, using only
the help-centre articles below. Each article starts with its id in square brackets.

{articles}

Question: {question}

Rules:
- Answer in one to three short sentences, using only facts from the articles.
- Cite the id of every article you used.
- If the articles don't answer the question, say "The help centre doesn't cover that." and cite nothing.
- Some articles say they were replaced: never use those.

Answer with JSON only: {{"answer": "...", "sources": ["article-id", ...]}}"""


def answer(llm, question: str, hits: list[dict]) -> dict:
    articles = "\n\n".join(f"[{h['id']}] {h['title']}. {h['body']}" for h in hits)
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=300,
        messages=[{"role": "user", "content": PROMPT.format(articles=articles, question=question)}])
    text = resp.choices[0].message.content or ""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        out = json.loads(text[start:end])
    except ValueError:
        out = {"answer": text.strip(), "sources": []}
    seen = {h["id"] for h in hits}
    sources = [s for s in out.get("sources") or [] if isinstance(s, str) and s in seen]
    return {"answer": str(out.get("answer", "")), "sources": sources, "retrieved": [h["id"] for h in hits]}
