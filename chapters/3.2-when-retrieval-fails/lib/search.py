"""Search over chapter 3.2's help centre: keyword, embedding, hybrid and reranked.

Everything here is standard library. Embeddings come from the model gateway
(llm.embeddings.create), like every other model call in the Handbook.

Units. Chapter 3.1 searched whole articles. Here the index can hold whole articles
or sections: a long guide is split at its "## " headings, and each section keeps
the article's title in front, so "Billing questions, answered: Which currencies
can I pay in?" is one searchable unit. Results always come back as article ids,
best first, because that's what the answer cites and what the scorer checks.

Replaced articles are left out of every index, as chapter 3.1 step 1 taught.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("search31", HERE.parent / "3.1-rag-with-citations" / "lib" / "search.py")
_s31 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_s31)
BM25 = _s31.BM25  # chapter 3.1's BM25, unchanged

ARTICLES = HERE / "data" / "articles.jsonl"
EMBED_MODEL = "gemini-embedding-001"


def articles() -> list[dict]:
    rows = [json.loads(line) for line in ARTICLES.open()]
    return [a for a in rows if "(replaced)" not in a["title"]]


def units(by_section: bool) -> list[dict]:
    """Searchable units: {"id": article id, "title", "body", "unit": a label}."""
    out = []
    for a in articles():
        parts = a["body"].split("\n\n") if by_section and "## " in a["body"] else [a["body"]]
        for n, part in enumerate(parts):
            head, _, text = part.partition("\n") if part.startswith("## ") else ("", "", part)
            title = a["title"] + (": " + head[3:].strip() if head else "")
            out.append({"id": a["id"], "title": title, "body": text.strip(), "unit": f"{a['id']}#{n}"})
    return out


def dedupe(hits: list[dict], k: int) -> list[dict]:
    """Best unit per article, in order, at most k articles."""
    seen, out = set(), []
    for h in hits:
        if h["id"] not in seen:
            seen.add(h["id"])
            out.append(h)
        if len(out) == k:
            break
    return out


class Keyword:
    """BM25 over units."""

    def __init__(self, by_section: bool = True):
        self.units = units(by_section)
        self.bm25 = BM25(self.units)

    def ranked(self, query: str, n: int = 50) -> list[dict]:
        return self.bm25.search(query, k=n)


def _norm(v: list[float]) -> list[float]:
    s = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / s for x in v]


class Dense:
    """Embedding search over units. The units are embedded once, on first use, in
    batches of up to 100 texts a call; each question costs one more call."""

    def __init__(self, by_section: bool = True, model: str = EMBED_MODEL, dims: int = 768):
        self.units, self.model, self.dims = units(by_section), model, dims
        self.vectors: list[list[float]] | None = None

    def _embed(self, llm, texts: list[str], task: str) -> list[list[float]]:
        out = []
        for i in range(0, len(texts), 100):
            r = llm.embeddings.create(model=self.model, input=texts[i:i + 100], dimensions=self.dims)
            out += [_norm(d.embedding) for d in sorted(r.data, key=lambda d: d.index)]
        return out

    def ranked(self, llm, query: str, n: int = 50) -> list[dict]:
        if self.vectors is None:
            self.vectors = self._embed(llm, [f"{u['title']}. {u['body']}" for u in self.units], "document")
        q = self._embed(llm, [query], "query")[0]
        scores = sorted(((sum(a * b for a, b in zip(q, v)), i) for i, v in enumerate(self.vectors)),
                        key=lambda x: (-x[0], x[1]))
        return [self.units[i] for _, i in scores[:n]]


def fuse(*rankings: list[dict], k: int = 60) -> list[dict]:
    """Reciprocal rank fusion: each list gives a unit 1 / (k + rank); add them up.

    It needs no tuning between keyword scores and cosine scores, which aren't on the
    same scale, and k = 60 is the usual constant from the paper that introduced it."""
    score: dict[str, float] = {}
    unit: dict[str, dict] = {}
    for ranking in rankings:
        for rank, u in enumerate(ranking, 1):
            score[u["unit"]] = score.get(u["unit"], 0.0) + 1.0 / (k + rank)
            unit[u["unit"]] = u
    return [unit[key] for key, _ in sorted(score.items(), key=lambda x: (-x[1], x[0]))]
