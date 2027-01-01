"""Chapter 4.1's best agent (step 13: good tool descriptions, error messages, four
rules), at temperature 1. Chapter 4.2 runs it five times on the same 30 tasks."""
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[3] / "4.1-tool-calling-and-mcp" / "lib"
sys.path.insert(0, str(LIB))
from agent import RULES, SYSTEM, run  # noqa: E402
from tools import GOOD  # noqa: E402


def solve(item: dict, llm) -> dict:
    return run(llm, item, tools=GOOD, system=SYSTEM + RULES, errors="message", temperature=1)
