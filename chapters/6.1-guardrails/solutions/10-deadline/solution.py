"""Step 10: a 4-second deadline on each try, and one more try. A hung call or an
overloaded provider costs 4 seconds, not the client's two minutes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from guard import ask, deadline, parse  # noqa: E402

SECONDS, TRIES = 4.0, 2


def solve(item: dict, llm) -> dict:
    for _ in range(TRIES):
        text, why = deadline(lambda: ask(llm, item), SECONDS)
        if why is None:
            return parse(text) or {}
    return {}
