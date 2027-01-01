"""Step 10: embedding search over sections. Each section and the question become
vectors (gemini-embedding-001, 768 numbers each); the nearest sections win. It
matches meaning, not words: "card bounced" can meet "payment fails"."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from pipeline import paste_top  # noqa: E402
from search import Dense  # noqa: E402

INDEX = Dense(by_section=True)


def solve(item: dict, llm) -> dict:
    return paste_top(INDEX.ranked(llm, item["question"]))
