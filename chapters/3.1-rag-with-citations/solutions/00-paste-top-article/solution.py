"""Step 0: no model. Search the help centre and paste the best article as the answer.

This is what a plain search box gives a customer. It answers when the right article
comes first and its text happens to state the fact, and it never says "I don't know".
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from search import BM25, load  # noqa: E402

INDEX = BM25(load())


def solve(item: dict, llm) -> dict:
    hits = INDEX.search(item["question"], k=5)
    if not hits:
        return {"answer": "I couldn't find an article about that.", "sources": [], "retrieved": []}
    top = hits[0]
    return {"answer": f"{top['title']}. {top['body']}", "sources": [top["id"]], "retrieved": [h["id"] for h in hits]}
