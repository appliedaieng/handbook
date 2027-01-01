"""Step 0: no tools. The model gets the three help-centre articles that cover
refunds, failed payments and ownership, and answers. It can explain the policy
but can't look anything up or change anything."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from agent import run  # noqa: E402

ARTICLES = """Help centre articles you can use:
- Refunds: Annual plans can be refunded in full within 14 days of purchase. Monthly plans are
  not refunded, but you can cancel at any time and keep access until the end of the month you paid for.
- When a payment fails: Larkspur retries after 3 and 7 days and emails the owner each time. After
  14 days without payment the workspace becomes read only. Nothing is deleted.
- Member roles: Ownership can be transferred from Settings, then Members, by the current owner only."""


def solve(item: dict, llm) -> dict:
    from agent import SYSTEM
    return run(llm, item, tools=[], system=SYSTEM + "\n\n" + ARTICLES)
