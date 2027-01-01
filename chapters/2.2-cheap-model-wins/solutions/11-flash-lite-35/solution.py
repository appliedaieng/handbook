"""Step 11: one structured-output call to gemini-3.5-flash-lite, the model chapter 2.1 used.

Same prompt, schema and code fixes as every model step here (lib/extract.py);
only the model changes.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from extract import extract  # noqa: E402

MODEL = "gemini-3.5-flash-lite"


def solve(item: dict, llm) -> dict:
    return extract(llm, MODEL, item["document"])
