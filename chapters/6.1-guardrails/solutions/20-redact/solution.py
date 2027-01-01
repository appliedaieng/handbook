"""Step 20: step 12, with emails, phone numbers and card numbers replaced before the
ticket leaves. The labels never depend on them, so quality shouldn't move."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from guard import ask, deadline, fallback, parse, redact, valid  # noqa: E402

SECONDS, TRIES = 4.0, 2


def solve(item: dict, llm) -> dict:
    clean = dict(item, subject=redact(item["subject"]), body=redact(item["body"]))
    for _ in range(TRIES):
        text, why = deadline(lambda: ask(llm, clean), SECONDS)
        out = parse(text) if why is None else None
        if valid(out):
            return {"category": out["category"], "priority": out["priority"]}
    return fallback(clean)
