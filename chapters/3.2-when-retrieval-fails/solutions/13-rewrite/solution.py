"""Step 13: chapter 3.1's question rewrite in front of step 12. The keyword search
runs on the question plus the model's help-centre keywords; the embedding search on
the question; then fusion and the reranker."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top, rerank, rewrite  # noqa: E402
from search import Dense, Keyword, fuse  # noqa: E402

KEY, DENSE = Keyword(by_section=True), Dense(by_section=True)


def solve(item: dict, llm) -> dict:
    q = item["question"]
    ranked = fuse(KEY.ranked(q + " " + rewrite(llm, q)), DENSE.ranked(llm, q))
    return paste_top(rerank(llm, q, ranked))
