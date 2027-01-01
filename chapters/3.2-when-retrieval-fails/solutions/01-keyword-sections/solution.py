"""Step 1: the same BM25, over sections. Long guides are split at their headings, so a
question about bank transfers meets the bank-transfer section, not a whole billing page."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top  # noqa: E402
from search import Keyword  # noqa: E402

INDEX = Keyword(by_section=True)


def solve(item: dict, llm) -> dict:
    return paste_top(INDEX.ranked(item["question"]))
