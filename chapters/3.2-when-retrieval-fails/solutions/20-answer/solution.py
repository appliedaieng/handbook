"""Step 20: the best search from steps 10 to 13, with chapter 3.1's cited answer on
the top 5 articles. Which search it uses is set below after the search steps ran."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import answer, rerank  # noqa: E402
from search import Dense, Keyword, fuse  # noqa: E402

KEY, DENSE = Keyword(by_section=True), Dense(by_section=True)


def solve(item: dict, llm) -> dict:
    q = item["question"]
    return answer(llm, q, rerank(llm, q, fuse(KEY.ranked(q), DENSE.ranked(llm, q))))
