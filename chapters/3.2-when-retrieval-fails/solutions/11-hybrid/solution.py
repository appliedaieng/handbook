"""Step 11: hybrid search. Keyword and embedding rankings, fused by reciprocal rank:
a section both agree on rises, one only one of them likes still counts."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top  # noqa: E402
from search import Dense, Keyword, fuse  # noqa: E402

KEY, DENSE = Keyword(by_section=True), Dense(by_section=True)


def solve(item: dict, llm) -> dict:
    q = item["question"]
    return paste_top(fuse(KEY.ranked(q), DENSE.ranked(llm, q)))
