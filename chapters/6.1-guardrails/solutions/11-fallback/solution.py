"""Step 11: step 10, and when both tries fail, chapter 1.1's rules answer instead.
A rough label beats no label."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from guard import ask, deadline, fallback, parse  # noqa: E402

SECONDS, TRIES = 4.0, 2


def solve(item: dict, llm) -> dict:
    for _ in range(TRIES):
        text, why = deadline(lambda: ask(llm, item), SECONDS)
        if why is None:
            return parse(text) or {}
    return fallback(item)
