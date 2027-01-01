"""One structured-output call, shared by every model step in this chapter.

It is chapter 2.1's step 12 (JSON schema, then formats fixed in code) with the
model and the prompt's rules passed in, so the steps differ only in those two.
"""
from __future__ import annotations

import json
from pathlib import Path

from checks import FIELDS, normalise

HERE = Path(__file__).resolve().parent
LABELS = (HERE.parent / "LABELS.md").read_text()

PROMPT = """Extract fields from this document. Follow these rules exactly:

{rules}

Document:
<<<
{doc}
>>>

Answer with one JSON object with exactly these keys: {keys}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "vendor_name": {"type": ["string", "null"]},
        "invoice_number": {"type": ["string", "null"]},
        "invoice_date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "due_date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "currency": {"type": ["string", "null"], "enum": ["USD", "EUR", "GBP", "CAD", "AUD", "PKR", None]},
        "subtotal": {"type": ["number", "null"]},
        "tax": {"type": ["number", "null"]},
        "total": {"type": ["number", "null"]},
        "buyer_name": {"type": ["string", "null"]},
    },
    "required": FIELDS,
    "additionalProperties": False,
}


def _parse(text: str):
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        out = json.loads(text[start:end])
        return out if isinstance(out, dict) else None
    except ValueError:
        return None


# Bigger Gemini models "think" before answering unless told not to, which is slow
# and billed as output. Reading nine fields doesn't need it, so we ask for the least.
THINKING = {"gemini-3.6-flash": {"reasoning_effort": "low"}}


def extract(llm, model: str, doc: str, rules: str = LABELS, max_tokens: int = 300,
            extra: dict | None = None) -> dict:
    """extra: more request fields. None sends THINKING's setting for the model;
    {} sends nothing extra, so the model thinks as much as it likes by default."""
    extra = THINKING.get(model, {}) if extra is None else extra
    resp = llm.chat.completions.create(
        model=model, temperature=0, max_tokens=max_tokens, **extra,
        messages=[{"role": "user", "content": PROMPT.format(rules=rules, doc=doc, keys=", ".join(FIELDS))}],
        response_format={"type": "json_schema",
                         "json_schema": {"name": "invoice", "schema": SCHEMA, "strict": True}},
    )
    return normalise(_parse(resp.choices[0].message.content or ""), doc)
