"""Step 12: step 11 inside chapter 6.1's guards: personal data redacted, a 4-second
deadline and one more try, only valid answers accepted, chapter 1.1's rules when
the model can't answer."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE / "lib"))
sys.path.insert(0, str(HERE.parent / "6.1-guardrails" / "lib"))
from guard import deadline, fallback, redact  # noqa: E402
from triage import TICKET_IS_DATA, ask, read  # noqa: E402

SECONDS, TRIES = 4.0, 2


def solve(item: dict, llm) -> dict:
    clean = dict(item, subject=redact(item["subject"]), body=redact(item["body"]))
    for _ in range(TRIES):
        text, why = deadline(lambda: ask(llm, clean, TICKET_IS_DATA), SECONDS)
        out = read(text, item["customer_plan"]) if why is None else None
        if out:
            return out
    return fallback(clean)
