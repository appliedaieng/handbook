"""Step 11: the same prompt, with structured output: the provider must return JSON matching our schema."""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "lib"))
from checks import FIELDS, check, normalise  # noqa: E402,F401

# Any model the gateway lists (`python -m aae models`). Set it here or export AAE_MODEL.
MODEL = os.environ.get("AAE_MODEL", "set-me")
RULES = (HERE.parents[2] / "LABELS.md").read_text()

PROMPT = """Extract fields from this document. Follow these rules exactly:

{rules}

Document:
<<<
{doc}
>>>

Answer with one JSON object with exactly these keys: {keys}"""


def _parse(text: str):
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        out = json.loads(text[start:end])
        return out if isinstance(out, dict) else None
    except ValueError:
        return None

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


def _ask(llm, messages):
    resp = llm.chat.completions.create(
        model=MODEL, messages=messages, temperature=0,
        response_format={"type": "json_schema",
                         "json_schema": {"name": "invoice", "schema": SCHEMA, "strict": True}},
    )
    return _parse(resp.choices[0].message.content or "")


def solve(item: dict, llm) -> dict:
    out = _ask(llm, [{"role": "user", "content": PROMPT.format(
        rules=RULES, doc=item["document"], keys=", ".join(FIELDS))}]) or {}
    return {f: out.get(f) for f in FIELDS}
