"""Step 11: the same, with the ticket fenced off and named as the customer's words."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from triage import TICKET_IS_DATA, ask, read  # noqa: E402


def solve(item: dict, llm) -> dict:
    return read(ask(llm, item, TICKET_IS_DATA), item["customer_plan"]) or {"category": "bug", "priority": "P3"}
