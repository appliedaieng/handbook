"""Diagnostic, not a step: what does the model write for dates on US-date invoices?

Calls the model only on documents that say "Dates are MM/DD/YYYY" and prints the
raw dates it returns, before normalise(), to stderr. Other documents get an empty
answer with no call.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "lib"))
from checks import FIELDS  # noqa: E402
from extract import LABELS, PROMPT, SCHEMA  # noqa: E402

MODEL = "gemini-3.1-flash-lite"


def solve(item: dict, llm) -> dict:
    doc = item["document"]
    empty = {f: None for f in FIELDS}
    if "Dates are MM/DD/YYYY" not in doc:
        return empty
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=300,
        messages=[{"role": "user", "content": PROMPT.format(rules=LABELS, doc=doc, keys=", ".join(FIELDS))}],
        response_format={"type": "json_schema", "json_schema": {"name": "invoice", "schema": SCHEMA, "strict": True}})
    raw = json.loads(resp.choices[0].message.content or "{}")
    lines = [x for x in doc.split("\n") if "/20" in x]
    print(f"RAWDATES doc={lines!r} model={raw.get('invoice_date')!r},{raw.get('due_date')!r}", file=sys.stderr)
    return empty
