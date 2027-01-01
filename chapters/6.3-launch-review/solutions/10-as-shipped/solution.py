"""Step 10: chapter 1.2's step 11 as it stands, the best system in the handbook so far
(99.7 on chapter 1.1's test set)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from triage import SHIPPED, ask, read  # noqa: E402


def solve(item: dict, llm) -> dict:
    return read(ask(llm, item, SHIPPED), item["customer_plan"]) or {"category": "bug", "priority": "P3"}
