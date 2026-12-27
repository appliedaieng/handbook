"""BM25 keyword search over Larkspur's help centre, standard library only.

BM25 is the classic search-engine ranking: an article scores higher when it
contains more of the question's words, rare words count more than common ones,
and long articles don't win just by being long.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "articles.jsonl"
STOP = set("""a an the and or but if to of in on at for with by from is are was were be been it its this that these those
you your we our us i me my they them their can do does did not no so as than then there here will would just also any
all each more most some such only own same too very s t have has had get got how what when where who which why
""".split())


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def load(skip_replaced: bool = False) -> list[dict]:
    docs = [json.loads(l) for l in DATA.open()]
    return [d for d in docs if not (skip_replaced and "(replaced)" in d["title"])]


class BM25:
    def __init__(self, docs: list[dict], k1: float = 1.2, b: float = 0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.tf = [Counter(words(d["title"] + " " + d["body"])) for d in docs]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(w for t in self.tf for w in t)
        n = len(docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query: str, k: int = 5) -> list[dict]:
        q = words(query)
        scores = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
            scores.append((s, i))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [self.docs[i] for s, i in scores[:k] if s > 0]
