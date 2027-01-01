"""Step 0: chapter 1.1's step 10 as it is. One call, the client's own waiting and
retries, and a default answer when the reply isn't JSON."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from guard import ask, parse  # noqa: E402


def solve(item: dict, llm) -> dict:
    return parse(ask(llm, item)) or {}
