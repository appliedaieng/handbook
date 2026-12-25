"""Step 1: pass long replies, fail short ones. A deliberately bad judge, to show
what length bias looks like in the numbers."""

MIN_WORDS = 40


def solve(item: dict, llm) -> dict:
    return {"verdict": "pass" if len(item["reply"].split()) >= MIN_WORDS else "fail"}
