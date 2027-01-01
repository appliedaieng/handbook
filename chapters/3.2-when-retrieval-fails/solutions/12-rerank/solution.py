"""Step 12: hybrid search, then a model reorders the top 20 sections (lib/pipeline.py
rerank). The search finds candidates; the reranker reads them against the question,
including which app or plan the customer said."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top, rerank  # noqa: E402
from search import Dense, Keyword, fuse  # noqa: E402

KEY, DENSE = Keyword(by_section=True), Dense(by_section=True)


def solve(item: dict, llm) -> dict:
    q = item["question"]
    return paste_top(rerank(llm, q, fuse(KEY.ranked(q), DENSE.ranked(llm, q))))
