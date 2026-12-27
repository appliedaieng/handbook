"""Step 10: keyword search (step 1's index), then a model writes the answer from the
top 5 articles and cites them. One model call per question."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from answer import answer  # noqa: E402
from search import BM25, load  # noqa: E402

INDEX = BM25(load(skip_replaced=True))


def solve(item: dict, llm) -> dict:
    return answer(llm, item["question"], INDEX.search(item["question"], k=5))
