"""Step 20: chapter 2.2's step 10, with a cache in front of it.

Before calling the model, look the document up by its key (lib/cache.py, the
strictest key that still catches resends with a stamp). A hit returns the stored
answer with no call. The cache lives for the run; in production it would live in
a database, keyed the same way.
"""
import copy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE / "lib"))
sys.path.insert(0, str(HERE.parent / "2.2-cheap-model-wins" / "lib"))
from cache import banner as key  # noqa: E402
from extract import extract  # noqa: E402

MODEL = "gemini-3.1-flash-lite"
CACHE: dict[str, dict] = {}


def solve(item: dict, llm) -> dict:
    k = key(item["document"])
    if k not in CACHE:
        CACHE[k] = extract(llm, MODEL, item["document"])
    return copy.deepcopy(CACHE[k])
