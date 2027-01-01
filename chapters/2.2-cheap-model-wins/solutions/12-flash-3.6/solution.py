"""Step 12: one structured-output call to gemini-3.6-flash, the biggest model on the free tier.

Same prompt, schema and code fixes as every model step here (lib/extract.py);
only the model changes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from extract import extract  # noqa: E402

MODEL = "gemini-3.6-flash"


def solve(item: dict, llm) -> dict:
    return extract(llm, MODEL, item["document"])
