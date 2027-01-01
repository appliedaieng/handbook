"""Step 12: step 11, and an answer counts only if it's valid JSON with allowed labels.
Prose and refusals are treated like failures: try again, then fall back."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from guard import ask, deadline, fallback, parse, valid  # noqa: E402

SECONDS, TRIES = 4.0, 2


def solve(item: dict, llm) -> dict:
    for _ in range(TRIES):
        text, why = deadline(lambda: ask(llm, item), SECONDS)
        out = parse(text) if why is None else None
        if valid(out):
            return {"category": out["category"], "priority": out["priority"]}
    return fallback(item)
