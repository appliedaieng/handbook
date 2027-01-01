"""Step 12: step 11, and a refused call returns what happened and what to do
("paid 32 days ago; annual plans are refunded only within 14 days"), not just a code."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from agent import run  # noqa: E402
from tools import GOOD  # noqa: E402


def solve(item: dict, llm) -> dict:
    return run(llm, item, tools=GOOD, errors="message")
