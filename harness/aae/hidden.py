"""Editors only: make a brief's hidden test set and split it.

    AAE_SECRET_SEED=... python -m aae make-hidden --brief ../briefs/01-invoice-extraction --n 300 --out hidden/test.jsonl

Uses the brief's own generate.py with a secret seed, so the hidden set comes
from the same distribution as the dev set but shares no items with it. Each
item is tagged "public" (about 30%, the live leaderboard) or "private" (the
final ranking) by a hash of the seed and the item id, so the split can be
rebuilt from the seed alone. The file must never be committed (.gitignore
blocks hidden/).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

PUBLIC_SHARE = 0.30


def split_of(seed: str, item_id: str) -> str:
    h = int(hashlib.sha256(f"{seed}:{item_id}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "public" if h < PUBLIC_SHARE else "private"


def make_hidden(brief_dir, seed: str, n: int, out) -> dict:
    brief_dir = Path(brief_dir).resolve()
    spec = importlib.util.spec_from_file_location("brief_generate", brief_dir / "generate.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    rows = gen.generate(seed, n)
    dev_inputs = set()
    dev = brief_dir / "data" / "dev.jsonl"
    if dev.exists():
        dev_inputs = {json.dumps(json.loads(l)["input"], sort_keys=True) for l in dev.read_text().splitlines() if l}
    counts = {"public": 0, "private": 0, "dropped_dev_duplicates": 0}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        for r in rows:
            if json.dumps(r["input"], sort_keys=True) in dev_inputs:
                counts["dropped_dev_duplicates"] += 1
                continue
            r["id"] = "h" + r["id"]
            r.setdefault("meta", {})["split"] = split_of(seed, r["id"])
            counts[r["meta"]["split"]] += 1
            f.write(json.dumps(r) + "\n")
    return counts
