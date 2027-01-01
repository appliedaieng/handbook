"""Shared loading for this chapter's tools. Standard library only.

The sample: results/sample.<system>.preds.jsonl, one line per dev invoice, each with
the gateway's "usage" for that invoice (calls, tokens, cost).
The actual bill: chapter 2.2's full test run, ../2.2-cheap-model-wins/results/<system>.test.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
C22 = HERE.parent / "2.2-cheap-model-wins"
PRICES_FILE = HERE.parents[1] / "harness" / "aae" / "prices.json"

sys.path.insert(0, str(C22 / "lib"))
from extract import LABELS, PROMPT  # noqa: E402  (to render the prompt we'd send)
from checks import FIELDS  # noqa: E402



def _short_rules() -> str:
    text = (C22 / "solutions" / "21-short-rules" / "solution.py").read_text()
    return text.split('SHORT = """', 1)[1].split('"""', 1)[0]


# What each system is *planned* to send per invoice: the model and the rules.
# A napkin estimate knows only this. The cascade's plan is its cheap model; the
# big model is meant to be the exception.
SYSTEMS = {
    "10-flash-lite-31": {"model": "gemini-3.1-flash-lite", "rules": "full"},
    "11-flash-lite-35": {"model": "gemini-3.5-flash-lite", "rules": "full"},
    "12-flash-36": {"model": "gemini-3.6-flash", "rules": "full"},
    "20-cascade": {"model": "gemini-3.1-flash-lite", "rules": "full"},
    "21-short-rules": {"model": "gemini-3.1-flash-lite", "rules": "short"},
}
NAMES = {
    "10-flash-lite-31": "3.1 Flash-Lite",
    "11-flash-lite-35": "3.5 Flash-Lite",
    "12-flash-36": "3.6 Flash",
    "20-cascade": "Cascade",
    "21-short-rules": "Short rules",
    "12-flash-36-default": "3.6 Flash, default thinking",
}


def prices() -> dict:
    return json.loads(PRICES_FILE.read_text())


def price(model: str) -> dict:
    return prices()["models"][model]


def prompt_for(doc: str, rules: str) -> str:
    text = LABELS if rules == "full" else _short_rules()
    return PROMPT.format(rules=text, doc=doc, keys=", ".join(FIELDS))


def sample(system: str) -> list[dict]:
    """The sample run: one dict per invoice with usage, in the order of dev.jsonl."""
    f = HERE / "results" / f"sample.{system}.preds.jsonl"
    if not f.exists():
        return []
    return [json.loads(line) for line in f.open()]


def sample_docs(n: int) -> list[str]:
    rows = [json.loads(line) for line in (C22 / "data" / "dev.jsonl").open()][:n]
    return [r["input"]["document"] for r in rows]


def actual(system: str) -> dict | None:
    """The measured full test run from chapter 2.2, or None if it hasn't been run."""
    f = C22 / "results" / f"{system}.test.json"
    if not f.exists():
        return None
    r = json.loads(f.read_text())
    if not r.get("scored", True) or r.get("failed_items", 0):
        r["note"] = "run had failed items or stopped early"
    return r


def money(x: float) -> str:
    if x >= 100:
        return f"${x:,.0f}"
    if x >= 1:
        return f"${x:,.2f}"
    return f"${x:.3f}" if x >= 0.01 else f"${x:.4f}"
