"""Chapter 2.2's step 12 with one change: Gemini 3.6 Flash thinks as much as it likes.

Step 12 asks for reasoning_effort "low". This sends nothing, so the model uses its
own default. Same prompt, schema, max_tokens and code fixes. Used in section 5.3
to show what thinking does to the bill.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "2.2-cheap-model-wins" / "lib"))
from extract import extract  # noqa: E402

MODEL = "gemini-3.6-flash"


def solve(item: dict, llm) -> dict:
    return extract(llm, MODEL, item["document"], thinking={})
