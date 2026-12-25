"""Step 13: step 12, then check the answer (lib/checks.check) and ask once more
with the problems listed. A second call only for documents that fail the check."""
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

RETRY = """Your answer has these problems:
{problems}

Read the document again and answer with the corrected JSON object."""


def solve(item: dict, llm) -> dict:
    doc = item["document"]
    messages = [{"role": "user", "content": PROMPT.format(rules=RULES, doc=doc, keys=", ".join(FIELDS))}]
    first = _ask(llm, messages)
    out = normalise(first, doc)
    problems = check(out)
    if not problems:
        return out
    messages += [{"role": "assistant", "content": json.dumps(first)},
                 {"role": "user", "content": RETRY.format(problems="\n".join(f"- {p}" for p in problems))}]
    second = normalise(_ask(llm, messages), doc)
    return second if len(check(second)) < len(problems) else out
