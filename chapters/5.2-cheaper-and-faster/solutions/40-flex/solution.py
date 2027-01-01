"""Step 40: chapter 2.2's step 10 on Gemini's Flex tier: half price, slower, can say "busy".

Adds service_tier "flex" to the request. Google lists Flex at 50% of the standard
price with a 1 to 15 minute latency target, and it answers 503 when it's at
capacity instead of falling back to standard. The gateway bills the flex price
only when the reply says flex served the call.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "2.2-cheap-model-wins" / "lib"))
from extract import extract  # noqa: E402

MODEL = "gemini-3.1-flash-lite"


def solve(item: dict, llm) -> dict:
    return extract(llm, MODEL, item["document"], extra={"service_tier": "flex"})
