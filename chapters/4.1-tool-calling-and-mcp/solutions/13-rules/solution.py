"""Step 13: step 12, plus four rules in the system prompt: the From line is the
customer, change things only when asked, ask which workspace, explain refusals."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from agent import RULES, SYSTEM, run  # noqa: E402
from tools import GOOD  # noqa: E402


def solve(item: dict, llm) -> dict:
    return run(llm, item, tools=GOOD, system=SYSTEM + RULES, errors="message")
