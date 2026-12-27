"""Step 1: step 0, but replaced articles are left out of the search index.

Three articles describe old behaviour and say so in their title. A search engine
doesn't know "replaced" means "wrong now"; cleaning the index is a one-line fix.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from search import BM25, load  # noqa: E402

INDEX = BM25(load(skip_replaced=True))


def solve(item: dict, llm) -> dict:
    hits = INDEX.search(item["question"], k=5)
    if not hits:
        return {"answer": "I couldn't find an article about that.", "sources": [], "retrieved": []}
    top = hits[0]
    return {"answer": f"{top['title']}. {top['body']}", "sources": [top["id"]], "retrieved": [h["id"] for h in hits]}
