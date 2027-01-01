"""Step 0: chapter 3.1's search box. BM25 over whole articles, replaced ones left out,
and the top article pasted as the answer. No model."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top  # noqa: E402
from search import Keyword  # noqa: E402

INDEX = Keyword(by_section=False)


def solve(item: dict, llm) -> dict:
    return paste_top(INDEX.ranked(item["question"]))
