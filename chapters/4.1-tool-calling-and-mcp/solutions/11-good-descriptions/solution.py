"""Step 11: the same tools, with descriptions that say when to use each one, what
it returns, and the policy it enforces. Errors are still bare codes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from agent import run  # noqa: E402
from tools import GOOD  # noqa: E402


def solve(item: dict, llm) -> dict:
    return run(llm, item, tools=GOOD, errors="code")
