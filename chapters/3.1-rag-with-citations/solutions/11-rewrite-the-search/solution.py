"""Step 11: before searching, the model rewrites the customer's question into the
words a help centre would use ("bounced card" -> "failed payment"). The search
runs on the question plus the rewrite; then step 10's answer step. Two model calls.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from answer import answer  # noqa: E402
from search import BM25, load  # noqa: E402

INDEX = BM25(load(skip_replaced=True))
MODEL = os.environ.get("AAE_MODEL", "set-me")

REWRITE = """A customer asked Larkspur, a project-management app, this question:

{question}

Write 5 to 10 search keywords a help-centre article about it would use: product terms,
feature names and settings, not the customer's own phrasing. Keywords only, one line."""


def solve(item: dict, llm) -> dict:
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=60,
        messages=[{"role": "user", "content": REWRITE.format(question=item["question"])}])
    keywords = (resp.choices[0].message.content or "").strip()
    return answer(llm, item["question"], INDEX.search(item["question"] + " " + keywords, k=5))
