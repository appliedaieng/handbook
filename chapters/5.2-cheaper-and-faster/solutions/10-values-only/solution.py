"""Step 10: a shorter reply. Nine values in a fixed order, no key names.

On chapter 2.2's step 10, the reply cost as much as the prompt: about 125 output
tokens at $1.50 per million against about 800 input tokens at $0.25. Most of the
reply is key names and punctuation. This asks for a JSON list of the nine values
in the order of FIELDS, then puts the names back in code.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "2.2-cheap-model-wins" / "lib"))
from checks import FIELDS, normalise  # noqa: E402
from extract import LABELS  # noqa: E402

MODEL = "gemini-3.1-flash-lite"

PROMPT = """Extract fields from this document. Follow these rules exactly:

{rules}

Document:
<<<
{doc}
>>>

Answer with a JSON list of exactly 9 values, in this order: {keys}.
Use null for a value that isn't shown."""

SCHEMA = {"type": "object", "properties": {"v": {
    "type": "array", "minItems": 9, "maxItems": 9,
    "items": {"type": ["string", "number", "null"]}}}, "required": ["v"], "additionalProperties": False}


def solve(item: dict, llm) -> dict:
    doc = item["document"]
    resp = llm.chat.completions.create(
        model=MODEL, temperature=0, max_tokens=300,
        messages=[{"role": "user", "content": PROMPT.format(rules=LABELS, doc=doc, keys=", ".join(FIELDS))}],
        response_format={"type": "json_schema",
                         "json_schema": {"name": "invoice_values", "schema": SCHEMA, "strict": True}},
    )
    try:
        values = json.loads(resp.choices[0].message.content or "")["v"]
    except (ValueError, KeyError, TypeError):
        values = []
    values = (list(values) + [None] * 9)[:9] if isinstance(values, list) else [None] * 9
    return normalise(dict(zip(FIELDS, values)), doc)
