"""Step 10: tools, described the way they're often first written ("Refund an
invoice."), and errors as bare codes ({"error": "refund_not_allowed"})."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from agent import run  # noqa: E402
from tools import TERSE  # noqa: E402


def solve(item: dict, llm) -> dict:
    return run(llm, item, tools=TERSE, errors="code")
